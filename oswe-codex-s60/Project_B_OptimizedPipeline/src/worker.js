import { Worker } from 'bullmq';
import { ingestBuffer } from './grpc_client.js';

const connection = { host: process.env.REDIS_HOST || '127.0.0.1', port: Number(process.env.REDIS_PORT) || 6379 };
const concurrency = Number(process.env.WORKER_CONCURRENCY) || 2;

const worker = new Worker('ingest', async job => {
  const buffer = job.data.payload;
  const res = await ingestBuffer(Buffer.from(buffer));
  return res;
}, { connection, concurrency });

worker.on('completed', job => {
  console.log(`Job ${job.id} completed`);
});

worker.on('failed', (job, err) => {
  console.error(`Job ${job?.id} failed:`, err);
});
