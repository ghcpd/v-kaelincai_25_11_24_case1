@echo off
echo === Running Project A - Baseline Pipeline Tests ===

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Create directories
if not exist logs mkdir logs
if not exist results mkdir results
if not exist data mkdir data

REM Initialize database
python src\init_db.py

REM Run tests
echo Running pytest suite...
pytest tests\test_baseline.py -v -s --tb=short > logs\log_pre.txt 2>&1
type logs\log_pre.txt

REM Generate summary metrics
python -c "import json; import os; from datetime import datetime; data = json.load(open('results/results_pre.json')) if os.path.exists('results/results_pre.json') else {'test_results': []}; test_results = data.get('test_results', []); total_tests = len(test_results); passed_tests = sum(1 for t in test_results if t.get('status') == 'passed'); latencies = [m.get('processing_time_ms', 0) for t in test_results for m in [t.get('metrics', {})] if 'processing_time_ms' in m]; cpu_utils = [m.get('cpu_util_percent', 0) for t in test_results for m in [t.get('metrics', {})] if 'cpu_util_percent' in m]; summary = {'project': 'Project A - Baseline Pipeline', 'timestamp': datetime.now().isoformat(), 'total_tests': total_tests, 'passed_tests': passed_tests, 'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0, 'avg_latency_ms': sum(latencies) / len(latencies) if latencies else 0, 'max_latency_ms': max(latencies) if latencies else 0, 'avg_cpu_util': sum(cpu_utils) / len(cpu_utils) if cpu_utils else 0}; json.dump(summary, open('results/baseline_metrics.json', 'w'), indent=2); print('\n=== Baseline Metrics Summary ==='); print(json.dumps(summary, indent=2))"

echo.
echo === Baseline Tests Complete ===
echo Results saved to:
echo   - results\results_pre.json
echo   - results\baseline_metrics.json
echo   - logs\log_pre.txt
pause
