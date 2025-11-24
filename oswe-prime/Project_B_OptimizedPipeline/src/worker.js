const fs = require('fs');
const path = require('path');
const grpc = require('@grpc/grpc-js');
const protoLoader = require('@grpc/proto-loader');
const { jobs } = require('./server');

const PROTO_PATH = path.join(__dirname, 'ingest.proto');
const packageDefinition = protoLoader.loadSync(PROTO_PATH, { keepCase: true, longs: String, enums: String, defaults: true, oneofs: true });
const grpcObject = grpc.loadPackageDefinition(packageDefinition);
const ingest = grpcObject.ingest;

function streamFileToGrpc(file, callback) {
  const client = new ingest.Ingest('localhost:50051', grpc.credentials.createInsecure());
  const call = client.StreamCsv((err, resp) => {
    callback(err, resp);
  });
  const stream = fs.createReadStream(file, { highWaterMark: 64*1024 });
  stream.on('data', (chunk) => {
    call.write({ chunk });
  });
  stream.on('end', () => {
    call.end();
  });
}

async function poll() {
  while (true) {
    if (jobs.length) {
      const job = jobs.shift();
      try {
        console.log('Processing job', job.id);
        job.status = 'processing';
        await new Promise((resolve, reject) => {
          streamFileToGrpc(job.file, (err, resp) => {
            if (err) { job.status = 'failed'; reject(err); }
            else { job.status = 'done'; job.response = resp; resolve(resp); }
          });
        });
      } catch (e) {
        console.error('job error', e);
      }
    } else {
      await new Promise(r => setTimeout(r, 200));
    }
  }
}

poll();
