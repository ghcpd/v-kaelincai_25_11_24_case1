import asyncio
import os
import sys
import importlib
from pathlib import Path

import grpc
from grpc_tools import protoc

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
PROTO_PATH = PROJECT_ROOT / 'proto' / 'ingest.proto'


def generate_proto():
    # Generate gRPC stubs into pyserver package
    protoc.main([
        'protoc',
        f'-I{PROJECT_ROOT / "proto"}',
        f'--python_out={HERE}',
        f'--grpc_python_out={HERE}',
        str(PROTO_PATH)
    ])


# Ensure stubs are generated
try:
    import ingest_pb2  # type: ignore
    import ingest_pb2_grpc  # type: ignore
except ImportError:
    generate_proto()
    # reload
    ingest_pb2 = importlib.import_module('ingest_pb2')
    ingest_pb2_grpc = importlib.import_module('ingest_pb2_grpc')
else:
    # Ensure modules are discoverable
    ingest_pb2 = importlib.import_module('ingest_pb2')
    ingest_pb2_grpc = importlib.import_module('ingest_pb2_grpc')

from processor import process_bytes  # noqa: E402

class IngestService(ingest_pb2_grpc.IngestServiceServicer):
    async def IngestCSV(self, request_iterator, context):
        data_chunks = []
        async for req in request_iterator:
            data_chunks.append(req.chunk)
        data = b''.join(data_chunks)
        db_path = os.path.join(PROJECT_ROOT, 'data', 'reporting.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        result = process_bytes(data, db_path=db_path)
        return ingest_pb2.IngestResponse(
            rows_inserted=result.get('rows_inserted', 0),
            duration_ms=result.get('duration_ms', 0.0),
            cpu_percent=result.get('cpu_percent') or 0.0,
            sqlite_lock_wait_ms=result.get('sqlite_lock_wait_ms', 0.0),
            errors=result.get('errors', []),
        )


async def serve():
    server = grpc.aio.server(options=[
        ('grpc.max_send_message_length', 50 * 1024 * 1024),
        ('grpc.max_receive_message_length', 50 * 1024 * 1024),
    ])
    ingest_pb2_grpc.add_IngestServiceServicer_to_server(IngestService(), server)
    port = os.getenv('GRPC_PORT', '50051')
    listen_addr = f'[::]:{port}'
    server.add_insecure_port(listen_addr)
    await server.start()
    print(f"gRPC server listening on {listen_addr}")
    await server.wait_for_termination()


if __name__ == '__main__':
    try:
        asyncio.run(serve())
    except KeyboardInterrupt:
        sys.exit(0)
