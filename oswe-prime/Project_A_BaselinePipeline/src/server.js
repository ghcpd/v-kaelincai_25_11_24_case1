const express = require('express');
const multer = require('multer');
const { spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const upload = multer({ dest: path.join(__dirname, '../uploads') });
const app = express();
const PORT = process.env.PORT || 3001;

app.post('/ingest', upload.single('file'), (req, res) => {
  if (!req.file) {
    return res.status(400).json({error: 'file missing'});
  }
  const filePath = req.file.path;
  const sample = fs.readFileSync(filePath, { encoding: 'utf-8', flag: 'r' });
  if (!(sample.indexOf(',') > 0 && sample.indexOf('\n') > 0)) {
    return res.status(400).json({ error: 'invalid_csv' });
  }
  // Synchronous child process call - baseline blocking behavior
  try {
    const proc = spawnSync('python', [path.join(__dirname, '../processor.py'), filePath], { stdio: 'inherit' });
    if (proc.error) {
      return res.status(500).json({ error: proc.error.toString() });
    }
    // read output file produced by python
    const resultPath = filePath + '.out.json';
    if (fs.existsSync(resultPath)) {
      const json = fs.readFileSync(resultPath, 'utf-8');
      return res.json({ status: 'processed', detail: JSON.parse(json) });
    }
    return res.status(500).json({ error: 'no result' });
  } catch (err) {
    res.status(500).json({ error: err.toString() });
  }
});

app.get('/health', (req, res) => {
  res.json({status: 'ok', event_loop_lag_ms: Math.round(global.__lastEventLoopLag || 0)});
});

app.listen(PORT, () => {
  console.log(`Baseline server listening on ${PORT}`);
});

// Measure event loop lag by checking timer drift
global.__lastEventLoopLag = 0;
const last = {t: Date.now()};
setInterval(() => { const now = Date.now(); global.__lastEventLoopLag = Math.max(global.__lastEventLoopLag, now - last.t - 100); last.t = now; }, 100);
