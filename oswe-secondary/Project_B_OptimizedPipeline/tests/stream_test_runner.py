import json
import requests
import time
import os

SCENARIOS_PATH = os.path.join(os.getcwd(), '..', 'shared', 'test_scenarios.json')

def generate_csv(size_bytes=5_000_000, rows=5000):
    fieldnames = ['id', 'value', 'nested']
    buf = []
    total = 0
    for i in range(rows):
        nested_json = json.dumps({'a': i, 'b': 'x'})
        row = f"{i},value_{i},{nested_json}\n"
        buf.append(row)
        total += len(row)
        if total >= size_bytes:
            break
    return 'id,value,nested\n' + ''.join(buf)


def run():
    with open(SCENARIOS_PATH, 'r') as f:
        scenarios = json.load(f)['scenarios']

    results = []
    for s in scenarios:
        url = 'http://localhost:50051/stream_ingest'
        csv_text = generate_csv(size_bytes=s['csv']['size_bytes'], rows=s['csv']['rows'])
        start = time.time()
        try:
            r = requests.post(url, data=csv_text, headers={'Content-Type': 'text/csv'}, timeout=120)
            end = time.time()
            results.append({'scenario': s['name'], 'status_code': r.status_code, 'text': r.json() if r.headers.get('Content-Type','').startswith('application/json') else r.text, 'latency_ms': (end-start)*1000})
        except Exception as e:
            end = time.time()
            results.append({'scenario': s['name'], 'status': 'error', 'error': str(e), 'latency_ms': (end-start)*1000})

    out = os.path.join(os.getcwd(), '..', 'results', 'python_stream_results.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2)

    print('Wrote', out)

if __name__ == '__main__':
    run()
