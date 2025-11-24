# Project A - Baseline Pipeline

## Overview
Synchronous real-time reporting pipeline with blocking operations, representing the pre-optimization state.

## Architecture

### Components
- **Flask Server** (`src/server.py`): Synchronous HTTP endpoint that blocks during CSV processing
- **Pandas Ingestor** (`src/ingestor.py`): Full-file CSV reads with row-by-row SQLite inserts
- **SQLite Database**: Individual row commits causing lock contention

### Known Bottlenecks
1. **Blocking I/O**: Flask handler blocks event loop while waiting for Python subprocess
2. **Full-File Reads**: Pandas loads entire 5MB CSV into memory (~1.8s)
3. **Individual Inserts**: Each row commits separately, causing excessive lock contention
4. **High CPU Usage**: 85-95% CPU utilization under load
5. **Poor Scalability**: P95 latency reaches 4s at 600 RPM

## Setup

### Prerequisites
- Python 3.8+
- pip

### Installation
```bash
# Make setup script executable
chmod +x setup.sh

# Run setup
./setup.sh
```

This will:
- Create a virtual environment
- Install dependencies from `requirements.txt`
- Initialize SQLite database
- Create necessary directories

## Running Tests

```bash
# Make test script executable
chmod +x run_tests.sh

# Run all test scenarios
./run_tests.sh
```

### Test Scenarios
1. **Normal Load**: 60 RPM, well-formed CSV
2. **Burst Load**: 600 RPM, simulates traffic spike
3. **Malformed CSV**: Schema violations, corrupted data
4. **Mixed Type Payload**: Non-string data, nested JSON, binary
5. **Nested Transformation**: Complex aggregations, 30+ columns

## Performance Characteristics

### Expected Metrics (Baseline)
- **P50 Latency**: 1800-2200ms
- **P95 Latency**: 4000-8000ms
- **Throughput**: 0.4-1.0 RPS
- **CPU Utilization**: 85-95%
- **SQLite Lock Wait**: 200-500ms per operation
- **Success Rate**: 40-70% under stress

## Output Files

### Results
- `results/results_pre.json`: Detailed test results per scenario
- `results/baseline_metrics.json`: Aggregated performance metrics
- `logs/log_pre.txt`: Full test execution logs

### Metrics Format
```json
{
  "project": "baseline",
  "timestamp": "2025-11-24T...",
  "test_results": [
    {
      "scenario": "scenario_1_normal_load",
      "status": "passed",
      "metrics": {
        "total_rows": 5000,
        "processing_time_ms": 1850.3,
        "cpu_util_percent": 87.5,
        "sqlite_lock_ms": 215.6,
        "status": "success"
      }
    }
  ]
}
```

## Common Issues

### High Latency
- **Cause**: Full-file Pandas reads + individual row inserts
- **Impact**: Each 5MB CSV takes 1.8-4s to process
- **Expected**: This is baseline behavior, will be optimized in Project B

### Event Loop Blocking
- **Cause**: Synchronous subprocess calls
- **Impact**: Server cannot handle concurrent requests efficiently
- **Expected**: Demonstrates need for async queue processing

### Lock Contention
- **Cause**: Individual row commits
- **Impact**: SQLite lock waits average 200-500ms
- **Expected**: Will be resolved with batched inserts in Project B

## Limitations

1. **No Streaming**: Entire CSV must fit in memory
2. **No Async Processing**: Blocks server thread during processing
3. **No Batching**: Each row inserted individually
4. **No Connection Pooling**: Creates new DB connection per request
5. **Limited Error Handling**: Fails fast on malformed data

## Next Steps

See **Project B - Optimized Pipeline** for:
- Async queue processing (BullMQ simulation)
- Streaming CSV ingestion (PyArrow)
- Batched SQLite inserts
- gRPC communication
- WebSocket notifications
- Parallel processing (Polars)
