import json
import os
import sys
import time
import sqlite3
from typing import Dict, Any

import pandas as pd

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None


def init_db(db_path: str):
    conn = sqlite3.connect(db_path, timeout=1.0, check_same_thread=False)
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
    conn.commit()
    return conn


def process_file(csv_path: str, db_path: str) -> Dict[str, Any]:
    start_time = time.perf_counter()
    proc = psutil.Process() if psutil else None
    if proc:
        proc.cpu_percent(interval=None)
    df = pd.read_csv(csv_path)
    conn = init_db(db_path)
    cur = conn.cursor()
    rows_inserted = 0
    lock_wait_ms_total = 0.0
    errors = []
    max_retries = 3
    for row in df.itertuples(index=False):
        t0 = time.perf_counter()
        value_tuple = tuple(row)
        for attempt in range(max_retries):
            try:
                cur.execute(
                    "INSERT INTO records (id, timestamp, category, value, meta_json) VALUES (?, ?, ?, ?, ?)",
                    value_tuple,
                )
                conn.commit()
                rows_inserted += 1
                break
            except sqlite3.OperationalError as e:
                waited_ms = (time.perf_counter() - t0) * 1000
                if 'locked' in str(e).lower():
                    lock_wait_ms_total += waited_ms
                    time.sleep(0.05)
                else:
                    errors.append(str(e))
                    break
    duration_ms = (time.perf_counter() - start_time) * 1000
    cpu_percent = proc.cpu_percent(interval=0.05) if proc else None
    return {
        "rows_inserted": rows_inserted,
        "duration_ms": duration_ms,
        "cpu_percent": cpu_percent,
        "sqlite_lock_wait_ms": lock_wait_ms_total,
        "errors": errors,
    }


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "csv_path_required"}))
        sys.exit(1)
    csv_path = sys.argv[1]
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'reporting.db')
    try:
        result = process_file(csv_path, db_path)
        print(json.dumps(result))
        sys.exit(0 if not result.get('errors') else 1)
    except Exception as e:  # pragma: no cover
        print(json.dumps({"error": str(e)}))
        sys.exit(1)


if __name__ == '__main__':
    main()
