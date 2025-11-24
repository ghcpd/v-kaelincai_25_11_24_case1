#!/usr/bin/env bash
# Generates Python gRPC artifacts from proto file
python -m grpc_tools.protoc -I./proto --python_out=. --grpc_python_out=. ./proto/ingest.proto

echo "Protobuf artifacts generated (ingest_pb2.py, ingest_pb2_grpc.py)"