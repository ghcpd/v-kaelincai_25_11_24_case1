#!/bin/bash

echo "=== Running Project B - Optimized Pipeline Tests ==="

# Activate virtual environment
if [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Create directories
mkdir -p logs results data

# Initialize database
python src/init_db.py

# Run tests
echo "Running pytest suite..."
pytest tests/test_optimized.py -v -s --tb=short 2>&1 | tee logs/log_post.txt

# Generate summary metrics
python -c "
import json
import os
from datetime import datetime

# Load test results
if os.path.exists('results/results_post.json'):
    with open('results/results_post.json', 'r') as f:
        data = json.load(f)
    
    # Calculate aggregate metrics
    test_results = data.get('test_results', [])
    
    total_tests = len(test_results)
    passed_tests = sum(1 for t in test_results if t.get('status') == 'passed')
    
    latencies = []
    cpu_utils = []
    throughputs = []
    
    for test in test_results:
        metrics = test.get('metrics', {})
        if isinstance(metrics, dict):
            if 'processing_time_ms' in metrics:
                latencies.append(metrics['processing_time_ms'])
            elif 'avg_latency_ms' in metrics:
                latencies.append(metrics['avg_latency_ms'])
            
            if 'cpu_util_percent' in metrics:
                cpu_utils.append(metrics['cpu_util_percent'])
            
            if 'throughput_rps' in metrics:
                throughputs.append(metrics['throughput_rps'])
    
    summary = {
        'project': 'Project B - Optimized Pipeline',
        'timestamp': datetime.now().isoformat(),
        'total_tests': total_tests,
        'passed_tests': passed_tests,
        'success_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0,
        'avg_latency_ms': sum(latencies) / len(latencies) if latencies else 0,
        'max_latency_ms': max(latencies) if latencies else 0,
        'avg_cpu_util': sum(cpu_utils) / len(cpu_utils) if cpu_utils else 0,
        'avg_throughput_rps': sum(throughputs) / len(throughputs) if throughputs else 0,
        'improvements': {
            'streaming': True,
            'batched_inserts': True,
            'async_queue': True,
            'grpc_ready': True,
            'websocket_notifications': True
        }
    }
    
    with open('results/optimized_metrics.json', 'w') as f:
        json.dump(summary, f, indent=2)
    
    print('\\n=== Optimized Metrics Summary ===')
    print(json.dumps(summary, indent=2))
else:
    print('No results file found')
"

echo ""
echo "=== Optimized Tests Complete ==="
echo "Results saved to:"
echo "  - results/results_post.json"
echo "  - results/optimized_metrics.json"
echo "  - logs/log_post.txt"
