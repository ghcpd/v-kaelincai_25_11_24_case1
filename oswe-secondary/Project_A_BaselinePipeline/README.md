# Project A — Baseline Real-Time Reporting Pipeline

This baseline pipeline implements a synchronous Node.js /ingest handler that spawns a Python process to process CSVs with Pandas and inserts rows individually into SQLite. The handler waits for the Python process to complete, which blocks the event loop and is intentionally unoptimized.

Key points:
- Node.js Express server with /ingest endpoint accepts CSV uploads
- Node.js spawns Python (`python3 baseline_ingest.py`) with the uploaded file path and waits for response
- Python script reads CSV using Pandas (full-file read), inserts rows into SQLite individually (commits per-row), and returns status
- Basic logging and metrics are saved to `results/baseline_metrics.json` and `logs/`

Use `run_tests.sh` to run a set of benchmark scenarios and generate `results_pre.json`.

Prerequisites (tested on Windows with PowerShell):
- Python 3.11+ (or 3.10)
- Node.js 18+
- pip packages installed by `setup.sh` in this project

To run (basic):
1. Run setup: `.

un_tests.sh`