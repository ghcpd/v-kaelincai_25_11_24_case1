# Execution Guide - Performance Optimization Evaluation

## Quick Start (Recommended)

### Windows

```cmd
cd d:\Downloads\kaelin\Claude-Sonnet-4.5
run_all.bat
```

### Linux/Mac

```bash
cd /path/to/Claude-Sonnet-4.5
chmod +x run_all.sh Project_A_BaselinePipeline/*.sh Project_B_OptimizedPipeline/*.sh
./run_all.sh
```

**This single command runs everything!** Estimated time: 3-5 minutes

## What Gets Executed

The `run_all` script performs the following steps automatically:

### Step 1: Project A - Baseline Pipeline
1. Creates Python virtual environment
2. Installs dependencies (Pandas, Flask, etc.)
3. Initializes SQLite database
4. Generates test CSV files
5. Runs 5 test scenarios
6. Collects performance metrics
7. Saves results to `results/baseline/`

### Step 2: Project B - Optimized Pipeline
1. Creates Python virtual environment
2. Installs dependencies (FastAPI, PyArrow, Polars, gRPC)
3. Generates gRPC protocol buffer code
4. Initializes optimized SQLite database
5. Generates test CSV files
6. Runs 5+ test scenarios
7. Collects performance metrics
8. Saves results to `results/optimized/`

### Step 3: Aggregation & Comparison
1. Copies results to central `results/` directory
2. Runs comparison analysis
3. Generates `compare_report.md`
4. Creates `comparison_summary.json`

## Expected Output

You should see output similar to:

```
==============================================
Running Complete Performance Optimization Test
==============================================

Step 1: Running Project A - Baseline Pipeline
----------------------------------------------
=== Setting up Project A - Baseline Pipeline ===
Creating virtual environment...
Installing dependencies...
...
=== Running Project A - Baseline Pipeline Tests ===
Running pytest suite...
test_baseline.py::TestBaselinePipeline::test_scenario_1_normal_load PASSED
test_baseline.py::TestBaselinePipeline::test_scenario_2_burst_load PASSED
test_baseline.py::TestBaselinePipeline::test_scenario_3_malformed_csv PASSED
test_baseline.py::TestBaselinePipeline::test_scenario_4_mixed_type_payload PASSED
test_baseline.py::TestBaselinePipeline::test_scenario_5_nested_transformation PASSED

=== Baseline Metrics Summary ===
{
  "project": "Project A - Baseline Pipeline",
  "avg_latency_ms": 1850.5,
  "avg_cpu_util": 87.2,
  "success_rate": 80.0
}

Step 2: Running Project B - Optimized Pipeline
----------------------------------------------
...
=== Optimized Metrics Summary ===
{
  "project": "Project B - Optimized Pipeline",
  "avg_latency_ms": 425.3,
  "avg_cpu_util": 52.1,
  "success_rate": 100.0,
  "avg_throughput_rps": 9.8
}

Step 4: Generating Comparison Report
----------------------------------------------
✓ Comparison report generated: compare_report.md
✓ JSON summary generated: results/comparison_summary.json

==============================================
All Tests Complete!
==============================================

Results available in:
  - results/baseline/    (Project A results)
  - results/optimized/   (Project B results)
  - compare_report.md    (Comprehensive comparison)
  - results/comparison_summary.json
```

## Verifying Results

### 1. Check Comparison Report

```bash
# Windows
type compare_report.md

# Linux/Mac
cat compare_report.md
```

Should contain:
- Executive Summary with improvement percentages
- Detailed metrics comparison table
- Scenario-by-scenario analysis
- Pass/fail matrix
- Performance bottlenecks resolved
- Edge case handling improvements

### 2. Check JSON Results

```bash
# Windows
type results\comparison_summary.json

# Linux/Mac
cat results/comparison_summary.json
```

Should show:
- Baseline metrics
- Optimized metrics
- Improvement percentages

### 3. Verify All Test Files Exist

```bash
# Should see these files
ls -la results/baseline/
  - results_pre.json
  - baseline_metrics.json
  - log_pre.txt

ls -la results/optimized/
  - results_post.json
  - optimized_metrics.json
  - log_post.txt
```

## Manual Step-by-Step Execution

If you prefer to run each project separately:

### Project A Only

```bash
cd Project_A_BaselinePipeline

# Windows
setup.bat
run_tests.bat

# Linux/Mac
./setup.sh
./run_tests.sh

# View results
cat results/results_pre.json
cat results/baseline_metrics.json
```

### Project B Only

```bash
cd Project_B_OptimizedPipeline

# Windows
setup.bat
run_tests.bat

# Linux/Mac
./setup.sh
./run_tests.sh

# View results
cat results/results_post.json
cat results/optimized_metrics.json
```

### Generate Comparison Manually

```bash
cd ..  # Back to root
python generate_comparison.py
cat compare_report.md
```

## Docker Execution (Alternative)

If you have Docker installed:

```bash
# Build and run both projects
docker-compose up --build

# Results will be in mounted volumes
ls Project_A_BaselinePipeline/results/
ls Project_B_OptimizedPipeline/results/
```

## Troubleshooting

### Issue: "python: command not found"

**Windows**: Ensure Python is in PATH or use `py` instead of `python`

```cmd
py -m venv venv
```

**Linux/Mac**: Install Python 3.8+

```bash
sudo apt-get install python3.10  # Debian/Ubuntu
brew install python@3.10          # macOS
```

### Issue: "Permission denied" on Linux/Mac

```bash
chmod +x run_all.sh
chmod +x Project_A_BaselinePipeline/*.sh
chmod +x Project_B_OptimizedPipeline/*.sh
```

