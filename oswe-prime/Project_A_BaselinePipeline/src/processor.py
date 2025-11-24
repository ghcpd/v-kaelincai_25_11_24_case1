#!/usr/bin/env python3
import sys
import os
import time
import json
import sqlite3
import pandas as pd
import psutil

# Baseline Python processor that blocks and does per-row SQLite inserts

def per_row_insert(conn, df, tbl='records', edge_case_flags=None):
    if edge_case_flags is None:
        edge_case_flags = []
    cur = conn.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS records (id TEXT, ts TEXT, value REAL, dims TEXT)')
    start = time.time()
    lock_waits = 0
    insert_times = []
    for idx, row in df.iterrows():
        rstart = time.time()
        try:
            try:
                value_float = float(row.get('value') if row.get('value')!='' else 0)
            except Exception:
                value_float = 0.0
                # record edge-case
                edge_case_flags.append('value_coerce')
            cur.execute('INSERT INTO records VALUES (?, ?, ?, ?)', (str(row.get('id')), str(row.get('timestamp')), value_float, json.dumps(row.get('dimensions')) if 'dimensions' in row else '{}'))
            conn.commit()
        except sqlite3.OperationalError as e:
            lock_waits += 1
            time.sleep(0.01)
            cur.execute('INSERT INTO records VALUES (?, ?, ?, ?)', (str(row.get('id')), str(row.get('timestamp')), float(row.get('value') if row.get('value')!='' else 0), json.dumps(row.get('dimensions')) if 'dimensions' in row else '{}'))
            conn.commit()
        insert_times.append((time.time()-rstart)*1000)
    return insert_times, lock_waits


def main():
    if len(sys.argv) < 2:
        print('usage: processor.py <csv_file>')
        sys.exit(1)
    csv_file = sys.argv[1]
    out_json = csv_file + '.out.json'
    metrics = {}
    edge_case_flags = []

    start = time.time()
    # measure CPU percent in background
    proc = psutil.Process()
    cpu_samples = []
    try:
        df = pd.read_csv(csv_file)
    except Exception as e:
        metrics['error'] = 'csv_parse_error'
        with open(out_json, 'w') as f:
            json.dump(metrics, f)
        sys.exit(2)

    # open sqlite
    conn = sqlite3.connect(csv_file + '.db', timeout=30)
    insert_times, lock_waits = per_row_insert(conn, df, tbl='records', edge_case_flags=edge_case_flags)
    duration = (time.time() - start) * 1000
    metrics['insert_count'] = len(insert_times)
    metrics['avg_insert_ms'] = sum(insert_times)/len(insert_times) if insert_times else 0
    metrics['p95_insert_ms'] = sorted(insert_times)[int(len(insert_times)*0.95)-1] if insert_times else 0
    metrics['sqlite_lock_waits'] = lock_waits
    metrics['edge_case_flags'] = edge_case_flags
    metrics['duration_ms'] = duration
    metrics['cpu_percent'] = proc.cpu_percent(interval=None) # instant reading

    with open(out_json, 'w') as f:
        json.dump(metrics, f)
    print('Processing complete: wrote', out_json)

if __name__ == '__main__':
    main()
