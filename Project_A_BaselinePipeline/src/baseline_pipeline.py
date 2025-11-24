"""
Project A: Baseline Pipeline
Synchronous ingestion with per-row inserts and full-file CSV processing.
Simulates Node.js blocking on Python subprocess.
"""

import time
import csv
import json
import sqlite3
from pathlib import Path
from typing import Tuple, List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class BaselineCSVProcessor:
    """Processes CSV files using Pandas-like full-file reads and per-row inserts."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        
    def process_csv_file(self, csv_path: str) -> Tuple[int, int, float]:
        """
        Process CSV file (baseline: blocking, full-file read).
        
        Returns:
            (successful_records, failed_records, ingest_time_ms)
        """
        start_time = time.time()
        successful = 0
        failed = 0
        
        try:
            # Simulate pandas full-file read (blocking)
            records = self._read_csv_full_file(csv_path)
            
            # Insert records one at a time (per-row)
            for record in records:
                try:
                    self._insert_record_individual(record)
                    successful += 1
                except Exception as e:
                    failed += 1
                    self.logger.warning(f"Failed to insert record: {e}")
                    
        except Exception as e:
            self.logger.error(f"Error processing CSV: {e}")
            failed += len(records) if 'records' in locals() else 0
            
        ingest_time_ms = (time.time() - start_time) * 1000
        self.logger.info(f"CSV processing complete: {successful} success, {failed} failed in {ingest_time_ms:.2f}ms")
        
        return successful, failed, ingest_time_ms
    
    def _read_csv_full_file(self, csv_path: str) -> List[Dict[str, str]]:
        """Read entire CSV file into memory (simulating Pandas behavior)."""
        records = []
        read_start = time.time()
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    records.append(row)
        except Exception as e:
            raise Exception(f"CSV read failed: {e}")
        
        read_time = (time.time() - read_start) * 1000
        self.logger.debug(f"CSV read completed: {len(records)} records in {read_time:.2f}ms")
        
        return records
    
    def _insert_record_individual(self, record: Dict[str, str]) -> bool:
        """Insert single record to database (per-row lock overhead)."""
        try:
            conn = sqlite3.connect(self.db_path, timeout=10.0)
            cursor = conn.cursor()
            
            insert_start = time.time()
            
            cursor.execute('''
                INSERT INTO ingestion_records 
                (id, timestamp, user_id, event_type, value, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                record.get('id', ''),
                record.get('timestamp', ''),
                record.get('user_id', 0),
                record.get('event_type', ''),
                record.get('value', 0),
                record.get('metadata', '')
            ))
            
            conn.commit()
            
            insert_time = (time.time() - insert_start) * 1000
            if insert_time > 100:  # Log slow inserts
                self.logger.debug(f"Slow insert detected: {insert_time:.2f}ms")
            
            return True
        except sqlite3.OperationalError as e:
            if "locked" in str(e):
                self.logger.warning(f"Database lock encountered during insert")
            raise
        except Exception as e:
            raise Exception(f"Insert failed for record {record.get('id')}: {e}")
        finally:
            try:
                conn.close()
            except:
                pass
    
    def get_record_count(self) -> int:
        """Get total records in database."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM ingestion_records')
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except Exception as e:
            self.logger.error(f"Failed to get record count: {e}")
            return 0


class BaselineReportingPipeline:
    """Simulates synchronous Node.js calling Python via subprocess."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.processor = BaselineCSVProcessor(db_path)
        self.logger = logging.getLogger(__name__)
        
    def ingest_csv(self, csv_path: str) -> Dict[str, Any]:
        """
        Simulate Node.js /ingest handler: blocking call to Python subprocess.
        """
        request_start = time.time()
        
        try:
            # Process CSV (blocking - Node.js event loop starved)
            successful, failed, ingest_time = self.processor.process_csv_file(csv_path)
            
            # Simulate aggregation calculation
            aggregation_start = time.time()
            aggregation = self._simple_aggregation()
            aggregation_time = (time.time() - aggregation_start) * 1000
            
            total_time = (time.time() - request_start) * 1000
            
            return {
                'status': 'success',
                'successful_records': successful,
                'failed_records': failed,
                'total_time_ms': total_time,
                'ingest_time_ms': ingest_time,
                'aggregation_time_ms': aggregation_time,
                'aggregation': aggregation,
                'total_records': self.processor.get_record_count()
            }
        except Exception as e:
            self.logger.error(f"Ingestion failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'total_time_ms': (time.time() - request_start) * 1000
            }
    
    def _simple_aggregation(self) -> Dict[str, Any]:
        """Perform simple aggregation on records (simulating reporting)."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Simple aggregations
            cursor.execute('SELECT COUNT(*) as total FROM ingestion_records')
            total = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(DISTINCT user_id) as users FROM ingestion_records')
            users = cursor.fetchone()[0]
            
            cursor.execute('SELECT event_type, COUNT(*) as count FROM ingestion_records GROUP BY event_type')
            events = {row[0]: row[1] for row in cursor.fetchall()}
            
            cursor.execute('SELECT AVG(value) as avg_value FROM ingestion_records WHERE value > 0')
            avg_value = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_records': total,
                'unique_users': users,
                'events_by_type': events,
                'average_value': round(avg_value, 2) if avg_value else 0
            }
        except Exception as e:
            self.logger.error(f"Aggregation failed: {e}")
            return {}
