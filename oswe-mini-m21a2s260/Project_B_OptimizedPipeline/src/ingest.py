import sqlite3
import time
import os
import polars as pl
import pyarrow as pa
import pyarrow.csv as pacsv

DB = os.path.join(os.path.dirname(__file__), '..', 'data', 'optimized.db')
os.makedirs(os.path.dirname(DB), exist_ok=True)

def ingest_stream(csv_path):
    t0 = time.time()
    # Use pyarrow to stream CSV
    reader = pacsv.open_csv(csv_path)
    batches = []
    rows = 0
    for batch in reader:
        batches.append(batch)
        rows += batch.num_rows
    # Convert record batches to a table
    if batches and isinstance(batches[0], pa.RecordBatch):
        table = pa.Table.from_batches(batches)
    else:
        table = pa.concat_tables(batches)
    # Use polars for fast aggregation
    df = pl.from_arrow(table)
    # Polars may use `group_by` depending on installed version
    try:
        agg = df.groupby('id').agg(pl.col('value').sum()).to_pandas()
    except Exception:
        agg = df.group_by('id').agg(pl.col('value').sum()).to_pandas()

    conn = sqlite3.connect(DB, timeout=30)
    cur = conn.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS metrics(id INTEGER PRIMARY KEY AUTOINCREMENT, value REAL)')
    conn.commit()
    # Batched insert
    insert_start = time.time()
    values = [(float(x),) for x in agg['value']]
    cur.executemany('INSERT INTO metrics(value) VALUES (?)', values)
    conn.commit()
    insert_time = time.time() - insert_start
    conn.close()
    total = time.time() - t0
    return {
        'rows': rows,
        'total': total,
        'insert_time': insert_time
    }

if __name__ == '__main__':
    import sys
    res = ingest_stream(sys.argv[1])
    print(res)
