# Project Directory Structure

```
Claude-Sonnet-4.5/
│
├── 📄 README.md                              # Main project documentation
├── 📄 EXECUTION_GUIDE.md                     # Step-by-step execution instructions
├── 📄 DELIVERABLES.md                        # Complete deliverables checklist
├── 📄 QUICK_REFERENCE.md                     # Quick reference card
├── 📄 DIRECTORY_STRUCTURE.md                 # This file
│
├── 🔧 run_all.sh                             # Master execution script (Linux/Mac)
├── 🔧 run_all.bat                            # Master execution script (Windows)
├── 🐍 generate_comparison.py                 # Comparison report generator
├── 🐳 docker-compose.yml                     # Multi-container orchestration
│
├── 📊 test_scenarios.json                    # 5 test scenarios with expected metrics
│
├── 📋 compare_report.md                      # [Generated] Comprehensive comparison
├── 📂 results/                               # [Generated] Aggregated results
│   ├── 📂 baseline/                          # Project A results
│   │   ├── results_pre.json
│   │   ├── baseline_metrics.json
│   │   └── log_pre.txt
│   ├── 📂 optimized/                         # Project B results
│   │   ├── results_post.json
│   │   ├── optimized_metrics.json
│   │   └── log_post.txt
│   └── comparison_summary.json               # JSON metrics summary
│
├── 📁 Project_A_BaselinePipeline/
│   │
│   ├── 📂 src/                               # Source code
│   │   ├── server.py                         # Synchronous Flask server
│   │   ├── ingestor.py                       # Pandas full-file CSV processing
│   │   └── init_db.py                        # SQLite database initialization
│   │
│   ├── 📂 tests/                             # Test suite
│   │   └── test_baseline.py                  # 5 test scenarios + data generators
│   │
│   ├── 📂 logs/                              # [Generated] Test execution logs
│   │   └── log_pre.txt
│   │
│   ├── 📂 results/                           # [Generated] Test results
│   │   ├── results_pre.json                  # Detailed scenario results
│   │   └── baseline_metrics.json             # Aggregated metrics
│   │
│   ├── 📂 data/                              # [Generated] Database and CSV files
│   │   ├── baseline.db                       # SQLite database
│   │   └── *.csv                             # Generated test CSV files
│   │
│   ├── 📄 README.md                          # Project documentation
│   ├── 📄 requirements.txt                   # Python dependencies
│   │
│   ├── 🔧 setup.sh                           # Environment setup (Linux/Mac)
│   ├── 🔧 setup.bat                          # Environment setup (Windows)
│   ├── 🔧 run_tests.sh                       # Test execution (Linux/Mac)
│   ├── 🔧 run_tests.bat                      # Test execution (Windows)
│   │
│   ├── 🐳 Dockerfile                         # Container support
│   └── 📂 venv/                              # [Generated] Python virtual environment
│
└── 📁 Project_B_OptimizedPipeline/
    │
    ├── 📂 src/                               # Source code
    │   ├── server.py                         # Async FastAPI server (job queue + WebSocket)
    │   ├── ingestor.py                       # PyArrow/Polars streaming ingestion
    │   ├── grpc_server.py                    # gRPC streaming service
    │   ├── init_db.py                        # Optimized SQLite database
    │   ├── ingestion_pb2.py                  # [Generated] gRPC protocol buffer
    │   └── ingestion_pb2_grpc.py             # [Generated] gRPC service stubs
    │
    ├── 📂 proto/                             # Protocol definitions
    │   └── ingestion.proto                   # gRPC service definition
    │
    ├── 📂 tests/                             # Test suite
    │   └── test_optimized.py                 # 7 test scenarios + optimizations
    │
    ├── 📂 logs/                              # [Generated] Test execution logs
    │   └── log_post.txt
    │
    ├── 📂 results/                           # [Generated] Test results
    │   ├── results_post.json                 # Detailed scenario results
    │   └── optimized_metrics.json            # Aggregated metrics
    │
    ├── 📂 data/                              # [Generated] Database and CSV files
    │   ├── optimized.db                      # Optimized SQLite database
    │   └── *.csv                             # Generated test CSV files
    │
    ├── 📄 README.md                          # Project documentation
    ├── 📄 requirements.txt                   # Python dependencies (FastAPI, PyArrow, Polars, gRPC)
    │
    ├── 🔧 setup.sh                           # Environment setup + gRPC compilation (Linux/Mac)
    ├── 🔧 setup.bat                          # Environment setup + gRPC compilation (Windows)
    ├── 🔧 run_tests.sh                       # Test execution (Linux/Mac)
    ├── 🔧 run_tests.bat                      # Test execution (Windows)
    │
    ├── 🐳 Dockerfile                         # Container support
    └── 📂 venv/                              # [Generated] Python virtual environment
```

---

## File Legend

| Icon | Type | Description |
|------|------|-------------|
| 📄 | Documentation | Markdown documentation files |
| 🔧 | Script | Executable shell/batch scripts |
| 🐍 | Python | Python source code |
| 🐳 | Docker | Container configuration |
| 📊 | Data | JSON/CSV data files |
| 📋 | Report | Generated reports |
| 📂 | Directory | Folder containing files |
| 📁 | Project | Main project directory |

---

## File Count Summary

