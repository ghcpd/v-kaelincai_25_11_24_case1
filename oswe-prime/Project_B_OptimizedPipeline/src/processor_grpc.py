from concurrent import futures
import grpc
import time
import io
import sqlite3
import json
import sys
import os
import argparse
import psutil
import pyarrow.csv as csv
import pyarrow as pa
import polars as pl

import ingest_pb2
import ingest_pb2_grpc

class IngestServicer(ingest_pb2_grpc.IngestServicer):
    def __init__(self, db_path=':memory:'):
        self.db_path = db_path

    def StreamCsv(self, request_iterator, context):
        # accumulate bytes into a BytesIO buffer
        buf = io.BytesIO()
        for req in request_iterator:
            buf.write(req.chunk)
        buf.seek(0)
        # parse CSV via pyarrow
        try:
            table = csv.read_csv(buf)
            # convert to polars and aggregate
            # convert to polars; for nested parsing, fall back to pandas for robust json handling
            pandas_df = table.to_pandas()
            if 'dimensions' in pandas_df.columns:
                def extract_dims_a(s):
                    try:
                        d = json.loads(s) if isinstance(s, str) else {}
                        return d.get('a')
                    except Exception:
                        return None
                pandas_df['dims_a'] = pandas_df['dimensions'].apply(extract_dims_a)
            df = pl.from_pandas(pandas_df)
            group_cols = ['value'] + (['dims_a'] if 'dims_a' in pandas_df.columns else [])
            agg = df.groupby(group_cols, maintain_order=False).agg(pl.col('value').count().alias('count'))
            # write to sqlite in batch
            conn = sqlite3.connect(self.db_path, timeout=30)
            cur = conn.cursor()
            cur.execute('CREATE TABLE IF NOT EXISTS records_opt (value REAL, count INTEGER, dims_a TEXT)')
            batch = []
            edge_case_flags = []
            for r in agg.to_dicts():
                if 'dims_a' in r:
                    try:
                        value_float = float(r['value'])
                    except Exception:
                        value_float = 0.0
                        edge_case_flags.append('value_coerce')
                    batch.append((value_float, int(r['count']), r['dims_a']))
                else:
                    try:
                        value_float = float(r['value'])
                    except Exception:
                        value_float = 0.0
                        edge_case_flags.append('value_coerce')
                    batch.append((value_float, int(r['count']), None))
            lock_waits = 0
            insert_times = []
            cur.execute('BEGIN')
            try:
                for row in batch:
                    istart = time.time()
                    try:
                        cur.execute('INSERT INTO records_opt (value, count, dims_a) VALUES (?, ?, ?)', row)
                    except sqlite3.OperationalError:
                        lock_waits += 1
                        time.sleep(0.01)
                        cur.execute('INSERT INTO records_opt (value, count, dims_a) VALUES (?, ?, ?)', row)
                    insert_times.append((time.time()-istart)*1000)
                conn.commit()
            except Exception as e:
                conn.rollback()
                raise
            metrics = {'rows': len(df), 'sqlite_insert_count': len(batch), 'sqlite_lock_waits': lock_waits, 'avg_insert_ms': sum(insert_times)/len(insert_times) if insert_times else 0, 'edge_case_flags': list(set(edge_case_flags))}
            resp = ingest_pb2.CsvResp(status='ok', details=json.dumps(metrics))
            return resp
        except Exception as e:
            return ingest_pb2.CsvResp(status='error', details=str(e))


def serve(port=50051, db_path='processor_opt.db'):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    ingest_pb2_grpc.add_IngestServicer_to_server(IngestServicer(db_path=db_path), server)
    server.add_insecure_port('[::]:%d' % port)
    server.start()
    print('gRPC processor listening on port', port)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.stop(0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=50051)
    parser.add_argument('--db', type=str, default='processor_opt.db')
    args = parser.parse_args()
    serve(port=args.port, db_path=args.db)
