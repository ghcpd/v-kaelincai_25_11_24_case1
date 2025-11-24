import grpc from '@grpc/grpc-js';
import protoLoader from '@grpc/proto-loader';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PROTO_PATH = path.join(__dirname, 'proto', 'ingest.proto');
const packageDefinition = protoLoader.loadSync(PROTO_PATH, {
  keepCase: true,
  longs: String,
  enums: String,
  defaults: true,
  oneofs: true,
});
const protoDescriptor = grpc.loadPackageDefinition(packageDefinition);
const ingest = protoDescriptor.ingest;

const GRPC_TARGET = process.env.GRPC_TARGET || 'localhost:50051';
let client = null;

function getClient() {
  if (!client) {
    client = new ingest.IngestService(GRPC_TARGET, grpc.credentials.createInsecure());
  }
  return client;
}

export function ingestBuffer(buffer, chunkSize = 512 * 1024) {
  const clientInstance = getClient();
  const start = process.hrtime.bigint();
  return new Promise((resolve, reject) => {
    const call = clientInstance.IngestCSV((err, response) => {
      const durationMs = Number(process.hrtime.bigint() - start) / 1e6;
      if (err) return reject(err);
      resolve({ ...response, grpc_latency_ms: durationMs });
    });
    // Stream chunks
    for (let offset = 0; offset < buffer.length; offset += chunkSize) {
      const chunk = buffer.slice(offset, offset + chunkSize);
      call.write({ chunk });
    }
    call.end();
  });
}
