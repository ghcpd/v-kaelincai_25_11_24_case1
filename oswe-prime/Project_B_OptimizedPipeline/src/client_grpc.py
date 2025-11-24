import grpc
import sys
import time
import os
import ingest_pb2
import ingest_pb2_grpc

def send_file(file_path, host='localhost:50051'):
    channel = grpc.insecure_channel(host)
    stub = ingest_pb2_grpc.IngestStub(channel)
    def gen():
        with open(file_path, 'rb') as f:
            while True:
                chunk = f.read(64*1024)
                if not chunk:
                    break
                yield ingest_pb2.CsvReq(chunk=chunk)
    resp = stub.StreamCsv(gen())
    return resp

if __name__ == '__main__':
    file_path = sys.argv[1]
    h = sys.argv[2] if len(sys.argv) > 2 else 'localhost:50051'
    print(send_file(file_path, h))
