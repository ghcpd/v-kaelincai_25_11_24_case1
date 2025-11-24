#!/usr/bin/env bash
set -e

cd src
# 1) start Redis (attempt). If docker pull fails we fall back to a local-invocation mode.
DOCKER_OK=0
if [ -x "$(command -v docker)" ]; then
  set +e
  docker-compose -f ../docker-compose.yml up -d
  if [ $? -eq 0 ]; then
    DOCKER_OK=1
  else
    echo 'docker-compose up failed - continuing in fallback (no Redis) mode.'
  fi
  set -e
else
  echo 'Docker not found - proceeding in fallback (no Redis) mode.'
fi

# 2) If Redis available (DOCKER_OK), attempt to use gRPC+queue path. Otherwise run lightweight fallback.
if [ "$DOCKER_OK" -eq 1 ]; then
  echo 'Using Redis/gRPC path: generating protos and starting grpc server + worker'
  ./generate_protos.sh || true
  python grpc_server.py &
  PY_GRPC_PID=$!
  sleep 1
  node server.js &
  NODE_PID=$!
  node worker-grpc.js &
  WORKER_PID=$!
else
  echo 'Using fallback path: starting python Flask fallback and node server (no Redis/worker)'
  python python_server_fallback.py &
  PY_GRPC_PID=$!
  sleep 1
  node server.js &
  NODE_PID=$!
  WORKER_PID=0
fi

# 5) run python load tests (similar to baseline but use optimized endpoints)
python ../Project_B_OptimizedPipeline/tests/load_test.py --url http://localhost:4000/ingest --scenarios ../shared/test_scenarios.json --out ../results/results_post.json --log ../logs/optimized_log.txt

# 6) cleanup
kill $NODE_PID $WORKER_PID $PY_GRPC_PID || true
if [ -x "$(command -v docker)" ]; then
  docker-compose -f ../docker-compose.yml down || true
fi

echo "Optimized tests complete. Results in results/ and logs/."
python ../tools/generate_summary.py ../results/results_post.json || true
cp ../results/results_post.json ../results/optimized_metrics.json || true