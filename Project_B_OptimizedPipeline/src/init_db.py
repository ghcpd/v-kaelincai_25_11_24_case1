"""
Initialize SQLite database for optimized pipeline
"""

import sqlite3
import os


def init_database(db_path: str = "data/optimized.db"):
    """Create database and tables with optimized schema"""
    
    # Ensure data directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create ingestion data table with indexes for faster queries
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ingestion_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Add index on created_at for time-based queries
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_created_at 
        ON ingestion_data(created_at)
    """)
    
    # Create metrics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scenario_id TEXT,
            latency_ms REAL,
            throughput_rps REAL,
            cpu_util_percent REAL,
            sqlite_lock_ms REAL,
            status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create job tracking table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            job_id TEXT PRIMARY KEY,
            status TEXT,
            rows_processed INTEGER,
            processing_time_ms REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()
    
    print(f"Optimized database initialized: {db_path}")


if __name__ == "__main__":
    init_database()
