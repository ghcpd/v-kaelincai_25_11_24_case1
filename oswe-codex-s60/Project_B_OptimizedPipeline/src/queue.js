import { EventEmitter } from 'events';
import { v4 as uuidv4 } from 'uuid';

function percentile(data, p) {
  if (!data.length) return 0;
  const sorted = [...data].sort((a, b) => a - b);
  const idx = (sorted.length - 1) * (p / 100);
  const lo = Math.floor(idx);
  const hi = Math.ceil(idx);
  if (lo === hi) return sorted[lo];
  return sorted[lo] * (hi - idx) + sorted[hi] * (idx - lo);
}

class InMemoryQueue {
  constructor(processFn, opts = {}) {
    this.processFn = processFn;
    this.concurrency = opts.concurrency || 2;
    this.queue = [];
    this.running = 0;
    this.emitter = new EventEmitter();
    this.metrics = {
      jobs: {},
      durations: [],
      waits: [],
      grpcLatencies: [],
    };
  }

  add(data) {
    const id = uuidv4();
    const enqueuedAt = Date.now();
    const job = { id, data, enqueuedAt };
    this.queue.push(job);
    this.metrics.jobs[id] = { enqueuedAt, status: 'queued' };
    setImmediate(() => this._process());
    return job;
  }

  onComplete(fn) {
    this.emitter.on('completed', fn);
  }

  getJob(id) {
    return this.metrics.jobs[id] || null;
  }

  async _process() {
    if (this.running >= this.concurrency) return;
    const job = this.queue.shift();
    if (!job) return;
    this.running += 1;
    const dequeuedAt = Date.now();
    this.metrics.jobs[job.id].dequeuedAt = dequeuedAt;
    this.metrics.jobs[job.id].status = 'processing';
    try {
      const res = await this.processFn(job);
      const completedAt = Date.now();
      const durationMs = completedAt - dequeuedAt;
      const waitMs = dequeuedAt - job.enqueuedAt;
      this.metrics.jobs[job.id] = {
        ...this.metrics.jobs[job.id],
        completedAt,
        status: 'completed',
        result: res,
        durationMs,
        waitMs,
      };
      this.metrics.durations.push(durationMs);
      this.metrics.waits.push(waitMs);
      if (res && res.grpc_latency_ms !== undefined) {
        this.metrics.grpcLatencies.push(res.grpc_latency_ms);
      }
      this.emitter.emit('completed', job.id, res);
    } catch (err) {
      this.metrics.jobs[job.id].status = 'failed';
      this.metrics.jobs[job.id].error = String(err);
      this.emitter.emit('failed', job.id, err);
    } finally {
      this.running -= 1;
      setImmediate(() => this._process());
    }
  }

  getMetrics() {
    const w = this.metrics.waits;
    const d = this.metrics.durations;
    const g = this.metrics.grpcLatencies;
    return {
      queue_depth: this.queue.length,
      total_jobs: Object.keys(this.metrics.jobs).length,
      waits_ms_p50: percentile(w, 50),
      waits_ms_p95: percentile(w, 95),
      durations_ms_p50: percentile(d, 50),
      durations_ms_p95: percentile(d, 95),
      grpc_latency_ms_p95: percentile(g, 95),
    };
  }
}

export function createQueue(processFn, opts = {}) {
  const useMock = process.env.USE_MOCK_QUEUE !== 'false';
  if (useMock) {
    return new InMemoryQueue(processFn, opts);
  }
  // BullMQ path (requires Redis)
  const { Queue, Worker } = require('bullmq');
  const connection = { host: process.env.REDIS_HOST || '127.0.0.1', port: Number(process.env.REDIS_PORT) || 6379 };
  const queue = new Queue(opts.queueName || 'ingest', { connection });
  const emitter = new EventEmitter();
  const metrics = { jobs: {} };
  const worker = new Worker(opts.queueName || 'ingest', async job => {
    const res = await processFn({ id: job.id, data: job.data });
    metrics.jobs[job.id] = { status: 'completed', result: res };
    emitter.emit('completed', job.id, res);
    return res;
  }, { connection, concurrency: opts.concurrency || 2 });
  return {
    add: async (data) => {
      const job = await queue.add(opts.jobName || 'ingest', data);
      metrics.jobs[job.id] = { status: 'queued', enqueuedAt: Date.now() };
      return { id: job.id, data, enqueuedAt: Date.now() };
    },
    onComplete: (fn) => emitter.on('completed', fn),
    getJob: (id) => metrics.jobs[id] || null,
    getMetrics: () => ({ queue_depth: queue.count() }),
  };
}
