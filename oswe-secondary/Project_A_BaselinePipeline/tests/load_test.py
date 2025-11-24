import argparse
import json
import os
import time
import psutil
import requests
import random
import string
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed


# Loads scenarios from JSON and runs them against baseline Node server

def generate_csv(size_bytes=5_000_000, rows=5000):
    # Generate CSV close to size_bytes using rows and 3 columns
    # We'll attempt to create roughly size_bytes length
    fieldnames = ['id', 'value', 'nested']
    row_template = ','.join(['{}', '{}', '{}'])

    buf = []
    total = 0
    for i in range(rows):
        nested_json = json.dumps({'a': random.randint(0, 1000), 'b': random.choice(['x', 'y'])})
        row = f"{i},\"value_{i}\",\"{nested_json}\"\n"
        buf.append(row)
        total += len(row)
        if total >= size_bytes:
            break
    csv_text = 'id,value,nested\n' + ''.join(buf)
    return csv_text


def run_single_request(url, csv_text, timeout=60):
    start = time.time()
    try:
        r = requests.post(url, data=csv_text, headers={'Content-Type': 'text/csv'}, timeout=timeout)
    except Exception as e:
        return {'status': 'error', 'error': str(e), 'latency_ms': None}
    end = time.time()
    payload = {'status_code': r.status_code, 'text': r.text, 'latency_ms': (end - start) * 1000}
    try:
        json_body = r.json()
        payload['python_output'] = json_body.get('python_output') or json_body
    except Exception:
        pass
    return payload


def scenario_post(url, scenario, out_dir):
    name = scenario.get('name')
    print('Running scenario', name)
    csv_cfg = scenario.get('csv', {})
    size_bytes = csv_cfg.get('size_bytes', 5_000_000)
    rows = csv_cfg.get('rows', 5000)
    concurrency = scenario.get('concurrency', 5)
    requests_count = scenario.get('requests', 10)
    generated = generate_csv(size_bytes=size_bytes, rows=rows)
    # handle malformed or mixed-type cases
    if scenario.get('malformed'):
        # Remove header or corrupt a chunk
        generated = generated.replace('id,value,nested\n', 'id,value')
    if scenario.get('mixed_type'):
        # Insert a binary field in the payload to simulate non-text content
        generated = generated.replace('value_10', 'value_10\x00\x01')

    results = []
    cpu_samples = []
    process = psutil.Process()

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = []
        start_time = time.time()
        for _ in range(requests_count):
            futures.append(pool.submit(run_single_request, url, generated))
        for f in as_completed(futures):
            r = f.result()
            results.append(r)
            cpu_samples.append(psutil.cpu_percent(interval=0.01))
        end_time = time.time()

    latencies = [r['latency_ms'] for r in results if r.get('latency_ms')]
    p50 = sorted(latencies)[int(0.5*len(latencies))] if latencies else None
    p95 = sorted(latencies)[int(0.95*len(latencies))] if latencies else None
    throughput_rps = len(latencies) / (end_time - start_time)
    cpu_util = sum(cpu_samples)/len(cpu_samples) if cpu_samples else 0

    scenario_result = {
        'name': name,
        'requests_sent': requests_count,
        'concurrency': concurrency,
        'p50_ms': p50,
        'p95_ms': p95,
        'throughput_rps': throughput_rps,
        'cpu_percent': cpu_util,
        'results': results,
    }
    return scenario_result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', required=True)
    parser.add_argument('--scenarios', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--log', required=True)
    args = parser.parse_args()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    os.makedirs(os.path.dirname(args.log), exist_ok=True)

    with open(args.scenarios, 'r') as f:
        scenarios = json.load(f)

    results = []
    for scenario in scenarios['scenarios']:
        res = scenario_post(args.url, scenario, os.path.dirname(args.out))
        results.append(res)

    aggregated = {'timestamp': time.time(), 'results': results}
    with open(args.out, 'w') as f:
        json.dump(aggregated, f, indent=2)

    with open(args.log, 'w') as f:
        f.write(json.dumps(aggregated, indent=2))

    print('Saved results to', args.out)


if __name__ == '__main__':
    main()
