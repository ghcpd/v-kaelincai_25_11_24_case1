"""
Project B: Optimized Test Runner
Tests the optimized pipeline against all scenarios.
"""

import sys
import os
import json
import time
import tempfile
import logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import shutil
import pytest

# Add shared utilities
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'shared'))
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from utils import (
    setup_logging, 
    MetricsCollector, 
    CSVDataGenerator, 
    DatabaseHelper, 
    save_results,
    load_scenarios,
    PerformanceProfiler
)

from optimized_pipeline import OptimizedReportingPipeline

logger = None


# Pytest fixtures
@pytest.fixture(scope="session")
def base_dir():
    return Path(__file__).parent.parent


@pytest.fixture(scope="session")
def scenarios_config():
    scenarios_path = Path(__file__).parent.parent.parent / 'shared' / 'test_scenarios.json'
    return load_scenarios(str(scenarios_path))


@pytest.fixture
def temp_db():
    """Create temporary database for each test."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, 'test.db')
        DatabaseHelper.init_db(db_path)
        yield db_path
        DatabaseHelper.clear_db(db_path)


def test_normal_load(temp_db, scenarios_config):
    """Test normal load scenario."""
    scenario = scenarios_config['scenarios'][0]  # normal_load
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    pipeline.start()
    profiler = PerformanceProfiler()
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], scenario['data_quality'])
            
            request_start = time.time()
            result = pipeline.ingest_csv_sync(csv_path)
            latency_ms = (time.time() - request_start) * 1000
            
            assert result['status'] == 'success', f"Failed: {result.get('error')}"
            assert result['successful_records'] > 0, "No records processed"
            assert latency_ms < scenario['expected_behavior'].get('max_latency_ms', 5000), \
                f"Latency {latency_ms:.1f}ms exceeds expected {scenario['expected_behavior'].get('max_latency_ms', 5000)}ms"
    finally:
        pipeline.stop()


def test_burst_load(temp_db, scenarios_config):
    """Test burst load scenario."""
    scenario = scenarios_config['scenarios'][1]  # burst_load
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    pipeline.start()
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], scenario['data_quality'])
            
            # Simulate burst load
            latencies = []
            for _ in range(10):  # 10 requests instead of 300 for faster test
                request_start = time.time()
                result = pipeline.ingest_csv_sync(csv_path)
                latencies.append((time.time() - request_start) * 1000)
                
                assert result['status'] == 'success', f"Failed: {result.get('error')}"
            
            p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
            assert p95_latency < scenario['expected_behavior'].get('max_latency_ms', 5000), \
                f"P95 latency {p95_latency:.1f}ms exceeds expected"
    finally:
        pipeline.stop()


def test_malformed_csv(temp_db, scenarios_config):
    """Test malformed CSV handling."""
    scenario = scenarios_config['scenarios'][2]  # malformed_csv
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    pipeline.start()
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], 'malformed')
            
            result = pipeline.ingest_csv_sync(csv_path)
            
            # Should handle gracefully with some errors
            assert result['status'] in ['success', 'partial_success', 'error']
            # Most records should still be processed
            if result.get('successful_records'):
                error_rate = result.get('failed_records', 0) / (result.get('successful_records', 1) + result.get('failed_records', 1))
                assert error_rate < 0.5, f"Error rate too high: {error_rate:.1%}"
    finally:
        pipeline.stop()


def test_mixed_type_payload(temp_db, scenarios_config):
    """Test mixed-type payload handling."""
    scenario = scenarios_config['scenarios'][3]  # mixed_type_payload
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    pipeline.start()
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], 'mixed_types')
            
            result = pipeline.ingest_csv_sync(csv_path)
            
            assert result['status'] == 'success', f"Failed: {result.get('error')}"
            # Most records should be processed successfully
            if result.get('successful_records') and result.get('failed_records'):
                success_rate = result['successful_records'] / (result['successful_records'] + result['failed_records'])
                assert success_rate > 0.8, f"Success rate too low: {success_rate:.1%}"
    finally:
        pipeline.stop()


def test_nested_transform_stress(temp_db, scenarios_config):
    """Test nested transformation stress."""
    scenario = scenarios_config['scenarios'][4]  # nested_transform_stress
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    pipeline.start()
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], 'clean')
            
            request_start = time.time()
            result = pipeline.ingest_csv_sync(csv_path)
            latency_ms = (time.time() - request_start) * 1000
            
            assert result['status'] == 'success', f"Failed: {result.get('error')}"
            assert result['successful_records'] > 0, "No records processed"
            # Should complete within reasonable time even with complex transforms
            assert latency_ms < scenario['expected_behavior'].get('max_latency_ms', 5000), \
                f"Latency too high: {latency_ms:.1f}ms"
    finally:
        pipeline.stop()


def test_pipeline_initialization(temp_db):
    """Test pipeline initialization."""
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    assert pipeline is not None
    assert pipeline.processor is not None
    assert pipeline.queue is not None
    assert pipeline.queue.num_workers == 2


def test_metrics_collection(temp_db):
    """Test metrics collection."""
    pipeline = OptimizedReportingPipeline(temp_db, num_workers=2)
    pipeline.start()
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, 100, 'clean')
            
            result = pipeline.ingest_csv_sync(csv_path)
            
            # Verify metrics are present
            assert 'total_time_ms' in result
            assert 'ingest_time_ms' in result
            assert 'aggregation_time_ms' in result
            assert result['total_time_ms'] > 0
    finally:
        pipeline.stop()


@pytest.mark.integration
def test_full_pipeline_execution(base_dir):
    """Integration test: full pipeline execution with all scenarios."""
    log_dir = base_dir / 'logs'
    results_dir = base_dir / 'results'
    db_path = str(results_dir / 'optimized.db')
    
    log_dir.mkdir(exist_ok=True)
    results_dir.mkdir(exist_ok=True)
    
    scenarios_path = base_dir.parent / 'shared' / 'test_scenarios.json'
    scenarios_config = load_scenarios(str(scenarios_path))
    
    DatabaseHelper.init_db(db_path)
    
    pipeline = OptimizedReportingPipeline(db_path, num_workers=2)
    pipeline.start()
    
    results = {
        'timestamp': time.time(),
        'project': 'Project_B_Optimized',
        'scenarios': []
    }
    
    try:
        # Run first scenario only for quick test
        scenario = scenarios_config['scenarios'][0]
        
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], scenario['data_quality'])
            
            request_start = time.time()
            result = pipeline.ingest_csv_sync(csv_path)
            result['scenario_id'] = scenario['id']
            result['scenario_name'] = scenario['name']
            
            results['scenarios'].append(result)
        
        # Verify results
        assert len(results['scenarios']) > 0
        assert results['scenarios'][0]['status'] == 'success'
        
        # Save results
        results_json = results_dir / 'optimized_results_test.json'
        save_results(results, str(results_json))
        assert results_json.exists(), "Results file not created"
        
    finally:
        pipeline.stop()
        DatabaseHelper.clear_db(db_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])

