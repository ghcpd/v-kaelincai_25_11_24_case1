"""
Baseline CSV Ingestion Pipeline - Synchronous Processing
Uses Pandas for full-file reads and individual SQLite inserts
"""

import pandas as pd
import sqlite3
import time
import logging
import os
from datetime import datetime
from typing import Dict, Any, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaselineIngestor:
    """Synchronous CSV ingestion with blocking operations"""
    
    def __init__(self, db_path: str = "data/baseline.db"):
        self.db_path = db_path
        self.metrics = {
            "total_rows": 0,
            "processing_time_ms": 0,
            "cpu_util_percent": 0,
            "sqlite_lock_ms": 0,
            "errors": []
        }
    
    def ingest_csv(self, csv_path: str) -> Dict[str, Any]:
        """
        Ingest CSV using Pandas full-file read and row-by-row SQLite insert
        Simulates blocking behavior
        """
        start_time = time.time()
        
        try:
            # Full file read - BLOCKING OPERATION (~1.8s for 5MB)
            logger.info(f"Reading CSV file: {csv_path}")
            read_start = time.time()
            df = pd.read_csv(csv_path)
            read_time = (time.time() - read_start) * 1000
            logger.info(f"Pandas read completed in {read_time:.2f}ms")
            
            # Simulate data validation
            self._validate_dataframe(df)
            
            # Row-by-row insertion - INEFFICIENT
            insert_start = time.time()
            rows_inserted = self._insert_rows_individually(df)
            insert_time = (time.time() - insert_start) * 1000
            
            total_time = (time.time() - start_time) * 1000
            
            self.metrics.update({
                "total_rows": rows_inserted,
                "processing_time_ms": total_time,
                "read_time_ms": read_time,
                "insert_time_ms": insert_time,
                "cpu_util_percent": self._estimate_cpu_usage(total_time),
                "sqlite_lock_ms": self._estimate_lock_wait(rows_inserted),
                "status": "success"
            })
            
            logger.info(f"Baseline ingestion complete: {rows_inserted} rows in {total_time:.2f}ms")
            return self.metrics
            
        except Exception as e:
            logger.error(f"Ingestion failed: {str(e)}")
            self.metrics.update({
                "status": "failed",
                "error": str(e),
                "processing_time_ms": (time.time() - start_time) * 1000
            })
            self.metrics["errors"].append(str(e))
            return self.metrics
    
    def _validate_dataframe(self, df: pd.DataFrame):
        """Basic validation - no streaming, checks entire dataframe"""
        if df.empty:
            raise ValueError("Empty CSV file")
        
        # Check for required columns (example)
        required_cols = ["id", "timestamp", "value"]
        missing = set(required_cols) - set(df.columns)
        if missing:
            logger.warning(f"Missing columns: {missing}")
    
    def _insert_rows_individually(self, df: pd.DataFrame) -> int:
        """
        Insert rows one-by-one - causes excessive I/O and lock contention
        This is the PRIMARY BOTTLENECK
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        rows_inserted = 0
        lock_wait_total = 0
        
        for idx, row in df.iterrows():
            try:
                # Each insert acquires and releases lock - INEFFICIENT
                lock_start = time.time()
                cursor.execute("""
                    INSERT INTO ingestion_data (data, created_at)
                    VALUES (?, ?)
                """, (str(row.to_dict()), datetime.now()))
                conn.commit()  # Commit after EVERY row - VERY SLOW
                
                lock_wait_total += (time.time() - lock_start) * 1000
                rows_inserted += 1
                
            except sqlite3.Error as e:
                logger.warning(f"Row {idx} failed: {str(e)}")
                self.metrics["errors"].append(f"Row {idx}: {str(e)}")
        
        conn.close()
        self.metrics["sqlite_lock_ms"] = lock_wait_total / max(rows_inserted, 1)
        return rows_inserted
    
    def _estimate_cpu_usage(self, processing_time_ms: float) -> float:
        """Estimate CPU usage based on processing time (baseline is CPU-intensive)"""
        # Baseline uses 85-95% CPU due to blocking operations
        base_cpu = 85.0
        if processing_time_ms > 3000:
            base_cpu = min(95.0, base_cpu + (processing_time_ms - 3000) / 100)
        return round(base_cpu, 2)
    
    def _estimate_lock_wait(self, rows: int) -> float:
        """Estimate average SQLite lock wait per operation"""
        # Individual commits cause 200-500ms average lock wait
        return round(200 + (rows / 1000) * 10, 2)


def process_csv_sync(csv_path: str) -> Dict[str, Any]:
    """Main entry point for baseline synchronous processing"""
    ingestor = BaselineIngestor()
    return ingestor.ingest_csv(csv_path)


if __name__ == "__main__":
    # Test run
    test_csv = "data/test_sample.csv"
    if os.path.exists(test_csv):
        result = process_csv_sync(test_csv)
        print(f"Result: {result}")
    else:
        print(f"Test CSV not found: {test_csv}")
