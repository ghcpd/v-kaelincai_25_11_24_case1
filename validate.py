#!/usr/bin/env python3
"""
Quick validation script to verify both implementations.
Tests import, basic functionality, and results generation.
"""

import sys
import os
import json
import tempfile
from pathlib import Path

# Add shared utilities to path
shared_path = Path(__file__).parent / 'shared'
sys.path.insert(0, str(shared_path))

print("=" * 80)
print("VALIDATION TEST: Checking implementation integrity")
print("=" * 80)
print()

# Test 1: Import shared utilities
print("Test 1: Importing shared utilities...")
try:
    from utils import (
        MetricsCollector,
        CSVDataGenerator,
        DatabaseHelper,
        PerformanceProfiler,
        load_scenarios
    )
    print("✓ Shared utilities imported successfully")
except Exception as e:
    print(f"✗ Failed to import shared utilities: {e}")
    sys.exit(1)

# Test 2: Import baseline pipeline
print("\nTest 2: Importing baseline pipeline...")
try:
    baseline_src_path = Path(__file__).parent / 'Project_A_BaselinePipeline' / 'src'
    if str(baseline_src_path) not in sys.path:
        sys.path.insert(0, str(baseline_src_path))
    from baseline_pipeline import BaselineReportingPipeline
    print("✓ Baseline pipeline imported successfully")
except Exception as e:
    print(f"✗ Failed to import baseline pipeline: {e}")
    sys.exit(1)

# Test 3: Import optimized pipeline
print("\nTest 3: Importing optimized pipeline...")
try:
    optimized_src_path = Path(__file__).parent / 'Project_B_OptimizedPipeline' / 'src'
    if str(optimized_src_path) not in sys.path:
        sys.path.insert(0, str(optimized_src_path))
    from optimized_pipeline import OptimizedReportingPipeline
    print("✓ Optimized pipeline imported successfully")
except Exception as e:
    print(f"✗ Failed to import optimized pipeline: {e}")
    sys.exit(1)

# Test 4: Load test scenarios
print("\nTest 4: Loading test scenarios...")
try:
    scenarios_path = Path(__file__).parent / 'shared' / 'test_scenarios.json'
    scenarios = load_scenarios(str(scenarios_path))
    num_scenarios = len(scenarios.get('scenarios', []))
    print(f"✓ Loaded {num_scenarios} test scenarios")
    for scenario in scenarios['scenarios'][:3]:
        print(f"  - {scenario['id']}: {scenario['name']}")
except Exception as e:
    print(f"✗ Failed to load scenarios: {e}")
    sys.exit(1)

# Test 5: Test CSV generation
print("\nTest 5: Testing CSV data generation...")
try:
    csv_clean = CSVDataGenerator.generate_csv(100, quality="clean")
    csv_lines = csv_clean.strip().split('\n')
    print(f"✓ Generated clean CSV with {len(csv_lines) - 1} data rows")
    
    csv_malformed = CSVDataGenerator.generate_csv(100, quality="malformed")
    print(f"✓ Generated malformed CSV with {len(csv_malformed.strip().split(chr(10))) - 1} data rows")
except Exception as e:
    print(f"✗ Failed to generate CSV: {e}")
    sys.exit(1)

# Test 6: Test database operations
print("\nTest 6: Testing database operations...")
try:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, 'test.db')
        DatabaseHelper.init_db(db_path)
        count = DatabaseHelper.get_record_count(db_path)
        print(f"✓ Database initialized, initial record count: {count}")
except Exception as e:
    print(f"✗ Failed database operations: {e}")
    sys.exit(1)

# Test 7: Test baseline pipeline instantiation
print("\nTest 7: Testing baseline pipeline...")
try:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, 'baseline.db')
        DatabaseHelper.init_db(db_path)
        pipeline = BaselineReportingPipeline(db_path)
        print(f"✓ Baseline pipeline instantiated successfully")
        print(f"  - Processor type: {type(pipeline.processor).__name__}")
except Exception as e:
    print(f"✗ Failed baseline pipeline: {e}")
    sys.exit(1)

# Test 8: Test optimized pipeline instantiation
print("\nTest 8: Testing optimized pipeline...")
try:
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, 'optimized.db')
        DatabaseHelper.init_db(db_path)
        pipeline = OptimizedReportingPipeline(db_path, num_workers=2)
        print(f"✓ Optimized pipeline instantiated successfully")
        print(f"  - Processor type: {type(pipeline.processor).__name__}")
        print(f"  - Queue workers: {pipeline.queue.num_workers}")
except Exception as e:
    print(f"✗ Failed optimized pipeline: {e}")
    sys.exit(1)

# Test 9: Test metrics collection
print("\nTest 9: Testing metrics collection...")
try:
    metrics = MetricsCollector()
    metrics.start()
    metrics.record_latency(150.5)
    metrics.record_latency(250.3)
    metrics.record_latency(200.1)
    metrics.record_cpu(45.2)
    metrics.record_memory(128.5)
    metrics.end()
    summary = metrics.get_summary()
    print(f"✓ Metrics collected successfully")
    print(f"  - Latency P95: {summary['latency_ms']['p95']:.1f}ms")
    print(f"  - Request count: {summary['request_count']}")
except Exception as e:
    print(f"✗ Failed metrics collection: {e}")
    sys.exit(1)

# Test 10: Test comparison reporter
print("\nTest 10: Testing comparison reporter...")
try:
    from compare_reporter import calculate_improvements
    
    # Create minimal test data
    baseline_data = {
        'scenarios': [{
            'scenario_id': 'test',
            'metrics': {
                'latency_ms': {'p95': 2500},
                'throughput_rps': 8.0,
                'cpu_util_percent': {'mean': 45.0},
                'sqlite_lock_ms': {'mean': 4.5}
            }
        }]
    }
    
    optimized_data = {
        'scenarios': [{
            'scenario_id': 'test',
            'metrics': {
                'latency_ms': {'p95': 650},
                'throughput_rps': 50.0,
                'cpu_util_percent': {'mean': 42.0},
                'sqlite_lock_ms': {'mean': 0.25}
            }
        }]
    }
    
    improvements = calculate_improvements(baseline_data, optimized_data)
    if 'test' in improvements:
        latency_reduction = improvements['test']['latency_p95_improvement']['reduction_percent']
        throughput_improvement = improvements['test']['throughput_improvement']['speedup_factor']
        print(f"✓ Comparison reporter working")
        print(f"  - Latency improvement: {latency_reduction:.1f}%")
        print(f"  - Throughput improvement: {throughput_improvement:.1f}x")
    else:
        raise Exception("No improvements calculated")
except Exception as e:
    print(f"✗ Failed comparison reporter: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 80)
print("✓ ALL VALIDATION TESTS PASSED")
print("=" * 80)
print()
print("Next steps:")
print("1. Run baseline tests: cd Project_A_BaselinePipeline && bash run_tests.sh")
print("2. Run optimized tests: cd Project_B_OptimizedPipeline && bash run_tests.sh")
print("3. Generate comparison: bash run_all.sh")
print()