### Issue: "pip install failed"

Upgrade pip and retry:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Issue: Virtual environment activation fails

**Windows CMD**:
```cmd
venv\Scripts\activate.bat
```

**Windows PowerShell**:
```powershell
venv\Scripts\Activate.ps1
```

**Linux/Mac**:
```bash
source venv/bin/activate
```

### Issue: Tests fail but setup succeeded

Check logs for details:

```bash
# Baseline logs
cat Project_A_BaselinePipeline/logs/log_pre.txt

# Optimized logs
cat Project_B_OptimizedPipeline/logs/log_post.txt
```

### Issue: gRPC proto generation fails

This is **optional**. Tests will run without gRPC. To fix:

```bash
pip install grpcio-tools
python -m grpc_tools.protoc -I./proto --python_out=./src --grpc_python_out=./src ./proto/ingestion.proto
```

## Understanding Test Scenarios

### Scenario 1: Normal Load
**What it tests**: Standard CSV ingestion under normal conditions  
**Expected behavior**: Baseline ~1800ms, Optimized ~400ms  
**Pass criteria**: Successful ingestion, latency difference >50%

### Scenario 2: Burst Load
**What it tests**: System under 10x normal load (600 RPM)  
**Expected behavior**: Baseline struggles/fails, Optimized handles gracefully  
**Pass criteria**: Optimized maintains high success rate, low latency

### Scenario 3: Malformed CSV
**What it tests**: Resilience against corrupted data  
**Expected behavior**: Baseline fails, Optimized skips bad rows  
**Pass criteria**: Optimized processes valid rows despite errors

### Scenario 4: Mixed Type Payload
**What it tests**: Handling of diverse data types (JSON, binary, nulls)  
**Expected behavior**: Baseline type errors, Optimized coerces types  
**Pass criteria**: Optimized successfully processes mixed data

### Scenario 5: Nested Transformation
**What it tests**: Complex processing with many columns  
**Expected behavior**: Baseline high CPU, Optimized parallel processing  
**Pass criteria**: Optimized shows lower CPU usage, faster completion

## Interpreting Results

### Good Results

✅ **Latency Reduction**: 60-80% improvement  
✅ **Throughput Increase**: 5-10x improvement  
✅ **CPU Reduction**: 30-40% lower utilization  
✅ **Success Rate**: 100% in optimized vs 60-80% baseline  
✅ **All Tests Pass**: Both projects complete successfully

### Red Flags

❌ Latency improvement <50%  
❌ Any test failures in optimized pipeline  
❌ Missing result files  
❌ Empty comparison report  
❌ CPU usage higher in optimized

## Next Steps After Execution

1. **Review Compare Report**: Read `compare_report.md` thoroughly
2. **Analyze Metrics**: Check `results/comparison_summary.json`
3. **Examine Logs**: Review detailed logs in `results/baseline/` and `results/optimized/`
4. **Test Manual API**: Start servers and test endpoints manually
5. **Extend Tests**: Add custom scenarios to `test_scenarios.json`

## Running Production Servers

### Baseline Server (Flask)

```bash
cd Project_A_BaselinePipeline
source venv/bin/activate  # or venv\Scripts\activate
python src/server.py

# Access at http://localhost:5000
# Test: curl -X POST http://localhost:5000/ingest -F "file=@sample.csv"
```

### Optimized Server (FastAPI + gRPC)

```bash
cd Project_B_OptimizedPipeline
source venv/bin/activate

# Terminal 1: FastAPI server
python src/server.py
# Access at http://localhost:8000
# Docs at http://localhost:8000/docs
# WebSocket at ws://localhost:8000/ws

# Terminal 2: gRPC server (optional)
python src/grpc_server.py
# Runs on port 50051

# Test:
# curl -X POST http://localhost:8000/ingest -F "file=@sample.csv"
# curl http://localhost:8000/metrics
```

## Performance Validation Checklist

Use this checklist to validate results:

- [ ] `run_all.sh` or `run_all.bat` executed without errors
- [ ] `compare_report.md` generated and contains all sections
- [ ] Latency reduction >50% demonstrated
- [ ] Throughput improvement >5x shown
- [ ] CPU utilization reduced by >25%
- [ ] All 5 scenarios passed in both projects
- [ ] Edge cases handled gracefully in optimized
- [ ] Results files exist in both projects
- [ ] Logs show detailed test execution
- [ ] JSON summary has valid metrics

## Time Estimates

| Task | Estimated Time |
|------|----------------|
| Full `run_all` execution | 3-5 minutes |
| Project A setup only | 30-60 seconds |
| Project A tests only | 1-2 minutes |
| Project B setup only | 45-90 seconds |
| Project B tests only | 1-2 minutes |
| Comparison generation | 5-10 seconds |

## System Requirements

**Minimum**:
- Python 3.8+
- 2 GB RAM
- 500 MB disk space
- Windows 10 / Linux / macOS

**Recommended**:
- Python 3.10+
- 4 GB RAM
- 1 GB disk space
- Multi-core CPU for parallel processing demos

## Support & Documentation

- **Main README**: `README.md`
- **Project A Docs**: `Project_A_BaselinePipeline/README.md`
- **Project B Docs**: `Project_B_OptimizedPipeline/README.md`
- **Test Scenarios**: `test_scenarios.json`
- **Comparison Report**: `compare_report.md` (generated)

---

**Ready to run?**

```bash
# Windows
run_all.bat

# Linux/Mac
./run_all.sh
```

**That's it!** 🚀
