"""
Project A: Baseline Test Runner
Tests the unoptimized pipeline against all scenarios.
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

from baseline_pipeline import BaselineReportingPipeline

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
    pipeline = BaselineReportingPipeline(temp_db)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test.csv')
        CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], scenario['data_quality'])
        
        request_start = time.time()
        result = pipeline.ingest_csv(csv_path)
        latency_ms = (time.time() - request_start) * 1000
        
        assert result['status'] == 'success', f"Failed: {result.get('error')}"
        assert result['successful_records'] > 0, "No records processed"


def test_burst_load(temp_db, scenarios_config):
    """Test burst load scenario."""
    scenario = scenarios_config['scenarios'][1]  # burst_load
    pipeline = BaselineReportingPipeline(temp_db)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test.csv')
        CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], scenario['data_quality'])
        
        # Simulate some load
        latencies = []
        for _ in range(3):  # Just 3 requests for quick test
            request_start = time.time()
            result = pipeline.ingest_csv(csv_path)
            latencies.append((time.time() - request_start) * 1000)
            
            assert result['status'] == 'success', f"Failed: {result.get('error')}"
        
        assert len(latencies) > 0, "No latencies recorded"


def test_malformed_csv(temp_db, scenarios_config):
    """Test malformed CSV handling."""
    scenario = scenarios_config['scenarios'][2]  # malformed_csv
    pipeline = BaselineReportingPipeline(temp_db)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test.csv')
        CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], 'malformed')
        
        result = pipeline.ingest_csv(csv_path)
        
        # Should handle gracefully
        assert result['status'] in ['success', 'error']


def test_mixed_type_payload(temp_db, scenarios_config):
    """Test mixed-type payload handling."""
    scenario = scenarios_config['scenarios'][3]  # mixed_type_payload
    pipeline = BaselineReportingPipeline(temp_db)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test.csv')
        CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], 'mixed_types')
        
        result = pipeline.ingest_csv(csv_path)
        
        assert result['status'] in ['success', 'error']


def test_nested_transform_stress(temp_db, scenarios_config):
    """Test nested transformation stress."""
    scenario = scenarios_config['scenarios'][4]  # nested_transform_stress
    pipeline = BaselineReportingPipeline(temp_db)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test.csv')
        CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], 'clean')
        
        result = pipeline.ingest_csv(csv_path)
        
        assert result['status'] == 'success', f"Failed: {result.get('error')}"
        assert result['successful_records'] > 0, "No records processed"


def test_pipeline_initialization(temp_db):
    """Test pipeline initialization."""
    pipeline = BaselineReportingPipeline(temp_db)
    assert pipeline is not None
    assert pipeline.processor is not None


def test_csv_processing(temp_db):
    """Test CSV processing."""
    pipeline = BaselineReportingPipeline(temp_db)
    
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, 'test.csv')
        CSVDataGenerator.save_csv_file(csv_path, 100, 'clean')
        
        result = pipeline.ingest_csv(csv_path)
        
        assert result['status'] == 'success'
        assert result['successful_records'] > 0


@pytest.mark.integration
def test_full_pipeline_execution(base_dir):
    """Integration test: full pipeline execution."""
    log_dir = base_dir / 'logs'
    results_dir = base_dir / 'results'
    db_path = str(results_dir / 'baseline.db')
    
    log_dir.mkdir(exist_ok=True)
    results_dir.mkdir(exist_ok=True)
    
    scenarios_path = base_dir.parent / 'shared' / 'test_scenarios.json'
    scenarios_config = load_scenarios(str(scenarios_path))
    
    DatabaseHelper.init_db(db_path)
    
    pipeline = BaselineReportingPipeline(db_path)
    
    results = {
        'timestamp': time.time(),
        'project': 'Project_A_Baseline',
        'scenarios': []
    }
    
    try:
        # Run first scenario only for quick test
        scenario = scenarios_config['scenarios'][0]
        
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, 'test.csv')
            CSVDataGenerator.save_csv_file(csv_path, scenario['rows_per_csv'], scenario['data_quality'])
            
            result = pipeline.ingest_csv(csv_path)
            result['scenario_id'] = scenario['id']
            result['scenario_name'] = scenario['name']
            
            results['scenarios'].append(result)
        
        # Verify results
        assert len(results['scenarios']) > 0
        assert results['scenarios'][0]['status'] == 'success'
        
        # Save results
        results_json = results_dir / 'baseline_results_test.json'
        save_results(results, str(results_json))
        assert results_json.exists(), "Results file not created"
        
    finally:
        DatabaseHelper.clear_db(db_path)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
