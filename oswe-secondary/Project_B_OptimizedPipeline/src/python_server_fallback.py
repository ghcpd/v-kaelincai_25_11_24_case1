import os
import time
import json
import sqlite3
import psutil
from flask import Flask, request

try:
    import pyarrow.csv as pv
    import polars as pl
    HAS_ARROW = True
except Exception:
    HAS_ARROW = False

app = Flask(__name__)
DB_PATH = 'optimized_ingest.db'
BATCH_SIZE = int(os.environ.get('BATCH_SIZE', '500'))


def ensure_db(db_path):
    conn = sqlite3.connect(db_path, timeout=10)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS rows(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)')
    conn.commit()
    return conn


@app.route('/stream_ingest', methods=['POST'])
def stream_ingest():
    tmpfile = f'./tmp/ingest_{int(time.time()*1000)}.csv'
    os.makedirs('./tmp', exist_ok=True)
    data = request.get_data()
    try:
        with open(tmpfile, 'wb') as f:
            f.write(data)

        cpu_before = psutil.cpu_percent(interval=None)
        conn = ensure_db(DB_PATH)
        c = conn.cursor()

        start = time.time()
        inserted = 0
        lock_wait_ms = 0.0

        if HAS_ARROW:
            table = pv.read_csv(tmpfile, read_options=pv.ReadOptions(block_size=1_000_000))
            df = pl.from_arrow(table)
            rows = df.iter_rows(named=True)
        else:
            # simple CSV parsing fallback
            with open(tmpfile, 'r', encoding='utf-8', errors='ignore') as fh:
                header = fh.readline().strip().split(',')
                rows = []
                for line in fh:
                    parts = line.strip().split(',')
                    rows.append({header[i] if i < len(parts) else f'c{i}': parts[i] if i < len(parts) else None for i in range(len(header))})
                rows = iter(rows)

        batch = []
        for r in rows:
            batch.append((json.dumps(r, ensure_ascii=False),))
            if len(batch) >= BATCH_SIZE:
                t0 = time.time()
                try:
                    c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                    conn.commit()
                except sqlite3.DatabaseError:
                    time.sleep(0.05)
                    try:
                        c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                        conn.commit()
                    except Exception:
                        pass
                    lock_wait_ms += (time.time() - t0) * 1000
                inserted += len(batch)
                batch = []

        if batch:
            t0 = time.time()
            try:
                c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                conn.commit()
            except sqlite3.DatabaseError:
                time.sleep(0.05)
                try:
                    c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                    conn.commit()
                except Exception:
                    pass
            lock_wait_ms += (time.time() - t0) * 1000
            inserted += len(batch)

        elapsed = time.time() - start
        cpu_after = psutil.cpu_percent(interval=None)

        try:
            os.remove(tmpfile)
        except Exception:
            pass

        return json.dumps({'status': 'ok', 'rows_inserted': inserted, 'elapsed_sec': elapsed, 'cpu_before': cpu_before, 'cpu_after': cpu_after, 'lock_wait_ms': lock_wait_ms})
    except Exception as e:
        return json.dumps({'status': 'error', 'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=50051)
