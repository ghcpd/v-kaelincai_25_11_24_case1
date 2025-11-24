# Real-Time Reporting Pipeline – Performance Optimization

This workspace contains two projects:
- **Project A (Baseline)**: Synchronous Node.js handler invoking Python via `child_process`, Pandas full-file reads, per-row SQLite inserts.
- **Project B (Optimized)**: Async queue-based ingestion (BullMQ-compatible), gRPC communication to Python `pyarrow`/`polars` service, batched SQLite inserts, WebSocket notifications.

Shared artifacts:
- `test_scenarios.json` – Defines ≥5 load/edge-case scenarios.
- `shared/` – CSV generators and HTTP load utilities.
- `run_all.sh` – Runs both projects’ tests and aggregates results into `compare_report.md`.

## Quickstart
```bash
# From workspace root
./run_all.sh
```
This will:
1. Run baseline tests (`Project_A_BaselinePipeline/run_tests.sh`).
2. Run optimized tests (`Project_B_OptimizedPipeline/run_tests.sh`).
3. Aggregate results into `results/compare_metrics.json` and `compare_report.md`.

Use Git Bash on Windows to execute `.sh` scripts.

## Outputs
- `Project_A_BaselinePipeline/results/baseline_metrics.json` / `baseline_summary.md`
- `Project_B_OptimizedPipeline/results/optimized_metrics.json` / `optimized_summary.md`
- `results/compare_metrics.json` / `compare_report.md`

## Notes
- Optimized project uses an in-memory queue by default to avoid Redis dependency; set `USE_MOCK_QUEUE=false` with Redis running to exercise BullMQ.
- gRPC server listens on port `50051`; Node optimized server listens on `4000`.
- SQLite databases are stored under each project’s `data/` directory.

## Common Pitfalls
- **Queue misconfiguration**: Ensure Redis is running or use the mock queue (default).
- **Chunk misalignment**: gRPC client streams buffer chunks; processor uses `pyarrow` with tolerant fallbacks to Pandas.
- **Batched insert rollback**: Errors are logged; batches retry on lock.
- **gRPC reconnect storms**: Client reuses a single channel; no per-request reconnect.
- **Pandas fallback**: Activated when `pyarrow` parsing fails (malformed CSVs).