### Root Directory
- **Documentation**: 5 files (README, EXECUTION_GUIDE, DELIVERABLES, QUICK_REFERENCE, DIRECTORY_STRUCTURE)
- **Scripts**: 3 files (run_all.sh, run_all.bat, generate_comparison.py)
- **Configuration**: 2 files (test_scenarios.json, docker-compose.yml)
- **Generated**: 2 items (compare_report.md, results/)

### Project A (Baseline)
- **Source Code**: 3 files
- **Tests**: 1 file
- **Documentation**: 1 file (README)
- **Configuration**: 2 files (requirements.txt, Dockerfile)
- **Scripts**: 4 files (setup.sh/bat, run_tests.sh/bat)
- **Generated**: 3 directories (logs/, results/, data/)

### Project B (Optimized)
- **Source Code**: 4 files (+ 2 generated from proto)
- **Proto**: 1 file
- **Tests**: 1 file
- **Documentation**: 1 file (README)
- **Configuration**: 2 files (requirements.txt, Dockerfile)
- **Scripts**: 4 files (setup.sh/bat, run_tests.sh/bat)
- **Generated**: 3 directories (logs/, results/, data/)

### Total Files
- **Source Code**: 8 Python modules
- **Test Suites**: 2 files
- **Documentation**: 8 markdown files
- **Scripts**: 11 executable scripts
- **Configuration**: 6 files
- **Proto Definitions**: 1 file

**Total**: ~40 files + generated artifacts

---

## Key Directories

### Source Code Locations

| Component | Location |
|-----------|----------|
| Baseline Server | `Project_A_BaselinePipeline/src/server.py` |
| Baseline Ingestor | `Project_A_BaselinePipeline/src/ingestor.py` |
| Optimized Server | `Project_B_OptimizedPipeline/src/server.py` |
| Optimized Ingestor | `Project_B_OptimizedPipeline/src/ingestor.py` |
| gRPC Server | `Project_B_OptimizedPipeline/src/grpc_server.py` |

### Test Locations

| Test Suite | Location |
|------------|----------|
| Baseline Tests | `Project_A_BaselinePipeline/tests/test_baseline.py` |
| Optimized Tests | `Project_B_OptimizedPipeline/tests/test_optimized.py` |
| Test Scenarios | `test_scenarios.json` (root) |

### Results Locations

| Result Type | Location |
|-------------|----------|
| Baseline Results | `Project_A_BaselinePipeline/results/` |
| Optimized Results | `Project_B_OptimizedPipeline/results/` |
| Aggregated Results | `results/` (root) |
| Comparison Report | `compare_report.md` (root) |

---

## Generated Files (After Execution)

These files/directories are created when you run the tests:

### Root Level
```
compare_report.md
results/
├── baseline/
│   ├── results_pre.json
│   ├── baseline_metrics.json
│   └── log_pre.txt
├── optimized/
│   ├── results_post.json
│   ├── optimized_metrics.json
│   └── log_post.txt
└── comparison_summary.json
```

### Project A
```
Project_A_BaselinePipeline/
├── venv/
├── logs/
│   └── log_pre.txt
├── results/
│   ├── results_pre.json
│   └── baseline_metrics.json
└── data/
    ├── baseline.db
    └── test_*.csv
```

### Project B
```
Project_B_OptimizedPipeline/
├── venv/
├── src/
│   ├── ingestion_pb2.py        # Generated from proto
│   └── ingestion_pb2_grpc.py   # Generated from proto
├── logs/
│   └── log_post.txt
├── results/
│   ├── results_post.json
│   └── optimized_metrics.json
└── data/
    ├── optimized.db
    └── test_*.csv
```

---

## Important Paths for Review

### Must Read (in order)
1. `README.md` - Project overview
2. `QUICK_REFERENCE.md` - Quick start guide
3. `EXECUTION_GUIDE.md` - Detailed instructions
4. `compare_report.md` - Main deliverable (generated after run)

### Source Code Review
1. `Project_A_BaselinePipeline/src/ingestor.py` - Baseline bottlenecks
2. `Project_B_OptimizedPipeline/src/ingestor.py` - Optimizations
3. `Project_A_BaselinePipeline/src/server.py` - Synchronous server
4. `Project_B_OptimizedPipeline/src/server.py` - Async server

### Test Review
1. `test_scenarios.json` - Test scenario definitions
2. `Project_A_BaselinePipeline/tests/test_baseline.py` - Baseline tests
3. `Project_B_OptimizedPipeline/tests/test_optimized.py` - Optimized tests

### Results Review (After Execution)
1. `compare_report.md` - Comprehensive comparison
2. `results/comparison_summary.json` - JSON metrics
3. `results/baseline/results_pre.json` - Detailed baseline results
4. `results/optimized/results_post.json` - Detailed optimized results

---

## Navigation Tips

### To run everything:
```bash
cd Claude-Sonnet-4.5
./run_all.sh  # or run_all.bat on Windows
```

### To view main results:
```bash
cat compare_report.md
```

### To check test logs:
```bash
cat results/baseline/log_pre.txt
cat results/optimized/log_post.txt
```

### To start servers manually:
```bash
# Baseline
cd Project_A_BaselinePipeline
source venv/bin/activate
python src/server.py

# Optimized
cd Project_B_OptimizedPipeline
source venv/bin/activate
python src/server.py  # FastAPI on :8000
# python src/grpc_server.py  # gRPC on :50051 (optional)
```

---

**This structure provides a complete, self-contained performance optimization evaluation system.**
