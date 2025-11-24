import json
import sys

if __name__ == '__main__':
    infile = sys.argv[1]
    with open(infile) as f:
        data = json.load(f)
    lines = []
    lines.append('# Baseline Summary')
    for r in data['results']:
        lines.append(f"## {r['name']}")
        lines.append(f"- P50: {r.get('p50_ms')} ms")
        lines.append(f"- P95: {r.get('p95_ms')} ms")
        lines.append(f"- Throughput: {r.get('throughput_rps')} rps")
        lines.append(f"- CPU: {r.get('cpu_percent')} %")
        # attempt to find lock wait stats
        lock_waits = None
        for rr in r.get('results', []):
            try:
                js = json.loads(rr.get('text') or '{}')
                if isinstance(js, dict):
                    if 'lock_wait_ms' in js:
                        lock_waits = js['lock_wait_ms']
            except Exception:
                pass
        lines.append(f"- Lock wait (ms, sample): {lock_waits}")
    with open('../results/baseline_summary.md', 'w') as out:
        out.write('\n'.join(lines))
    print('Generated baseline_summary.md')
