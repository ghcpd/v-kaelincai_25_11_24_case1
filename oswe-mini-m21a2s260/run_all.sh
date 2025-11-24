#!/usr/bin/env bash
set -e
echo 'Running Project A baseline tests'
pushd Project_A_BaselinePipeline
./run_tests.sh || true
popd
echo 'Running Project B optimized tests'
pushd Project_B_OptimizedPipeline
./run_tests.sh || true
popd

mkdir -p results
cp Project_A_BaselinePipeline/results/* results/ 2>/dev/null || true
cp Project_B_OptimizedPipeline/results/* results/ 2>/dev/null || true
python - <<'PY'
import json, sys
pad = ' ' * 2
try:
  a = json.load(open('Project_A_BaselinePipeline/results/baseline_metrics.json'))
except Exception:
  a={'runs':[]}
try:
  b = json.load(open('Project_B_OptimizedPipeline/results/optimized_metrics.json'))
except Exception:
  b={'runs':[]}
from statistics import mean
summary = {
  'baseline_mean': mean(a['runs']) if a['runs'] else None,
  'optimized_mean': mean(b['runs']) if b['runs'] else None,
}
open('compare_report.md','w').write('# Comparison\n\n'+str(summary))
print('Wrote compare_report.md')
PY
echo 'done'
