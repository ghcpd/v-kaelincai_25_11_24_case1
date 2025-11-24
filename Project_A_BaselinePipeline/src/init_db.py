"""
Initialize SQLite database for baseline pipeline
"""

import sqlite3
import os


def init_database(db_path: str = "data/baseline.db"):
    """Create database and tables"""
    
    # Ensure data directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create ingestion data table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ingestion_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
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
    
    conn.commit()
    conn.close()
    
    print(f"Database initialized: {db_path}")


if __name__ == "__main__":
    init_database()
