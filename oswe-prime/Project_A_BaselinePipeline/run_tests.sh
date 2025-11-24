#!/bin/bash
# Run baseline server and tests
set -e
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT"
# Start Node.js server in background
if [ -x "$(command -v node)" ]; then
  npm install --prefix . >/dev/null || true
  node src/server.js &
  SERVER_PID=$!
  echo "Started baseline server PID $SERVER_PID"
else
  echo "Node.js not installed; please install Node.js >= 18"
  exit 1
fi
# Wait boot
sleep 1
# Run Python tests
python -m pip install -r requirements.txt
python tests/test_runner.py
# Stop server
kill $SERVER_PID || true

# Show metrics
cat results/baseline_metrics.json
