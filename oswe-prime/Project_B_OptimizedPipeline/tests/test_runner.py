import os
import sys
import time
import json
import random
import string
import asyncio
import httpx
import psutil
from statistics import median

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRE_URL = os.environ.get('OPTIMIZED_URL', 'http://127.0.0.1:3002/preflight')
JOBS_URL = os.environ.get('OPTIMIZED_JOBS', 'http://127.0.0.1:3002/jobs')

# Generate random CSV content of approx. size_in_mb

def gen_csv(path, rows=2000, scenario=None):
    with open(path, 'w', encoding='utf-8') as f:
        f.write('id,timestamp,value,dimensions\n')
        for i in range(rows):
            idv = ''.join(random.choices(string.ascii_lowercase + string.digits, k=16))
            ts = int(time.time())
            val = random.random() * 100
            if scenario == 'mixed_type_payload' and random.random() < 0.05:
                val = 'not_a_number'
            dims = '{"a": %d, "b": "%s"}' % (random.randint(0,100), ''.join(random.choices('abcde', k=3)))
            f.write(f'{idv},{ts},{val},{dims}\n')
        if scenario == 'malformed_csv':
            f.write('badlinewithoutcommas\n')
            f.write('id,timestamp,value,dimensions\n"unterminated\n')

async def queue_file(client, file_path):
    start = time.time()
    files = {'file': open(file_path, 'rb')}
    resp = await client.post(PRE_URL, files=files, timeout=60.0)
    latency = (time.time() - start) * 1000
    if resp.status_code == 200:
        data = resp.json()
        job_id = data.get('jobId')
        # poll jobs for job completion
        dur_start = time.time()
        while True:
            r = await client.get(JOBS_URL)
            if r.status_code == 200:
                jobs = r.json()
                found = next((j for j in jobs if j['id']==job_id), None)
                if found and found.get('status')=='done':
                    total_latency = (time.time() - start)*1000
                    # attach any response data
                    return resp.status_code, latency, total_latency
            if time.time() - dur_start > 60:
                return 500, latency, -1
            await asyncio.sleep(0.2)
    return resp.status_code, latency, -1

async def run_scenario(requests=10, concurrency=2, file_path='tmp.csv'):
    async with httpx.AsyncClient() as client:
        sem = asyncio.Semaphore(concurrency)
        results = []
        async def task(i):
            async with sem:
                return await queue_file(client, file_path)
        tasks = [asyncio.create_task(task(i)) for i in range(requests)]
        for t in tasks:
            try:
                status, preflight_latency, total_latency = await t
                results.append((status, preflight_latency, total_latency))
            except Exception as e:
                results.append((500, -1, -1))
        return results


def compute_metrics(results, cpu_usage_samples=[]):
    pre_lat = [r[1] for r in results if r[1] > 0]
    total_lat = [r[2] for r in results if r[2] > 0]
    statuses = [r[0] for r in results]
    ok = sum(1 for s in statuses if 200 <= s < 300)
    p50 = median(total_lat) if total_lat else None
    sortedl = sorted(total_lat)
    p95 = sortedl[int(len(sortedl)*0.95)-1] if len(sortedl) else None
    throughput = len(results) / (sum(total_lat)/1000) if total_lat and sum(total_lat)>0 else 0
    return {
        'requests': len(results),
        'ok': ok,
        'p50_latency_ms': p50,
        'p95_latency_ms': p95,
        'throughput_rps': throughput,
        'cpu_avg_percent': sum(cpu_usage_samples)/len(cpu_usage_samples) if cpu_usage_samples else 0
    }

async def main():
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'logs'), exist_ok=True)
    scenario = os.environ.get('SCENARIO', 'normal_load')
    scenarios = json.load(open(os.path.join(ROOT, '..', 'shared_artifacts', 'test_scenarios.json')))
    cfg = next((s for s in scenarios if s['id'] == scenario), scenarios[0])
    csv_path = os.path.join(ROOT, 'tmp.csv')
    rows = int((cfg.get('csv_size_mb', 1) * 1024 * 1024) / 1000) if cfg.get('csv_size_mb',0)>0 else 100
    gen_csv(csv_path, rows=rows, scenario=cfg['id'])
    proc = psutil.Process()
    cpu_samples = []
    async def sampler():
        for _ in range(10):
            cpu_samples.append(proc.cpu_percent(interval=0.5))
            await asyncio.sleep(0.1)
    samp_task = asyncio.create_task(sampler())
    async def sample_event_loop():
        evlags = []
        async with httpx.AsyncClient() as client:
            for _ in range(5):
                try:
                    r = await client.get(os.environ.get('OPTIMIZED_HEALTH','http://127.0.0.1:3002/health'))
                    if r.status_code == 200:
                        j = r.json()
                        evlags.append(j.get('event_loop_lag_ms',0))
                except Exception:
                    evlags.append(None)
                await asyncio.sleep(0.2)
        return evlags
    ev_task = asyncio.create_task(sample_event_loop())
    results = await run_scenario(requests=cfg.get('requests', 10), concurrency=cfg.get('concurrency',2), file_path=csv_path)
    await samp_task
    evlags = await ev_task
    metrics = compute_metrics(results, cpu_samples)
    metrics['node_event_loop_lag_samples_ms'] = evlags
    metrics_path = os.path.join(ROOT, 'results', 'optimized_metrics.json')
    with open(metrics_path, 'w') as f:
        json.dump(metrics, f, indent=2)
    summary_path = os.path.join(ROOT, 'results', 'optimized_summary.md')
    with open(summary_path, 'w') as s:
        s.write('# Optimized Summary\n')
        s.write('Metrics:\n')
        s.write('```json\n')
        s.write(json.dumps(metrics, indent=2))
        s.write('\n```\n')
    with open(os.path.join(ROOT, 'logs', 'log_post.txt'), 'w') as lf:
        lf.write(json.dumps(metrics))
    print('Metrics written to', metrics_path)

if __name__ == '__main__':
    asyncio.run(main())
