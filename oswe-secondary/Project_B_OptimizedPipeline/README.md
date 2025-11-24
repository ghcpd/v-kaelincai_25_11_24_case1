# Project B — Optimized Real-Time Reporting Pipeline

This optimized pipeline improves performance by using an asynchronous queue on Node.js, gRPC for language-agnostic and low-latency RPC, streaming CSV ingestion using PyArrow and Polars, parallel aggregations, and batched writes into SQLite.

Key points:
- Node.js Express server with /ingest endpoint performs validation and enqueues tasks into BullMQ (requires Redis)
- Worker(s) dequeue tasks and invoke Python via gRPC to stream CSV content
- Python (FastAPI) supports a streaming gRPC endpoint that accepts CSV chunks and uses Polars/pyarrow to process streaming data; it batches SQLite insert statements to reduce write-lock contention
- The system logs performance metrics and writes `results_post.json` and `logs/`

Use `run_tests.sh` to setup and run load tests and produce results for comparison.

Prerequisites:
- Python 3.11+
- Node.js 18+
- Redis for BullMQ (optional and spawned by Docker compose via setup)
- pip packages via `setup.sh` in this project

To run (basic):
1. Run setup: `.

un_tests.sh` (see README for more details)