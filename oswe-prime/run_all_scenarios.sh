#!/bin/bash
set -e
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT"
scenarios=$(python - <<'PY'
import json
print('\n'.join([s['id'] for s in json.load(open('shared_artifacts/test_scenarios.json'))]))
PY
)
for s in $scenarios; do
  echo "Running scenario $s"
  # Baseline
  pushd Project_A_BaselinePipeline
  SCENARIO=$s ./run_tests.sh || true
  popd
  # Optimized
  pushd Project_B_OptimizedPipeline
  SCENARIO=$s ./run_tests.sh || true
  popd
  # copy results
  cp Project_A_BaselinePipeline/results/baseline_metrics.json results/baseline_metrics_$s.json || true
  cp Project_B_OptimizedPipeline/results/optimized_metrics.json results/optimized_metrics_$s.json || true
done
# Aggregated compare
python compare_reports/generate_compare.py
