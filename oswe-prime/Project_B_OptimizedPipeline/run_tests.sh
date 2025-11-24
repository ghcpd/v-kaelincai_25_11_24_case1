#!/bin/bash
set -e
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT"
# Create virtualenv and install
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
# generate grpc code
python -m grpc_tools.protoc -I./src --python_out=./src --grpc_python_out=./src ./src/ingest.proto
# start python gRPC server
python src/processor_grpc.py --port 50051 --db processor_opt.db &
GRPC_PID=$!
sleep 1
# Start Node server and worker
if [ -x "$(command -v node)" ]; then
  npm install --prefix . >/dev/null || true
  node src/server.js &
  SERVER_PID=$!
  node src/worker.js &
  WORKER_PID=$!
else
  echo "Node.js is required"
  exit 1
fi
sleep 2
# run test
python tests/test_runner.py
# stop
kill $GRPC_PID || true
kill $SERVER_PID || true
kill $WORKER_PID || true

cat results/optimized_metrics.json
