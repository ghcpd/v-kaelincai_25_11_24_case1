from concurrent import futures
import grpc
import ingest_pb2
import ingest_pb2_grpc

import os
import time
import json
import sqlite3

# This server streams Chunk messages, writes to tmp file, then processes with pyarrow and polars

import sqlite3
import psutil
import pyarrow.csv as pv
import polars as pl

class IngestServicer(ingest_pb2_grpc.IngestServiceServicer):
    def StreamIngest(self, request_iterator, context):
        tmpfile = f'/tmp/ingest_{int(time.time() * 1000)}.csv'
        os.makedirs('/tmp', exist_ok=True)
        with open(tmpfile, 'wb') as f:
            for chunk in request_iterator:
                f.write(chunk.payload)
        # engage processing
        try:
            conn = sqlite3.connect('optimized_ingest.db', timeout=10)
            c = conn.cursor()
            c.execute('CREATE TABLE IF NOT EXISTS rows(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)')
            conn.commit()
            table = pv.read_csv(tmpfile, read_options=pv.ReadOptions(block_size=1_000_000))
            df = pl.from_arrow(table)
            rows = df.iter_rows(named=True)
            batch = []
            inserted = 0
            BATCH_SIZE = 500
            for r in rows:
                batch.append((json.dumps(r, ensure_ascii=False),))
                if len(batch) >= BATCH_SIZE:
                    c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                    conn.commit()
                    inserted += len(batch)
                    batch = []
            if batch:
                c.executemany('INSERT INTO rows(data) VALUES (?)', batch)
                conn.commit()
                inserted += len(batch)
            conn.close()
            os.remove(tmpfile)
            return ingest_pb2.IngestResponse(success=True, json_summary=json.dumps({'rows_inserted': inserted}))
        except Exception as e:
            return ingest_pb2.IngestResponse(success=False, json_summary=json.dumps({'error': str(e)}))


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    ingest_pb2_grpc.add_IngestServiceServicer_to_server(IngestServicer(), server)
    server.add_insecure_port('[::]:50052')
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    serve()
