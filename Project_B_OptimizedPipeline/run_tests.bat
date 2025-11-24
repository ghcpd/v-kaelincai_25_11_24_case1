@echo off
echo === Running Project B - Optimized Pipeline Tests ===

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
pytest tests\test_optimized.py -v -s --tb=short > logs\log_post.txt 2>&1
type logs\log_post.txt

REM Generate summary metrics
python -c "import json; import os; from datetime import datetime; data = json.load(open('results/results_post.json')) if os.path.exists('results/results_post.json') else {'test_results': []}; test_results = data.get('test_results', []); total_tests = len(test_results); passed_tests = sum(1 for t in test_results if t.get('status') == 'passed'); latencies = []; cpu_utils = []; throughputs = []; [latencies.append(m.get('processing_time_ms', m.get('avg_latency_ms', 0))), cpu_utils.append(m.get('cpu_util_percent', 0)), throughputs.append(m.get('throughput_rps', 0))] for t in test_results for m in [t.get('metrics', {})] if isinstance(m, dict); summary = {'project': 'Project B - Optimized Pipeline', 'timestamp': datetime.now().isoformat(), 'total_tests': total_tests, 'passed_tests': passed_tests, 'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0, 'avg_latency_ms': sum(latencies) / len(latencies) if latencies else 0, 'max_latency_ms': max(latencies) if latencies else 0, 'avg_cpu_util': sum(cpu_utils) / len(cpu_utils) if cpu_utils else 0, 'avg_throughput_rps': sum(throughputs) / len(throughputs) if throughputs else 0, 'improvements': {'streaming': True, 'batched_inserts': True, 'async_queue': True, 'grpc_ready': True, 'websocket_notifications': True}}; json.dump(summary, open('results/optimized_metrics.json', 'w'), indent=2); print('\n=== Optimized Metrics Summary ==='); print(json.dumps(summary, indent=2))"

echo.
echo === Optimized Tests Complete ===
echo Results saved to:
echo   - results\results_post.json
echo   - results\optimized_metrics.json
echo   - logs\log_post.txt
pause
