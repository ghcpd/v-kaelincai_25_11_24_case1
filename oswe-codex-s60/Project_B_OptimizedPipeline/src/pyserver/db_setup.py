import os
import sqlite3


def init_db(db_path: str):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER,
            timestamp TEXT,
            category TEXT,
            value REAL,
            meta_json TEXT
        );
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS aggregates (
            category TEXT PRIMARY KEY,
            value_sum REAL
        );
        """
    )
    conn.commit()
    conn.close()

if __name__ == '__main__':
    here = os.path.dirname(os.path.dirname(__file__))
    db_path = os.path.join(here, 'data', 'reporting.db')
    init_db(db_path)
    print(f"Initialized DB at {db_path}")
