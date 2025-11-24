const express = require('express');
const multer = require('multer');
const path = require('path');
const fs = require('fs');
const { nanoid } = require('nanoid');
const WebSocket = require('ws');

const uploadDir = path.join(__dirname, '../uploads');
if (!fs.existsSync(uploadDir)) fs.mkdirSync(uploadDir, { recursive: true });

const upload = multer({ dest: uploadDir });
const app = express();
const PORT = process.env.PORT || 3002;

// Simple in-memory queue
const jobs = [];

app.post('/preflight', upload.single('file'), (req, res) => {
  if (!req.file) return res.status(400).json({error: 'file missing'});
  const filePath = req.file.path;
  // verification
  const ok = fs.existsSync(filePath);
  try {
    const sample = fs.readFileSync(filePath, { encoding: 'utf-8', flag: 'r' });
    if (!(sample.indexOf(',') > 0 && sample.indexOf('\n') > 0)) {
      return res.status(400).json({ error: 'invalid_csv' });
    }
  } catch (e) {
    return res.status(400).json({ error: 'invalid_csv' });
  }
  const jobId = nanoid();
  jobs.push({ id: jobId, file: filePath, status: 'queued' });
  res.json({ status: 'queued', jobId });
});

app.get('/ws', (req, res) => {
  res.json({msg: 'connect ws client to /ws via WebSocket'});
});

app.get('/jobs', (req, res) => {
  res.json(jobs);
});

app.get('/health', (req, res) => {
  res.json({status:'ok', event_loop_lag_ms: Math.round(global.__lastEventLoopLag || 0)});
});

app.listen(PORT, () => {
  console.log(`Optimized server listening on ${PORT}`);
  console.log('Use the worker to process enqueued jobs');
});

module.exports = { jobs };

global.__lastEventLoopLag = 0;
const last = {t: Date.now()};
setInterval(() => { const now = Date.now(); global.__lastEventLoopLag = Math.max(global.__lastEventLoopLag, now - last.t - 100); last.t = now; }, 100);
