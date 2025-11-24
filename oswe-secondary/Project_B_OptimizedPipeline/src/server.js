const express = require('express');
const bodyParser = require('body-parser');
const fs = require('fs');
const { Queue } = require('bullmq');
const IORedis = require('ioredis');

let queue = null;
let redisConnection = null;
try {
  redisConnection = new IORedis();
  queue = new Queue('ingest_queue', { connection: redisConnection });
} catch (err) {
  console.warn('Redis not available, continuing with fallback:', err && err.message ? err.message : err);
  queue = null;
}

const app = express();
app.use(bodyParser.text({ limit: '100mb' }));

const { monitorEventLoopDelay } = require('perf_hooks');
const eventMonitor = monitorEventLoopDelay();
eventMonitor.enable();

app.post('/ingest', async (req, res) => {
  const csvText = req.body;
  if (!csvText) {
    res.status(400).json({ error: 'Empty CSV body' });
    return;
  }
  // lightweight validation
  if (!csvText.startsWith('id,')) {
    // allow queued but mark
    try {
      if (queue) {
        await queue.add('ingest_job', { csv: csvText, malformed: true });
        res.json({ message: 'Accepted (malformed flagged)', queued: true });
        return;
      }
    } catch (e) {
      console.warn('Queue add failed:', e && e.message ? e.message : e);
    }
    // Fallback: call Python server directly
    try {
      const axios = require('axios');
      const resp = await axios.post('http://localhost:50051/stream_ingest', csvText, { headers: { 'Content-Type': 'text/csv' }, timeout: 120000 });
      res.json({ message: 'Processed via fallback HTTP', python: resp.data });
      return;
    } catch (e) {
      console.error('Fallback HTTP call failed', e && e.message ? e.message : e);
      res.status(500).json({ error: 'Failed to queue or process', details: e && e.message ? e.message : String(e) });
      return;
    }
    return;
  }
  try {
    if (queue) {
      await queue.add('ingest_job', { csv: csvText });
      res.json({ message: 'Accepted', queued: true, event_loop_lag_ms: eventMonitor.mean / 1e6 });
      return;
    }
  } catch (e) {
    console.warn('Queue add failed:', e && e.message ? e.message : e);
  }

  // fallback: process immediately via HTTP POST to python server
  try {
    const axios = require('axios');
    const resp = await axios.post('http://localhost:50051/stream_ingest', csvText, { headers: { 'Content-Type': 'text/csv' }, timeout: 120000 });
    res.json({ message: 'Accepted and processed via fallback HTTP', processed: true, python: resp.data });
    return;
  } catch (e) {
    console.error('Fallback HTTP call failed', e && e.message ? e.message : e);
    res.status(500).json({ error: 'Failed to queue or process', details: e && e.message ? e.message : String(e) });
    return;
  }
});

app.get('/health', (req, res) => res.json({ status: 'ok' }));

const port = process.env.PORT || 4000;
app.listen(port, () => console.log('Optimized server listening on port', port));
