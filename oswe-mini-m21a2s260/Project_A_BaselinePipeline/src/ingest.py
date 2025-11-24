import sqlite3
import pandas as pd
import time
import os

DB = os.path.join(os.path.dirname(__file__), '..', 'data', 'baseline.db')
os.makedirs(os.path.dirname(DB), exist_ok=True)

def ingest_sync(csv_path: str):
    t0 = time.time()
    df = pd.read_csv(csv_path)
    read_time = time.time() - t0
    conn = sqlite3.connect(DB, timeout=30)
    cur = conn.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS metrics(id INTEGER PRIMARY KEY AUTOINCREMENT, value REAL)')
    conn.commit()
    insert_start = time.time()
    for _, row in df.iterrows():
        cur.execute('INSERT INTO metrics(value) VALUES (?)', (float(row.get('value', 0) or 0),))
        conn.commit()
    insert_time = time.time() - insert_start
    conn.close()
    total = time.time() - t0
    return {
        'read_time': read_time,
        'insert_time': insert_time,
        'total': total,
        'rows': len(df)
    }

if __name__ == '__main__':
    import sys
    res = ingest_sync(sys.argv[1])
    print(res)
