# Project A – Baseline Pipeline

Synchronous Node.js `POST /ingest` handler that blocks while invoking a Python child process. Python uses Pandas to read full CSV files and inserts rows into SQLite one-by-one. Metrics are collected for request latency, Node event-loop lag, CPU, and SQLite lock waits.

## Setup
```bash
cd Project_A_BaselinePipeline
./setup.sh
```
(On Windows, run via Git Bash; the script activates `.venv` accordingly.)

## Run tests
```bash
./run_tests.sh
```
This will:
- Ensure dependencies are installed
- Start the Node server
- Run load scenarios from `../test_scenarios.json`
- Collect metrics into `results/baseline_metrics.json` and `results/baseline_summary.md`
- Write logs to `logs/`

## Key components
- `src/server.js` – Express server, synchronous `child_process.spawnSync` call to Python.
- `src/python_processor.py` – Pandas full-file read; per-row SQLite inserts (`data/reporting.db`).
- `src/db_setup.py` – Initialize SQLite schema.
- `tests/test_pipeline.py` – Test harness; invokes HTTP load generator and aggregates metrics.

## Notes & Limitations
- Event-loop blocking is expected; latency may spike under load.
- Per-row commits increase lock contention and I/O.
- CPU metrics are approximate (`psutil`).
- SQLite is used for simplicity; no WAL tuning beyond defaults.
