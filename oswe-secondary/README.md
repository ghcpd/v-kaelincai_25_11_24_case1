# Real-Time Reporting Pipeline — Baseline vs Optimized

This workspace contains two project folders:
- `Project_A_BaselinePipeline`: baseline synchronous pipeline
- `Project_B_OptimizedPipeline`: optimized pipeline with queue, streaming ingestion, gRPC and batched DB writes

Use `run_all.sh` to run both projects' tests and produce comparative artifacts including `compare_report.md`.

Note: This workspace uses Docker Compose to run Redis for the optimized queue. Ensure Docker is installed and running when invoking optimized tests.

Requirements:
- Python 3.10+ (with venv), Node.js 18+
- Docker (for Redis for optimized tests)

A Windows PowerShell user can run the scripts under WSL or Git Bash, or adapt `setup.sh` and `run_tests.sh` into `setup.ps1`.

Run both tests with:

```
./run_all.sh
```

Outputs:
- `Project_A_BaselinePipeline/results/` — baseline metrics and summary
- `Project_B_OptimizedPipeline/results/` — optimized metrics and summary
- `compare_report.md` — aggregated comparison report
