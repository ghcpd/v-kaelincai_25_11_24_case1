"""
Shared utilities for baseline and optimized pipelines.
Includes metrics collection, logging, CSV generation, and validation.
"""

import time
import psutil
import json
import csv
import random
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Tuple
import sqlite3
from io import StringIO

# Configure logging
def setup_logging(name: str, log_path: str) -> logging.Logger:
    """Set up a logger with file and console handlers."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    
    # File handler
    fh = logging.FileHandler(log_path, encoding='utf-8')
    fh.setLevel(logging.DEBUG)
    
    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    fh.setFormatter(formatter)
    ch.setFormatter(formatter)
    
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    return logger


class MetricsCollector:
    """Collects performance metrics during pipeline execution."""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.latencies = []
        self.throughput_measurements = []
        self.cpu_samples = []
        self.memory_samples = []
        self.sqlite_lock_waits = []
        self.errors = []
        self.request_count = 0
        self.process = psutil.Process()
        
    def start(self):
        """Start metrics collection."""
        self.start_time = time.time()
        self.process = psutil.Process()
        
    def end(self):
        """End metrics collection."""
        self.end_time = time.time()
        
    def record_latency(self, latency_ms: float):
        """Record request latency."""
        self.latencies.append(latency_ms)
        self.request_count += 1
        
    def record_cpu(self, cpu_percent: float):
        """Record CPU utilization."""
        self.cpu_samples.append(cpu_percent)
        
    def record_memory(self, memory_mb: float):
        """Record memory usage."""
        self.memory_samples.append(memory_mb)
        
    def record_sqlite_lock_wait(self, wait_ms: float):
        """Record SQLite lock wait time."""
        self.sqlite_lock_waits.append(wait_ms)
        
    def record_error(self, error: str):
        """Record an error."""
        self.errors.append({
            'timestamp': datetime.now().isoformat(),
            'error': error
        })
        
    def get_summary(self) -> Dict[str, Any]:
        """Get aggregated metrics summary."""
        duration_s = self.end_time - self.start_time if self.end_time and self.start_time else 0
        
        latencies_sorted = sorted(self.latencies)
        
        return {
            'duration_seconds': duration_s,
            'request_count': self.request_count,
            'error_count': len(self.errors),
            'error_rate': len(self.errors) / self.request_count if self.request_count > 0 else 0,
            'latency_ms': {
                'min': min(self.latencies) if self.latencies else 0,
                'max': max(self.latencies) if self.latencies else 0,
                'mean': sum(self.latencies) / len(self.latencies) if self.latencies else 0,
                'p50': latencies_sorted[len(latencies_sorted) // 2] if latencies_sorted else 0,
                'p95': latencies_sorted[int(len(latencies_sorted) * 0.95)] if latencies_sorted else 0,
                'p99': latencies_sorted[int(len(latencies_sorted) * 0.99)] if latencies_sorted else 0,
            },
            'throughput_rps': self.request_count / duration_s if duration_s > 0 else 0,
            'cpu_util_percent': {
                'mean': sum(self.cpu_samples) / len(self.cpu_samples) if self.cpu_samples else 0,
                'max': max(self.cpu_samples) if self.cpu_samples else 0,
            },
            'memory_mb': {
                'mean': sum(self.memory_samples) / len(self.memory_samples) if self.memory_samples else 0,
                'max': max(self.memory_samples) if self.memory_samples else 0,
            },
            'sqlite_lock_ms': {
                'total': sum(self.sqlite_lock_waits),
                'mean': sum(self.sqlite_lock_waits) / len(self.sqlite_lock_waits) if self.sqlite_lock_waits else 0,
                'max': max(self.sqlite_lock_waits) if self.sqlite_lock_waits else 0,
            },
            'errors': self.errors[:10]  # Include first 10 errors
        }


class CSVDataGenerator:
    """Generates synthetic CSV data for testing."""
    
    @staticmethod
    def generate_csv(rows: int, quality: str = "clean", seed: int = 42) -> str:
        """Generate CSV data as string."""
        random.seed(seed)
        
        headers = ["id", "timestamp", "user_id", "event_type", "value", "metadata"]
        event_types = ["login", "logout", "purchase", "view", "click", "submit"]
        
        csv_buffer = StringIO()
        writer = csv.DictWriter(csv_buffer, fieldnames=headers)
        writer.writeheader()
        
        base_time = datetime.now() - timedelta(hours=1)
        
        for i in range(rows):
            if quality == "malformed":
                # Add various malformations
                malform_type = random.choice(["missing_col", "invalid_type", "corrupted"])
                
                if malform_type == "missing_col":
                    row = {
                        "id": f"rec_{i:06d}",
                        "timestamp": (base_time + timedelta(seconds=i)).isoformat(),
                        "user_id": random.randint(1, 10000),
                        "event_type": random.choice(event_types),
                        # Missing 'value' and 'metadata'
                    }
                elif malform_type == "invalid_type":
                    row = {
                        "id": f"rec_{i:06d}",
                        "timestamp": "INVALID_DATE",
                        "user_id": "not_an_int",
                        "event_type": random.choice(event_types),
                        "value": "invalid_number",
                        "metadata": json.dumps({"nested": "data"})
                    }
                else:  # corrupted
                    row = {
                        "id": f"rec_{i:06d}" if i % 3 != 0 else "",
                        "timestamp": (base_time + timedelta(seconds=i)).isoformat(),
                        "user_id": random.randint(1, 10000) if i % 5 != 0 else "",
                        "event_type": random.choice(event_types),
                        "value": random.uniform(1, 1000) if i % 4 != 0 else "corrupted",
                        "metadata": json.dumps({"id": i})
                    }
            elif quality == "mixed_types":
                row = {
                    "id": f"rec_{i:06d}",
                    "timestamp": (base_time + timedelta(seconds=i)).isoformat(),
                    "user_id": random.randint(1, 10000),
                    "event_type": random.choice(event_types),
                    "value": random.choice([
                        random.uniform(1, 1000),
                        random.randint(1, 100),
                        "0" if i % 3 == 0 else "",
                    ]),
                    "metadata": json.dumps({
                        "nested": {"level1": {"level2": f"value_{i}"}},
                        "timestamp": datetime.now().isoformat()
                    })
                }
            else:  # clean
                row = {
                    "id": f"rec_{i:06d}",
                    "timestamp": (base_time + timedelta(seconds=i)).isoformat(),
                    "user_id": random.randint(1, 10000),
                    "event_type": random.choice(event_types),
                    "value": round(random.uniform(1, 1000), 2),
                    "metadata": json.dumps({
                        "session": f"sess_{random.randint(1, 1000):04d}",
                        "source": random.choice(["web", "mobile", "api"])
                    })
                }
            
            writer.writerow(row)
        
        return csv_buffer.getvalue()
    
    @staticmethod
    def save_csv_file(filepath: str, rows: int, quality: str = "clean", seed: int = 42):
        """Generate and save CSV file."""
        csv_content = CSVDataGenerator.generate_csv(rows, quality, seed)
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            f.write(csv_content)


class DatabaseHelper:
    """Helpers for SQLite database operations."""
    
    @staticmethod
    def init_db(db_path: str):
        """Initialize SQLite database schema."""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ingestion_records (
                id TEXT PRIMARY KEY,
                timestamp TEXT,
                user_id INTEGER,
                event_type TEXT,
                value REAL,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ingestion_summary (
                batch_id TEXT PRIMARY KEY,
                total_records INTEGER,
                successful_records INTEGER,
                failed_records INTEGER,
                ingest_time_ms REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def clear_db(db_path: str):
        """Clear all data from database."""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM ingestion_records')
        cursor.execute('DELETE FROM ingestion_summary')
        conn.commit()
        conn.close()
    
    @staticmethod
    def get_record_count(db_path: str) -> int:
        """Get total records in database."""
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM ingestion_records')
        count = cursor.fetchone()[0]
        conn.close()
        return count


class PerformanceProfiler:
    """Profile CPU and memory usage during operations."""
    
    def __init__(self):
        self.process = psutil.Process()
        self.cpu_times_start = None
        self.memory_start = None
        
    def start(self):
        """Start profiling."""
        self.cpu_times_start = self.process.cpu_times()
        self.memory_start = self.process.memory_info().rss / (1024 * 1024)  # MB
        
    def get_cpu_percent(self) -> float:
        """Get CPU usage percentage."""
        try:
            return self.process.cpu_percent(interval=0.1)
        except:
            return 0.0
    
    def get_memory_mb(self) -> float:
        """Get memory usage in MB."""
        try:
            return self.process.memory_info().rss / (1024 * 1024)
        except:
            return 0.0


def save_results(results: Dict[str, Any], output_path: str):
    """Save results to JSON file."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2, default=str)


def load_scenarios(scenarios_path: str) -> Dict[str, Any]:
    """Load test scenarios from JSON."""
    with open(scenarios_path, 'r') as f:
        return json.load(f)
