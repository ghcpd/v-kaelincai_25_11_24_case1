import os, json, sys
base_path = os.path.join('Project_A_BaselinePipeline','results','baseline_metrics.json')
opt_path = os.path.join('Project_B_OptimizedPipeline','results','optimized_metrics.json')
try:
    base = json.load(open(base_path))
    opt = json.load(open(opt_path))
except Exception as e:
    print('Error reading metrics:', e)
    sys.exit(1)
report = {
    'baseline': base,
    'optimized': opt,
}
report['p50_delta_ms'] = (base.get('p50_latency_ms',0) or 0) - (opt.get('p50_latency_ms',0) or 0)
report['p95_delta_ms'] = (base.get('p95_latency_ms',0) or 0) - (opt.get('p95_latency_ms',0) or 0)
if base.get('throughput_rps') and base.get('throughput_rps')>0:
    report['throughput_multiplier'] = (opt.get('throughput_rps',0) or 0) / base.get('throughput_rps')
else:
    report['throughput_multiplier'] = None
# CPU change
report['cpu_change_percent'] = (opt.get('cpu_avg_percent',0) or 0) - (base.get('cpu_avg_percent',0) or 0)

# SQLite lock waits sample if present in result details
try:
    b_details = base
    o_details = opt
    report['sqlite_lock_waits_delta'] = (b_details.get('sqlite_lock_waits', 0) or 0) - (o_details.get('sqlite_lock_waits', 0) or 0)
except Exception:
    report['sqlite_lock_waits_delta'] = None

open('compare_report.md','w').write('# Compare Report\n\n' + json.dumps(report, indent=2))
print('compare_report.md generated')
