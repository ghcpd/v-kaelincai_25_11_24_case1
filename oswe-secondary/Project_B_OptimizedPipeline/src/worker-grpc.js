const PROTO_PATH = __dirname + '/proto/ingest.proto';
const grpc = require('@grpc/grpc-js');
const protoLoader = require('@grpc/proto-loader');
const { Worker } = require('bullmq');
const IORedis = require('ioredis');
const fs = require('fs');

const packageDefinition = protoLoader.loadSync(PROTO_PATH, { keepCase: true, longs: String, enums: String, defaults: true, oneofs: true });
const protoDescriptor = grpc.loadPackageDefinition(packageDefinition);
const ingestService = protoDescriptor.ingest.IngestService;

const client = new ingestService('localhost:50052', grpc.credentials.createInsecure());
const redisConnection = new IORedis();
const worker = new Worker('ingest_queue', async job => {
  const payload = job.data;
  const call = client.StreamIngest((err, resp) => {
    if (err) {
      console.error('gRPC error', err);
    } else {
      console.log('gRPC response', resp);
    }
  });
  // stream payload csv bytes in chunks
  const buf = Buffer.from(payload.csv, 'utf-8');
  const CHUNK = 64 * 1024;
  for (let i = 0; i < buf.length; i += CHUNK) {
    const chunk = buf.slice(i, Math.min(i + CHUNK, buf.length));
    call.write({ payload: chunk });
  }
  call.end();

  return new Promise((resolve, reject) => {
    call.on('end', () => resolve({ processed: true }));
    call.on('error', (e) => reject(e));
  });
}, { connection: redisConnection });

worker.on('completed', job => { console.log('Job completed', job.id); });
worker.on('failed', (job, err) => { console.error('Job failed', job.id, err.message); });

console.log('GRPC Worker started');
