import sys
import sqlite3
import pandas as pd
import json
import time
import os

# Usage: python baseline_ingest.py file.csv
# Reads full CSV into pandas, inserts rows individually into SQLite

def usage():
    print('Usage: python baseline_ingest.py <csv_path>')


def main():
    if len(sys.argv) < 2:
        usage()
        sys.exit(1)
    path = sys.argv[1]
    if not os.path.exists(path):
        print('File not found', path)
        sys.exit(2)

    conn = sqlite3.connect('baseline_ingest.db', timeout=5)
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS rows(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)')
    conn.commit()

    start = time.time()
    try:
        df = pd.read_csv(path)
    except Exception as e:
        print('READ_ERROR', str(e))
        sys.exit(3)

    # simulate per-row insert with commit per row
    inserted = 0
    lock_wait_ms = 0
    for _, row in df.iterrows():
        json_data = row.to_json(force_ascii=False)
        try:
            c.execute('INSERT INTO rows(data) VALUES (?)', (json_data,))
            conn.commit()
            inserted += 1
        except sqlite3.DatabaseError as dbe:
            err_text = str(dbe)
            print('DB_ERROR', err_text)
            if 'locked' in err_text.lower():
                t0 = time.time()
                # attempt simple retry
                time.sleep(0.05)
                try:
                    c.execute('INSERT INTO rows(data) VALUES (?)', (json_data,))
                    conn.commit()
                    inserted += 1
                except Exception:
                    pass
                lock_wait_ms += (time.time() - t0) * 1000
            # continue and record
            continue
    end = time.time()
    elapsed = end - start
    print(json.dumps({'rows_inserted': inserted, 'elapsed_seconds': elapsed, 'lock_wait_ms': lock_wait_ms}))
    conn.close()


if __name__ == '__main__':
    main()
