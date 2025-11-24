# Project A: Baseline Pipeline

## Overview

This is the unoptimized baseline implementation of a real-time reporting ingestion pipeline. It demonstrates the performance pain points that motivate optimization:

- **Blocking Ingestion**: Node.js handler blocks on Python subprocess call
- **Full-File Processing**: Pandas-like full-file reads (no streaming)
- **Per-Row Inserts**: Individual SQLite inserts with per-row lock overhead
- **Synchronous Processing**: No queue, no async workers, no parallelization

## Architecture

```
Node.js /ingest Handler
    ↓ (blocking subprocess call)
Python CSVProcessor
    ├─ Read entire CSV into memory (~1.8s for 5MB)
    ├─ Insert records one-by-one (lock contention)
    └─ Calculate aggregations synchronously
    ↓
SQLite Database (single connection, per-row locks)
```

## Performance Characteristics

**Expected Baseline Metrics:**
- **P95 Latency**: ~2000-4000 ms per request
- **Throughput**: ~5-10 requests/sec (rate-limited by serial processing)
- **CPU Utilization**: ~40-60% (mostly I/O bound)
- **SQLite Lock Wait**: ~200-500 ms per request
- **Memory**: Grows linearly with CSV file size

## Setup

### Prerequisites
- Python 3.8+
- pip
- virtualenv

### Installation

**Linux/macOS:**
```bash
bash setup.sh
```

**Windows:**
```batch
setup.bat
```

This script creates a virtual environment and installs dependencies.

## Running Tests

### All Scenarios
```bash
# Linux/macOS
bash run_tests.sh

# Windows
run_tests.bat
```

### Individual Test
```bash
source venv/bin/activate  # or venv\Scripts\activate on Windows
python tests/test_baseline.py
```

## Test Scenarios

The baseline pipeline runs through 5 scenarios defined in `../shared/test_scenarios.json`:

1. **Normal Load** (100 requests @ 10 rps)
   - Baseline operational scenario
   - Expected: ~1-2 second P95 latency

2. **Burst Load** (300 requests @ 60 rps for 5 seconds)
   - High-volume spike test
   - Expected: P95 latency ~3-4 seconds, potential timeouts
   - Demonstrates event-loop starvation

3. **Malformed CSV**
   - Missing columns, invalid types, corrupted records
   - Expected: Graceful degradation, partial ingestion

4. **Mixed-Type Payload**
   - Non-string fields, nested JSON, binary data
   - Expected: Type coercion, some records fail

5. **Nested Transform Stress**
   - Complex aggregations and window functions
   - Expected: Peak CPU, increased latency

## Output Files

After running tests, check:

- **logs/baseline_test.log**: Full debug log of test execution
- **results/baseline_results.json**: Detailed metrics per scenario
  - Latency percentiles (P50, P95, P99)
  - Throughput (requests/sec)
  - CPU and memory utilization
  - Error counts and details

### Results Format

```json
{
  "timestamp": 1234567890.123,
  "project": "Project_A_Baseline",
  "scenarios": [
    {
      "scenario_id": "normal_load",
      "scenario_name": "Normal Load - 100 requests at 10 rps",
      "metrics": {
        "duration_seconds": 12.5,
        "request_count": 100,
        "error_count": 0,
        "error_rate": 0.0,
        "latency_ms": {
          "min": 800,
          "max": 3500,
          "mean": 1850,
          "p50": 1700,
          "p95": 2500,
          "p99": 3200
        },
        "throughput_rps": 8.0,
        "cpu_util_percent": {"mean": 45.2, "max": 58.5},
        "memory_mb": {"mean": 128.5, "max": 156.2},
        "sqlite_lock_ms": {"total": 450, "mean": 4.5, "max": 85}
      },
      "validations": {
        "status": "pass",
        "latency_check": "pass",
        "throughput_check": "pass",
        "cpu_check": "pass"
      }
    }
  ],
  "summary": {
    "total_scenarios": 5,
    "passed_scenarios": 4,
    "failed_scenarios": 1,
    "pass_rate": 80.0
  }
}
```

## Operational Impact

### For End Users
- UI "processing" indicators persist for 2-4 seconds
- Page appears frozen during ingestion
- High-volume periods cause request timeouts

### For Infrastructure
- Node.js event loop starved during CSV processing
- Rapid accumulation of pending requests during bursts
- SQLite contention limits throughput to ~8 rps

### Common Bottlenecks
1. **CSV Reading**: Pandas full-file read blocks for ~1.8s
2. **Per-Row Inserts**: ~10-50 ms per row × 50k rows = significant overhead
3. **Lock Contention**: Multiple simultaneous reads wait for write locks
4. **Blocking Architecture**: No parallelization or async processing

## Limitations

- **Mocked Load Generation**: Uses simple sleep() for rate limiting, not real concurrent connections
- **Simplified CPU Metrics**: Uses process-level CPU percentage, not system-wide allocation
- **Single-Database Testing**: SQLite only, no multi-node validation
- **No Network Simulation**: Ignores gRPC, inter-process communication overhead

## Code Structure

```
Project_A_BaselinePipeline/
├── src/
│   └── baseline_pipeline.py      # Core pipeline implementation
├── tests/
│   └── test_baseline.py          # Test runner and scenario executor
├── logs/                         # Generated test logs
├── results/                      # Generated metrics and results
├── requirements.txt              # Python dependencies
├── setup.sh / setup.bat          # Environment setup
└── run_tests.sh / run_tests.bat  # Test runner scripts
```

## Dependencies

- **pandas**: Full-file CSV reading (simulating real-world Pandas usage)
- **psutil**: CPU and memory profiling

## Next Steps

After running the baseline tests, compare results with Project B (Optimized Pipeline) using the shared `run_all.sh` script and `compare_report.md`.

Key improvements in Project B:
- Streaming CSV ingestion (PyArrow)
- Async queue-based processing (BullMQ equivalent)
- Batched SQLite inserts
- gRPC for cross-service communication
- ~3-5x latency reduction
- ~5-10x throughput improvement

