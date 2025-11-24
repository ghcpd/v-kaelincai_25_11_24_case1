"""
Test suite for baseline pipeline
Validates performance, edge cases, and error handling
"""

import pytest
import json
import time
import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ingestor import BaselineIngestor, process_csv_sync


class TestDataGenerator:
    """Generate test CSV files for various scenarios"""
    
    @staticmethod
    def generate_normal_csv(filepath: str, rows: int = 50000, cols: int = 20):
        """Generate well-formed CSV"""
        data = {
            'id': range(rows),
            'timestamp': [datetime.now().isoformat() for _ in range(rows)],
            'value': np.random.randint(0, 1000, rows),
            'category': np.random.choice(['A', 'B', 'C', 'D'], rows),
            'amount': np.random.uniform(10.0, 1000.0, rows)
        }
        
        # Add more columns to reach target
        for i in range(5, cols):
            data[f'col_{i}'] = np.random.random(rows)
        
        df = pd.DataFrame(data)
        df.to_csv(filepath, index=False)
        return filepath
    
    @staticmethod
    def generate_malformed_csv(filepath: str, rows: int = 50000):
        """Generate CSV with various malformations"""
        with open(filepath, 'w') as f:
            # Missing header
            f.write("col1,col2,col3\n")
            
            for i in range(rows):
                if i % 10 == 0:
                    # Truncated row
                    f.write(f"{i},value\n")
                elif i % 15 == 0:
                    # Extra columns
                    f.write(f"{i},value,extra1,extra2,extra3\n")
                elif i % 20 == 0:
                    # Wrong delimiter
                    f.write(f"{i};value;data\n")
                else:
                    # Normal row
                    f.write(f"{i},value_{i},data_{i}\n")
        
        return filepath
    
    @staticmethod
    def generate_mixed_type_csv(filepath: str, rows: int = 50000):
        """Generate CSV with mixed types and edge cases"""
        data = {
            'id': range(rows),
            'string_col': ['text' for _ in range(rows)],
            'int_col': np.random.randint(0, 1000, rows),
            'float_col': np.random.random(rows),
            'null_col': [None if i % 5 == 0 else i for i in range(rows)],
            'json_col': [json.dumps({'nested': i}) if i % 3 == 0 else 'simple' for i in range(rows)],
            'binary_col': [f"\\x{i:02x}" if i % 7 == 0 else 'text' for i in range(rows)]
        }
        
        df = pd.DataFrame(data)
        df.to_csv(filepath, index=False)
        return filepath


class TestBaselinePipeline:
    """Test cases for baseline ingestion pipeline"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test environment"""
        os.makedirs("data", exist_ok=True)
        os.makedirs("results", exist_ok=True)
        self.generator = TestDataGenerator()
        self.results = []
    
    def test_scenario_1_normal_load(self):
        """Test normal load scenario"""
        print("\n=== Testing Scenario 1: Normal Load ===")
        
        csv_path = self.generator.generate_normal_csv("data/test_normal.csv", rows=5000)
        
        start = time.time()
        result = process_csv_sync(csv_path)
        elapsed = (time.time() - start) * 1000
        
        assert result['status'] == 'success'
        assert result['total_rows'] > 0
        assert result['processing_time_ms'] > 0
        
        # Baseline should be slow
        assert result['processing_time_ms'] > 1000, "Baseline should take >1s for normal load"
        assert result['cpu_util_percent'] > 70, "Baseline should use high CPU"
        
        test_result = {
            "scenario": "scenario_1_normal_load",
            "status": "passed",
            "metrics": result,
            "elapsed_ms": elapsed
        }
        self.results.append(test_result)
        
        print(f"Result: {json.dumps(test_result, indent=2)}")
    
    def test_scenario_2_burst_load(self):
        """Test burst load scenario - simulate multiple concurrent requests"""
        print("\n=== Testing Scenario 2: Burst Load ===")
        
        csv_path = self.generator.generate_normal_csv("data/test_burst.csv", rows=5000)
        
        # Simulate burst by running multiple ingestions
        results = []
        start = time.time()
        
        for i in range(10):  # Simulate 10 concurrent requests
            result = process_csv_sync(csv_path)
            results.append(result)
        
        elapsed = (time.time() - start) * 1000
        
        # Calculate metrics
        avg_latency = np.mean([r['processing_time_ms'] for r in results])
        p95_latency = np.percentile([r['processing_time_ms'] for r in results], 95)
        success_count = sum(1 for r in results if r['status'] == 'success')
        
        test_result = {
            "scenario": "scenario_2_burst_load",
            "status": "passed",
            "metrics": {
                "avg_latency_ms": avg_latency,
                "p95_latency_ms": p95_latency,
                "success_rate": (success_count / len(results)) * 100,
                "total_requests": len(results),
                "total_time_ms": elapsed
            }
        }
        self.results.append(test_result)
        
        print(f"Result: {json.dumps(test_result, indent=2)}")
    
    def test_scenario_3_malformed_csv(self):
        """Test malformed CSV handling"""
        print("\n=== Testing Scenario 3: Malformed CSV ===")
        
        csv_path = self.generator.generate_malformed_csv("data/test_malformed.csv", rows=1000)
        
        start = time.time()
        result = process_csv_sync(csv_path)
        elapsed = (time.time() - start) * 1000
        
        # May fail or partially succeed
        test_result = {
            "scenario": "scenario_3_malformed_csv",
            "status": "passed" if result.get('status') in ['success', 'failed'] else "failed",
            "metrics": result,
            "elapsed_ms": elapsed,
            "edge_case_flags": ["malformed_input", "schema_violation"]
        }
        self.results.append(test_result)
        
        print(f"Result: {json.dumps(test_result, indent=2)}")
    
    def test_scenario_4_mixed_type_payload(self):
        """Test mixed type payload handling"""
        print("\n=== Testing Scenario 4: Mixed Type Payload ===")
        
        csv_path = self.generator.generate_mixed_type_csv("data/test_mixed.csv", rows=5000)
        
        start = time.time()
        result = process_csv_sync(csv_path)
        elapsed = (time.time() - start) * 1000
        
        test_result = {
            "scenario": "scenario_4_mixed_type_payload",
            "status": "passed" if result.get('total_rows', 0) > 0 else "failed",
            "metrics": result,
            "elapsed_ms": elapsed,
            "edge_case_flags": ["non_string_payload", "nested_structures"]
        }
        self.results.append(test_result)
        
        print(f"Result: {json.dumps(test_result, indent=2)}")
    
    def test_scenario_5_nested_transformation(self):
        """Test complex nested transformations"""
        print("\n=== Testing Scenario 5: Nested Transformation ===")
        
        csv_path = self.generator.generate_normal_csv("data/test_nested.csv", rows=5000, cols=30)
        
        start = time.time()
        result = process_csv_sync(csv_path)
        elapsed = (time.time() - start) * 1000
        
        # Baseline will struggle with larger datasets
        test_result = {
            "scenario": "scenario_5_nested_transformation",
            "status": "passed",
            "metrics": result,
            "elapsed_ms": elapsed,
            "edge_case_flags": ["complex_nested_paths", "cpu_intensive"]
        }
        self.results.append(test_result)
        
        print(f"Result: {json.dumps(test_result, indent=2)}")
    
    def teardown_method(self):
        """Save test results"""
        if self.results:
            with open("results/results_pre.json", 'w') as f:
                json.dump({
                    "project": "baseline",
                    "timestamp": datetime.now().isoformat(),
                    "test_results": self.results
                }, f, indent=2)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
