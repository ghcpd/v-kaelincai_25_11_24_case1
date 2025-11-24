import argparse
import json
import os
import time
import psutil
import requests
import random
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed

import random, json


def generate_csv(size_bytes=5_000_000, rows=5000):
    fieldnames = ['id', 'value', 'nested']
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
    return {'status_code': r.status_code, 'text': r.text, 'latency_ms': (end - start) * 1000}


def wait_for_rows(db_path, target_rows, timeout=60):
    start = time.time()
    conn = sqlite3.connect(db_path, timeout=5)
    cur = conn.cursor()
    while True:
        cur.execute('SELECT COUNT(1) FROM rows')
        count = cur.fetchone()[0]
        if count >= target_rows:
            break
        if time.time() - start > timeout:
            break
        time.sleep(0.1)
    conn.close()
    return count


def scenario_post(url, scenario, out_dir):
    name = scenario.get('name')
    print('Running scenario', name)
    csv_cfg = scenario.get('csv', {})
    size_bytes = csv_cfg.get('size_bytes', 5_000_000)
    rows = csv_cfg.get('rows', 5000)
    concurrency = scenario.get('concurrency', 5)
    requests_count = scenario.get('requests', 10)
    generated = generate_csv(size_bytes=size_bytes, rows=rows)
    if scenario.get('malformed'):
        # remove header
        generated = generated.replace('id,value,nested\n', 'badheader')
    if scenario.get('mixed_type'):
        # inject some binary bytes in payload to simulate non-text
        generated = generated.replace('value_10', 'value_10\x00\x01')
    if scenario.get('nested_transform'):
        # make several nested json fields compressed into one field
        generated = generated.replace('nested', 'nested_subfield')

    results = []
    cpu_samples = []

    # baseline start count
    db_path = os.path.join(os.getcwd(), '..', 'optimized_ingest.db')
    conn = sqlite3.connect(db_path, timeout=5)
    cur = conn.cursor()
    cur.execute('CREATE TABLE IF NOT EXISTS rows(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT)')
    conn.commit()
    cur.execute('SELECT COUNT(1) FROM rows')
    start_count = cur.fetchone()[0]
    conn.close()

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

    # target rows to expect
    expected_rows = rows * requests_count + start_count
    processed_rows = wait_for_rows(db_path, expected_rows, timeout=600)

    scenario_result = {
        'name': name,
        'requests_sent': requests_count,
        'concurrency': concurrency,
        'p50_accept_ms': p50,
        'p95_accept_ms': p95,
        'throughput_rps': throughput_rps,
        'cpu_percent': cpu_util,
        'rows_processed': processed_rows,
        'expected_rows': expected_rows,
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
