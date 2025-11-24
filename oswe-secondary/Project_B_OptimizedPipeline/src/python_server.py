import asyncio
import uvicorn
from fastapi import FastAPI, Request
import sqlite3
import os
import time
import json
import pyarrow as pa
import pyarrow.csv as pv
import polars as pl
from concurrent.futures import ThreadPoolExecutor
import psutil

app = FastAPI()

DB_PATH = 'optimized_ingest.db'
BATCH_SIZE = int(os.environ.get('BATCH_SIZE', 500))

executor = ThreadPoolExecutor(max_workers=4)

@app.post('/stream_ingest')
async def stream_ingest(request: Request):
    # read incoming body in chunks (simulate streaming)
    # write to a temp file as we go
    tmpfile = f'/tmp/ingest_{int(time.time() * 1000)}.csv'
    os.makedirs('/tmp', exist_ok=True)
    size = 0
    with open(tmpfile, 'wb') as f:
        async for chunk in request.stream():
            if not chunk:
                continue
            f.write(chunk)
            size += len(chunk)

    # process file via pyarrow in streaming / polars
    cpu_before = psutil.cpu_percent(interval=None)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS rows(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)')
    conn.commit()

    start = time.time()
    try:
        # For streaming read, use pyarrow.csv streaming read to a Table then chunk and convert to polars
        table = pv.read_csv(tmpfile, read_options=pv.ReadOptions(block_size=1_000_000))
        # convert to polars
        df = pl.from_arrow(table)
        # Example parallel aggregation
        agg = df.groupby('value').agg(pl.count('value').alias('count'))
        # Batch insert into sqlite
        rows = df.iter_rows(named=True)
        batch = []
        inserted = 0
        lock_wait_ms = 0
        for r in rows:
            batch.append((json.dumps(r, ensure_ascii=False),))
            if len(batch) >= BATCH_SIZE:
                t0 = time.time()
                try:
                    c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                    conn.commit()
                except sqlite3.DatabaseError as dbe:
                    # attempt retry a few times if locked
                    retry_at = time.time()
                    time.sleep(0.1)
                    try:
                        c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                        conn.commit()
                    except Exception:
                        pass
                    lock_wait_ms += (time.time() - retry_at) * 1000
                inserted += len(batch)
                batch = []
        if batch:
            t0 = time.time()
            try:
                c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                conn.commit()
            except sqlite3.DatabaseError:
                time.sleep(0.1)
                try:
                    c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                    conn.commit()
                except Exception:
                    pass
            lock_wait_ms += (time.time() - t0) * 1000
            inserted += len(batch)

        elapsed = time.time() - start
        cpu_after = psutil.cpu_percent(interval=None)
        return {'status': 'ok', 'rows_inserted': inserted, 'elapsed_sec': elapsed, 'cpu_before': cpu_before, 'cpu_after': cpu_after, 'agg': agg.head(5).to_dicts(), 'lock_wait_ms': lock_wait_ms}
    except Exception as e:
        return {'status': 'error', 'error': str(e)}
    finally:
        conn.close()
        try:
            os.remove(tmpfile)
        except Exception:
            pass


if __name__ == '__main__':
    uvicorn.run(app, host='0.0.0.0', port=50051, log_level='info')
