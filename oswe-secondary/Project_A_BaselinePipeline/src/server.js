const express = require('express');
const bodyParser = require('body-parser');
const fs = require('fs');
const { spawnSync } = require('child_process');
const { monitorEventLoopDelay } = require('perf_hooks');

const app = express();
app.use(bodyParser.text({ limit: '30mb' })); // CSV body as raw text

const eventLoopMonitor = monitorEventLoopDelay();
eventLoopMonitor.enable();

app.post('/ingest', (req, res) => {
  const csvText = req.body;
  if (!csvText) {
    res.status(400).json({ error: 'Empty CSV body' });
    return;
  }

  // Write to temp file
  const tmpFile = './tmp/baseline_upload_' + Date.now() + '.csv';
  fs.mkdirSync('./tmp', { recursive: true });
  fs.writeFileSync(tmpFile, csvText, 'utf-8');

  const start = process.hrtime.bigint();

  // spawn Python child-process synchronously (blocking behavior)
  const result = spawnSync('python', ['baseline_ingest.py', tmpFile], { cwd: __dirname });

  const end = process.hrtime.bigint();
  const latencyMs = Number(end - start) / 1000000.0;
  const eventLoopLagMs = eventLoopMonitor.mean / 1e6;

  // return stdout or error
  if (result.status !== 0) {
    const stderr = result.stderr.toString();
    console.error('Child process stderr:', stderr);
    res.status(500).json({ error: 'Python ingest failed', stderr, latency_ms: latencyMs, event_loop_lag_ms: eventLoopLagMs });
    return;
  }

  const stdout = result.stdout.toString();
  res.json({ message: 'Processed', python_output: stdout, latency_ms: latencyMs, event_loop_lag_ms: eventLoopLagMs });
});

app.get('/health', (req, res) => res.json({ status: 'ok' }));

const port = process.env.PORT || 3000;
app.listen(port, () => console.log('Baseline server listening on port', port));
