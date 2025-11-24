#!/usr/bin/env python3
"""
Quick test runner - runs a single scenario from each project for validation
"""

import sys
import os
import json
import time
import tempfile
from pathlib import Path

# Setup paths
root_path = Path(__file__).parent
sys.path.insert(0, str(root_path / 'shared'))
sys.path.insert(0, str(root_path / 'Project_A_BaselinePipeline' / 'src'))
sys.path.insert(0, str(root_path / 'Project_B_OptimizedPipeline' / 'src'))

from utils import (
    setup_logging,
    MetricsCollector,
    CSVDataGenerator,
    DatabaseHelper,
    save_results,
    load_scenarios,
    PerformanceProfiler
)

from baseline_pipeline import BaselineReportingPipeline
from optimized_pipeline import OptimizedReportingPipeline

print("=" * 80)
print("QUICK TEST: Single scenario from each project")
print("=" * 80)
print()

# Setup
results_dir = root_path / 'results'
results_dir.mkdir(exist_ok=True)

# Load scenarios
scenarios_config = load_scenarios(str(root_path / 'shared' / 'test_scenarios.json'))
test_scenario = scenarios_config['scenarios'][0]  # Use first scenario (normal_load)

print(f"Running scenario: {test_scenario['id']}")
print(f"  - Name: {test_scenario['name']}")
print(f"  - Requests: {test_scenario['num_requests']}")
print()

# Test Baseline
print("Testing Baseline Pipeline...")
print("-" * 40)

with tempfile.TemporaryDirectory() as tmpdir:
    db_path = os.path.join(tmpdir, 'test.db')
    DatabaseHelper.init_db(db_path)
    
    pipeline = BaselineReportingPipeline(db_path)
    profiler = PerformanceProfiler()
    
    csv_path = os.path.join(tmpdir, 'test.csv')
    CSVDataGenerator.save_csv_file(csv_path, 1000, 'clean')
    
    start = time.time()
    result = pipeline.ingest_csv(csv_path)
    elapsed = time.time() - start
    
    print(f"✓ Baseline completed in {elapsed:.2f}s")
    print(f"  - Status: {result['status']}")
    print(f"  - Records: {result.get('successful_records', 0)} successful")
    print(f"  - Latency: {result.get('total_time_ms', 0):.1f}ms")
    if 'aggregation' in result:
        agg = result['aggregation']
        print(f"  - Unique users: {agg.get('unique_users', 0)}")

print()

# Test Optimized
print("Testing Optimized Pipeline...")
print("-" * 40)

with tempfile.TemporaryDirectory() as tmpdir:
    db_path = os.path.join(tmpdir, 'test.db')
    DatabaseHelper.init_db(db_path)
    
    pipeline = OptimizedReportingPipeline(db_path, num_workers=2)
    pipeline.start()
    profiler = PerformanceProfiler()
    
    csv_path = os.path.join(tmpdir, 'test.csv')
    CSVDataGenerator.save_csv_file(csv_path, 1000, 'clean')
    
    start = time.time()
    result = pipeline.ingest_csv_sync(csv_path)
    elapsed = time.time() - start
    
    pipeline.stop()
    
    print(f"✓ Optimized completed in {elapsed:.2f}s")
    print(f"  - Status: {result['status']}")
    print(f"  - Records: {result.get('successful_records', 0)} successful")
    print(f"  - Latency: {result.get('total_time_ms', 0):.1f}ms")
    if 'aggregation' in result:
        agg = result['aggregation']
        print(f"  - Unique users: {agg.get('unique_users', 0)}")

print()
print("=" * 80)
print("✓ QUICK TEST COMPLETED SUCCESSFULLY")
print("=" * 80)
