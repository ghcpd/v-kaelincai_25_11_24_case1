import io
import time
import sqlite3
from typing import Iterable, Dict, Any, List

import pyarrow as pa
import pyarrow.csv as pacsv
import polars as pl

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None


SCHEMA = ["id", "timestamp", "category", "value", "meta_json"]


def _chunked(iterable, size):
    chunk = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) >= size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def process_bytes(data: bytes, db_path: str) -> Dict[str, Any]:
    start_time = time.perf_counter()
    proc = psutil.Process() if psutil else None
    if proc:
        proc.cpu_percent(interval=None)

    # Try pyarrow streaming
    errors: List[str] = []
    table = None
    try:
        read_opts = pacsv.ReadOptions(block_size=1 << 20)
        parse_opts = pacsv.ParseOptions(ignore_empty_lines=True)
        convert_opts = pacsv.ConvertOptions(column_types={
            "id": pa.int64(),
            "timestamp": pa.string(),
            "category": pa.string(),
            "value": pa.float64(),
            "meta_json": pa.string(),
        })
        reader = pacsv.read_csv(pa.BufferReader(data), read_options=read_opts, parse_options=parse_opts, convert_options=convert_opts)
        table = reader
    except Exception as e:
        errors.append(f"pyarrow_error: {e}")
        # Fallback to pandas (more forgiving)
        import pandas as pd
        try:
            df_pd = pd.read_csv(io.BytesIO(data), on_bad_lines='warn')
            table = pa.Table.from_pandas(df_pd, preserve_index=False)
        except Exception as e2:
            errors.append(f"pandas_error: {e2}")
            table = pa.table({})

    # Convert to polars for parallel aggregations
    df_pl = pl.from_arrow(table) if table and table.num_rows > 0 else pl.DataFrame(schema=SCHEMA)

    # Example aggregation: sum of value by category
    agg_df = None
    try:
        agg_df = df_pl.groupby('category').agg(pl.col('value').sum().alias('value_sum'))
    except Exception as e:
        errors.append(f"polars_agg_error: {e}")

    # Batched SQLite inserts
    conn = sqlite3.connect(db_path, timeout=3.0, check_same_thread=False)
    conn.execute('pragma journal_mode=WAL;')
    conn.execute('pragma synchronous=NORMAL;')
    conn.execute('pragma busy_timeout=3000;')
    cur = conn.cursor()
    cur.execute(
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
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS aggregates (
            category TEXT PRIMARY KEY,
            value_sum REAL
        );
        """
    )

    rows_inserted = 0
    lock_wait_ms_total = 0.0
    if df_pl.height > 0:
        values_iter = df_pl.select(SCHEMA).iter_rows()
        for batch in _chunked(values_iter, 500):
            t0 = time.perf_counter()
            try:
                cur.executemany(
                    "INSERT INTO records (id, timestamp, category, value, meta_json) VALUES (?, ?, ?, ?, ?)",
                    batch,
                )
                rows_inserted += len(batch)
            except sqlite3.OperationalError as e:
                if 'locked' in str(e).lower():
                    lock_wait_ms_total += (time.perf_counter() - t0) * 1000
                    time.sleep(0.1)
                    cur.executemany(
                        "INSERT INTO records (id, timestamp, category, value, meta_json) VALUES (?, ?, ?, ?, ?)",
                        batch,
                    )
                    rows_inserted += len(batch)
                else:
                    errors.append(str(e))
            conn.commit()

    # Upsert aggregates
    if agg_df is not None:
        for row in agg_df.iter_rows(named=True):
            cur.execute(
                "INSERT INTO aggregates (category, value_sum) VALUES (?, ?) ON CONFLICT(category) DO UPDATE SET value_sum=excluded.value_sum",
                (row['category'], row['value_sum'])
            )
        conn.commit()

    conn.close()
    duration_ms = (time.perf_counter() - start_time) * 1000
    cpu_percent = proc.cpu_percent(interval=0.05) if proc else None
    return {
        'rows_inserted': rows_inserted,
        'duration_ms': duration_ms,
        'cpu_percent': cpu_percent,
        'sqlite_lock_wait_ms': lock_wait_ms_total,
        'errors': errors,
    }
