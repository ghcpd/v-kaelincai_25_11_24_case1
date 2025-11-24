import json
import sys

if __name__ == '__main__':
    infile = sys.argv[1]
    with open(infile) as f:
        data = json.load(f)
    lines = []
    lines.append('# Optimized Summary')
    for r in data['results']:
        lines.append(f"## {r['name']}")
        lines.append(f"- P50 (accept): {r.get('p50_accept_ms')} ms")
        lines.append(f"- P95 (accept): {r.get('p95_accept_ms')} ms")
        lines.append(f"- Throughput: {r.get('throughput_rps')} rps")
        lines.append(f"- CPU: {r.get('cpu_percent')} %")
        lines.append(f"- Rows processed: {r.get('rows_processed')} \n")
    with open('../results/optimized_summary.md', 'w') as out:
        out.write('\n'.join(lines))
    print('Generated optimized_summary.md')
