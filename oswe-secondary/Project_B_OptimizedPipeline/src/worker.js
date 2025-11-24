const { Worker } = require('bullmq');
const IORedis = require('ioredis');
const axios = require('axios');

const redisConnection = new IORedis();

// Worker processes jobs and forwards CSV content via gRPC client (we will call a simple HTTP/gRPC wrapper for demo)
const worker = new Worker('ingest_queue', async job => {
  const payload = job.data;
  // For this demo, call Python streaming REST endpoint
  const url = 'http://localhost:50051/stream_ingest';
  try {
    const resp = await axios.post(url, payload.csv, { headers: { 'Content-Type': 'text/csv' }, timeout: 0 });
    return resp.data;
  } catch (err) {
    console.error('Worker error when calling Python', err.message);
    throw err;
  }
}, { connection: redisConnection });

worker.on('completed', job => {
  console.log('Job completed', job.id);
});
worker.on('failed', (job, err) => {
  console.error('Job failed', job.id, err.message);
});

console.log('Worker started');
