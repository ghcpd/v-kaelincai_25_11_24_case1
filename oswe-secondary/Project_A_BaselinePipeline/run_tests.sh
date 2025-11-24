#!/usr/bin/env bash
set -e
# Run baseline tests: start server, run load, collect metrics
.
PROJECT_DIR=$(pwd)
cd src

# start Node server in background
node server.js &
NODE_PID=$!

# wait for server to start
sleep 1

# run Python load harness
python ../tests/load_test.py --url http://localhost:3000/ingest --scenarios ../shared/test_scenarios.json --out ../results/results_pre.json --log ../logs/baseline_log.txt

# kill server
kill $NODE_PID || true

echo "Baseline tests complete. Results in results/ and logs/."
python ../tools/generate_summary.py ../results/results_pre.json || true
cp ../results/results_pre.json ../results/baseline_metrics.json || true