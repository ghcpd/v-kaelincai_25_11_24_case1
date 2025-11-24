import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS_DIR = ROOT / 'results'

baseline_path = RESULTS_DIR / 'baseline_metrics.json'
optimized_path = RESULTS_DIR / 'optimized_metrics.json'

if not baseline_path.exists() or not optimized_path.exists():
    raise SystemExit('baseline_metrics.json or optimized_metrics.json not found in results/')

baseline = json.loads(baseline_path.read_text())
optimized = json.loads(optimized_path.read_text())

rows = []
for sid, b_res in baseline.items():
    if sid not in optimized:
        continue
    o_res = optimized[sid]
    b_client = b_res.get('client', {})
    o_client = o_res.get('client', {})
    b_lat = b_client.get('latency_ms_p95')
    o_lat = o_client.get('completion_latency_ms_p95')
    b_thr = b_client.get('throughput_rps')
    o_thr = o_client.get('throughput_rps')
    b_cpu = b_client.get('cpu_percent_avg')
    o_cpu = o_client.get('cpu_percent_avg')
    b_lock = b_client.get('sqlite_lock_wait_ms_p95')
    o_lock = o_client.get('sqlite_lock_wait_ms_p95')
    row = {
        'scenario': sid,
        'baseline_status': b_res.get('status'),
        'optimized_status': o_res.get('status'),
        'baseline_latency_p95_ms': b_lat,
        'optimized_latency_p95_ms': o_lat,
        'latency_delta_ms': (b_lat - o_lat) if b_lat is not None and o_lat is not None else None,
        'latency_delta_pct': ((b_lat - o_lat) / b_lat * 100) if b_lat and o_lat else None,
        'baseline_throughput_rps': b_thr,
        'optimized_throughput_rps': o_thr,
        'throughput_multiplier': (o_thr / b_thr) if b_thr and o_thr else None,
        'baseline_cpu_percent': b_cpu,
        'optimized_cpu_percent': o_cpu,
        'cpu_delta_pct': (o_cpu - b_cpu) if (b_cpu is not None and o_cpu is not None) else None,
        'baseline_lock_wait_ms_p95': b_lock,
        'optimized_lock_wait_ms_p95': o_lock,
        'lock_wait_delta_ms': (b_lock - o_lock) if b_lock is not None and o_lock is not None else None,
    }
    rows.append(row)

compare_json = RESULTS_DIR / 'compare_metrics.json'
compare_json.write_text(json.dumps(rows, indent=2))

# Build markdown report
lines = [
    '# Comparison Report',
    '',
    '| Scenario | Baseline Status | Optimized Status | Latency P95 (ms) Baseline | Latency P95 (ms) Optimized | Δ Latency (%) | Throughput x | CPU Δ (pct points) | Lock Wait Δ (ms) |',
    '|---|---|---|---|---|---|---|---|---|'
]
for r in rows:
    lines.append(
        f"| {r['scenario']} | {r['baseline_status']} | {r['optimized_status']} | "
        f"{r['baseline_latency_p95_ms']:.1f} | {r['optimized_latency_p95_ms']:.1f} | "
        f"{r['latency_delta_pct']:.1f}% | {r['throughput_multiplier']:.2f} | "
        f"{(r['cpu_delta_pct'] or 0):.1f} | {r['lock_wait_delta_ms'] or ''} |"
        if r['baseline_latency_p95_ms'] is not None and r['optimized_latency_p95_ms'] is not None else
        f"| {r['scenario']} | {r['baseline_status']} | {r['optimized_status']} | n/a | n/a | n/a | n/a | n/a | n/a |"
    )

lines.append('\n## Notes\n')
lines.append('- Latency deltas are computed as relative improvements (positive = faster).')
lines.append('- Throughput multiplier >1 indicates improvement.')
lines.append('- CPU Δ is optimized minus baseline average percent (negative indicates reduced CPU).')
lines.append('- Lock wait Δ is baseline minus optimized (positive indicates reduction).')

compare_md = ROOT / 'compare_report.md'
compare_md.write_text('\n'.join(lines))

print('Wrote compare_report.md and compare_metrics.json')
