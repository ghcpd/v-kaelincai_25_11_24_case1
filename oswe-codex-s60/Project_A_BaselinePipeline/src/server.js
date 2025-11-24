import express from 'express';
import bodyParser from 'body-parser';
import fs from 'fs';
import path from 'path';
import os from 'os';
import { fileURLToPath } from 'url';
import { spawnSync } from 'child_process';
import { monitorEventLoopDelay } from 'perf_hooks';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = process.env.PORT || 3000;
const DATA_DIR = process.env.DATA_DIR || path.join(__dirname, '..', 'data');
const LOG_DIR = process.env.LOG_DIR || path.join(__dirname, '..', 'logs');
const ALLOWED_CONTENT_TYPE = process.env.ALLOWED_CONTENT_TYPE || 'text/csv';

fs.mkdirSync(DATA_DIR, { recursive: true });
fs.mkdirSync(LOG_DIR, { recursive: true });

const app = express();
app.use(bodyParser.raw({ type: '*/*', limit: '10mb' }));

const eventLoopLag = monitorEventLoopDelay({ resolution: 20 });
eventLoopLag.enable();

const metricsStore = [];
const MAX_STORE = 5000;

function percentile(data, p) {
  if (!data.length) return 0;
  const sorted = [...data].sort((a, b) => a - b);
  const idx = (sorted.length - 1) * (p / 100);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  if (lo === hi) return sorted[lo];
  return sorted[lo] * (hi - idx) + sorted[hi] * (idx - lo);
}

app.post('/ingest', (req, res) => {
  const startHr = process.hrtime.bigint();
  const contentType = req.headers['content-type'] || '';
  if (!contentType.includes('csv') && contentType !== ALLOWED_CONTENT_TYPE) {
    return res.status(400).json({ error: 'Invalid content-type', contentType });
  }
  try {
    const tmpFile = path.join(DATA_DIR, `upload_${Date.now()}_${Math.random().toString(36).slice(2)}.csv`);
    fs.writeFileSync(tmpFile, req.body);

    const pyPath = path.join(__dirname, 'python_processor.py');
    const pyRes = spawnSync('python', [pyPath, tmpFile], { encoding: 'utf-8' });
    const latencyMs = Number(process.hrtime.bigint() - startHr) / 1e6;
    const eventLoopLagMs = eventLoopLag.max / 1e6;

    if (pyRes.error) {
      metricsStore.push({ latencyMs, eventLoopLagMs, status: 'error', error: pyRes.error.message });
      if (metricsStore.length > MAX_STORE) metricsStore.shift();
      return res.status(500).json({ error: pyRes.error.message, latency_ms: latencyMs, event_loop_lag_ms: eventLoopLagMs });
    }
    const stdout = pyRes.stdout || '';
    let parsed;
    try {
      parsed = JSON.parse(stdout || '{}');
    } catch (e) {
      parsed = { error: 'invalid_python_output', raw: stdout };
    }
    const statusCode = pyRes.status === 0 ? 200 : 500;
    const record = { latencyMs, eventLoopLagMs, status: statusCode === 200 ? 'ok' : 'error', python: parsed };
    metricsStore.push(record);
    if (metricsStore.length > MAX_STORE) metricsStore.shift();

    return res.status(statusCode).json({ ...parsed, latency_ms: latencyMs, event_loop_lag_ms: eventLoopLagMs });
  } catch (err) {
    const latencyMs = Number(process.hrtime.bigint() - startHr) / 1e6;
    const eventLoopLagMs = eventLoopLag.max / 1e6;
    metricsStore.push({ latencyMs, eventLoopLagMs, status: 'error', error: err.message });
    if (metricsStore.length > MAX_STORE) metricsStore.shift();
    return res.status(500).json({ error: err.message, latency_ms: latencyMs, event_loop_lag_ms: eventLoopLagMs });
  }
});

app.get('/metrics', (_req, res) => {
  const latencies = metricsStore.map(m => m.latencyMs).filter(Boolean);
  const eventLag = metricsStore.map(m => m.eventLoopLagMs).filter(Boolean);
  const cpuUserUs = process.cpuUsage().user;
  const cpuSystemUs = process.cpuUsage().system;
  res.json({
    count: metricsStore.length,
    latency_ms_p50: percentile(latencies, 50),
    latency_ms_p95: percentile(latencies, 95),
    event_loop_lag_ms_p95: percentile(eventLag, 95),
    cpu_usage_us: { user: cpuUserUs, system: cpuSystemUs }
  });
});

app.post('/shutdown', async (_req, res) => {
  res.json({ status: 'shutting down' });
  server.close(() => process.exit(0));
});

const server = app.listen(PORT, () => {
  console.log(`Baseline server listening on port ${PORT}`);
});

process.on('SIGINT', () => {
  console.log('Received SIGINT. Shutting down.');
  server.close(() => process.exit(0));
});
