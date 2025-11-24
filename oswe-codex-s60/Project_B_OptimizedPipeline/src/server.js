import express from 'express';
import bodyParser from 'body-parser';
import { monitorEventLoopDelay } from 'perf_hooks';
import { createServer } from 'http';
import { WebSocketServer } from 'ws';
import { ingestBuffer } from './grpc_client.js';
import { createQueue } from './queue.js';

const PORT = process.env.PORT || 4000;
const ALLOWED_CONTENT_TYPE = process.env.ALLOWED_CONTENT_TYPE || 'text/csv';
const RUN_WORKER_INPROCESS = process.env.RUN_WORKER_INPROCESS !== 'false';

const app = express();
app.use(bodyParser.raw({ type: '*/*', limit: '10mb' }));

const httpServer = createServer(app);
const wss = new WebSocketServer({ server: httpServer });

const eventLoopLag = monitorEventLoopDelay({ resolution: 20 });
eventLoopLag.enable();

const httpLatencies = [];
const MAX_STORE = 5000;

const subscribers = new Map(); // ws -> Set(jobId)

function percentile(data, p) {
  if (!data.length) return 0;
  const sorted = [...data].sort((a, b) => a - b);
  const idx = (sorted.length - 1) * (p / 100);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  if (lo === hi) return sorted[lo];
  return sorted[lo] * (hi - idx) + sorted[hi] * (idx - lo);
}

async function processJob(job) {
  const buffer = job.data.payload;
  const result = await ingestBuffer(buffer);
  return result;
}

const queue = createQueue(processJob, { concurrency: Number(process.env.WORKER_CONCURRENCY) || 2 });
if (RUN_WORKER_INPROCESS) {
  queue.onComplete((jobId, res) => {
    // Notify websocket subscribers
    for (const [ws, set] of subscribers) {
      if (set.has(jobId)) {
        ws.send(JSON.stringify({ jobId, status: 'completed', result: res }));
      }
    }
  });
}

app.post('/ingest', (req, res) => {
  const startHr = process.hrtime.bigint();
  const contentType = req.headers['content-type'] || '';
  if (!contentType.includes('csv') && contentType !== ALLOWED_CONTENT_TYPE) {
    return res.status(400).json({ error: 'Invalid content-type', contentType });
  }
  const payload = req.body;
  const job = queue.add({ payload });
  const latencyMs = Number(process.hrtime.bigint() - startHr) / 1e6;
  httpLatencies.push(latencyMs);
  if (httpLatencies.length > MAX_STORE) httpLatencies.shift();
  return res.status(202).json({ jobId: job.id, enqueued_at: job.enqueuedAt, latency_ms: latencyMs });
});

app.get('/job/:id', (req, res) => {
  const job = queue.getJob(req.params.id);
  if (!job) return res.status(404).json({ error: 'not_found' });
  return res.json(job);
});

app.get('/metrics', (req, res) => {
  const httpP95 = percentile(httpLatencies, 95);
  const qMetrics = queue.getMetrics();
  const cpuUser = process.cpuUsage().user;
  const cpuSystem = process.cpuUsage().system;
  res.json({
    http_latency_ms_p95: httpP95,
    http_latency_ms_p50: percentile(httpLatencies, 50),
    queue: qMetrics,
    event_loop_lag_ms_p95: eventLoopLag.max / 1e6,
    cpu_usage_us: { user: cpuUser, system: cpuSystem },
  });
});

app.post('/shutdown', (_req, res) => {
  res.json({ status: 'shutting down' });
  httpServer.close(() => process.exit(0));
});

wss.on('connection', ws => {
  subscribers.set(ws, new Set());
  ws.on('message', message => {
    try {
      const data = JSON.parse(message.toString());
      if (data.subscribe) {
        subscribers.get(ws).add(data.subscribe);
      }
    } catch (e) {
      // ignore
    }
  });
  ws.on('close', () => subscribers.delete(ws));
});

httpServer.listen(PORT, () => {
  console.log(`Optimized server listening on port ${PORT}`);
});

process.on('SIGINT', () => {
  httpServer.close(() => process.exit(0));
});
