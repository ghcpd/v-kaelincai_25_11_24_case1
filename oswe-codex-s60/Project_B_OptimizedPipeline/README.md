# Project B – Optimized Pipeline

Async Node.js ingestion with queue (BullMQ-compatible in-memory fallback), gRPC communication to a Python service using streaming `pyarrow` ingestion, `polars` parallel aggregations, and batched SQLite inserts. WebSocket notifications are emitted when jobs complete.

## Setup
```bash
cd Project_B_OptimizedPipeline
./setup.sh
```
(On Windows, run via Git Bash; the script activates `.venv` accordingly.)

## Run tests
```bash
./run_tests.sh
```
This will:
- Ensure dependencies are installed
- Start the Python gRPC server
- Start the Node.js server with in-process worker and mock queue
- Run load scenarios from `../test_scenarios.json`
- Collect metrics into `results/optimized_metrics.json` and `results/optimized_summary.md`
- Write logs to `logs/`

## Key components
- `src/server.js` – Express server; enqueues requests; emits WebSocket callbacks; exposes `/metrics` and `/job/:id`.
- `src/grpc_client.js` – Reusable gRPC client with streaming buffer support.
- `src/queue.js` – In-memory queue with the same interface; optional BullMQ/Redis backend.
- `src/pyserver/server.py` – gRPC server using `grpc.aio`.
- `src/pyserver/processor.py` – `pyarrow` streaming read, `polars` aggregations, batched SQLite inserts (`data/reporting.db`).
- `tests/test_pipeline.py` – Test harness; submits jobs concurrently, polls for completion, aggregates metrics.

## Notes & Limitations
- Default tests use the in-memory queue to avoid Redis dependency; set `USE_MOCK_QUEUE=false` and run a Redis instance to exercise BullMQ.
- WebSocket notifications are supported but tests poll `/job/:id` for simplicity.
- CPU metrics use `psutil`; values are approximate.
- SQLite is used for persistence; tuned with WAL + batched inserts.
