#!/bin/bash
set -e
ROOT=$(cd "$(dirname "$0")" && pwd)
cd "$ROOT"
# Run baseline
cd Project_A_BaselinePipeline
./run_tests.sh
cd ..
# Run optimized
cd Project_B_OptimizedPipeline
./run_tests.sh
cd ..
# Aggregate
python - <<'PY'
import json, os
base = json.load(open('Project_A_BaselinePipeline/results/baseline_metrics.json'))
opt = json.load(open('Project_B_OptimizedPipeline/results/optimized_metrics.json'))
report = { 'baseline': base, 'optimized': opt }
report['p50_delta_ms'] = base.get('p50_latency_ms',0) - opt.get('p50_latency_ms',0)
report['p95_delta_ms'] = base.get('p95_latency_ms',0) - opt.get('p95_latency_ms',0)
report['throughput_multiplier'] = (opt.get('throughput_rps',1) / base.get('throughput_rps',1)) if base.get('throughput_rps',0)>0 else None
open('compare_report.md','w').write('# Compare Report\n\n' + json.dumps(report, indent=2))
print('Compare written to compare_report.md')
PY
firefox compare_report.md || true
