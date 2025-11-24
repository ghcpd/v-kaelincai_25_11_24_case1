import asyncio
import json
import os
import sys
import time
import subprocess
from pathlib import Path

import pytest
import httpx

ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / 'shared'
sys.path.append(str(SHARED))

from data_generators import generate_for_scenario  # noqa: E402

RESULTS_DIR = PROJECT_ROOT / 'results'
LOGS_DIR = PROJECT_ROOT / 'logs'
DATA_DIR = PROJECT_ROOT / 'data'

RESULTS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

SCENARIOS_PATH = ROOT / 'test_scenarios.json'
SCENARIOS = json.loads(SCENARIOS_PATH.read_text())

SERVER_PORT = int(os.getenv('OPT_PORT', '4000'))
SERVER_URL = f"http://127.0.0.1:{SERVER_PORT}"
GRPC_PORT = int(os.getenv('GRPC_PORT', '50051'))


def start_grpc_server():
    env = os.environ.copy()
    env['GRPC_PORT'] = str(GRPC_PORT)
    log_file = open(LOGS_DIR / 'grpc_server.log', 'w')
    return subprocess.Popen(
        ['python', 'src/pyserver/server.py'],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        text=True,
    )


def start_node_server():
    env = os.environ.copy()
    env['PORT'] = str(SERVER_PORT)
    env['GRPC_TARGET'] = f"127.0.0.1:{GRPC_PORT}"
    env['USE_MOCK_QUEUE'] = 'true'
    env['RUN_WORKER_INPROCESS'] = 'true'
    env['DATA_DIR'] = str(DATA_DIR)
    env['LOG_DIR'] = str(LOGS_DIR)
    log_file = open(LOGS_DIR / 'server.log', 'w')
    return subprocess.Popen(
        ['node', 'src/server.js'],
        cwd=str(PROJECT_ROOT),
        env=env,
        stdout=log_file,
        stderr=subprocess.STDOUT,
        text=True,
    )


def wait_for_http_ready(timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{SERVER_URL}/metrics", timeout=1.0)
            if r.status_code == 200:
                return True
        except Exception:
            time.sleep(0.5)
    return False


def wait_for_grpc_ready(timeout=15):
    # Crude check: wait for log file or port; here just sleep briefly
    time.sleep(2)
    return True


def stop_process(proc):
    if proc is None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


async def run_scenario(scenario):
    async with httpx.AsyncClient() as client:
        total_requests = max(1, int((scenario['requests_per_minute'] / 60.0) * scenario['duration_seconds']))
        headers = { 'Content-Type': scenario.get('payload_type', 'text/csv') }
        # Prepare payload
        csv_path = generate_for_scenario(scenario, base_dir=DATA_DIR, filename=f"{scenario['id']}.csv")
        payload = Path(csv_path).read_bytes()

        job_records = {}  # jobId -> {start_time, end_time}

        async def submit_one():
            start = time.perf_counter()
            resp = await client.post(f"{SERVER_URL}/ingest", content=payload, headers=headers, timeout=10.0)
            elapsed_ms = (time.perf_counter() - start) * 1000
            if resp.status_code >= 400:
                return None, elapsed_ms, resp.text
            jd = resp.json()['jobId']
            job_records[jd] = { 'start': time.perf_counter(), 'http_latency_ms': elapsed_ms }
            return jd, elapsed_ms, None

        # Submit concurrently according to scenario concurrency
        sem = asyncio.Semaphore(scenario['concurrency'])
        http_latencies = []
        errors = []

        async def submit_worker():
            async with sem:
                jobId, lat, err = await submit_one()
                if lat is not None:
                    http_latencies.append(lat)
                if err:
                    errors.append(err)

        submit_tasks = [asyncio.create_task(submit_worker()) for _ in range(total_requests)]
        submit_start = time.perf_counter()
        await asyncio.gather(*submit_tasks)
        submit_duration = time.perf_counter() - submit_start

        # Poll for completion
        async def poll_job(jobId):
            while True:
                resp = await client.get(f"{SERVER_URL}/job/{jobId}", timeout=10.0)
                if resp.status_code == 404:
                    await asyncio.sleep(0.5)
                    continue
                data = resp.json()
                if data.get('status') == 'completed':
                    job_records[jobId]['end'] = time.perf_counter()
                    job_records[jobId]['result'] = data.get('result', {})
                    return
                if data.get('status') == 'failed':
                    job_records[jobId]['end'] = time.perf_counter()
                    job_records[jobId]['error'] = data.get('error')
                    return
                await asyncio.sleep(0.5)

        poll_tasks = [asyncio.create_task(poll_job(jid)) for jid in job_records.keys()]
        poll_start = time.perf_counter()
        await asyncio.gather(*poll_tasks)
        poll_duration = time.perf_counter() - poll_start

        # Compute metrics
        completion_latencies = []
        grpc_latencies = []
        lock_waits = []
        cpu_percents = []
        for jd, rec in job_records.items():
            if 'end' in rec:
                completion_latencies.append((rec['end'] - rec['start']) * 1000)
            if rec.get('result'):
                if 'grpc_latency_ms' in rec['result']:
                    grpc_latencies.append(rec['result']['grpc_latency_ms'])
                if 'sqlite_lock_wait_ms' in rec['result']:
                    lock_waits.append(rec['result']['sqlite_lock_wait_ms'])
                if 'cpu_percent' in rec['result']:
                    cpu_percents.append(rec['result']['cpu_percent'])
        def percentile(data, p):
            if not data:
                return 0
            data = sorted(data)
            k = (len(data)-1) * p / 100.0
            f = int(k)
            c = min(f+1, len(data)-1)
            if f == c:
                return data[int(k)]
            return data[f] * (c-k) + data[c] * (k-f)

        client_metrics = {
            'http_latency_ms_p95': percentile(http_latencies, 95),
            'http_latency_ms_p50': percentile(http_latencies, 50),
            'completion_latency_ms_p95': percentile(completion_latencies, 95),
            'completion_latency_ms_p50': percentile(completion_latencies, 50),
            'throughput_rps': total_requests / submit_duration if submit_duration > 0 else 0,
            'grpc_latency_ms_p95': percentile(grpc_latencies, 95),
            'errors': errors,
        }
        if lock_waits:
            client_metrics['sqlite_lock_wait_ms_p95'] = percentile(lock_waits, 95)
        if cpu_percents:
            client_metrics['cpu_percent_avg'] = sum(cpu_percents)/len(cpu_percents)
        # Server metrics
        server_metrics = (await client.get(f"{SERVER_URL}/metrics", timeout=5.0)).json()
        return client_metrics, server_metrics


@pytest.mark.asyncio
async def test_run_scenarios():
    grpc_proc = start_grpc_server()
    node_proc = start_node_server()
    assert wait_for_grpc_ready(), "gRPC server not ready"
    assert wait_for_http_ready(), "HTTP server not ready"

    combined_results = {}
    for scenario in SCENARIOS:
        client_metrics, server_metrics = await run_scenario(scenario)
        expectations = scenario['optimized_expectations']
        status = 'pass'
        if client_metrics['completion_latency_ms_p95'] > expectations['latency_ms_p95_max']:
            status = 'fail'
        if client_metrics['throughput_rps'] < expectations['throughput_rps_min']:
            status = 'fail'
        scenario_result = {
            'client': client_metrics,
            'server': server_metrics,
            'status': status,
            'expected': expectations,
        }
        sid = scenario['id']
        (RESULTS_DIR / f"optimized_results_{sid}.json").write_text(json.dumps(scenario_result, indent=2))
        combined_results[sid] = scenario_result

    (RESULTS_DIR / "optimized_metrics.json").write_text(json.dumps(combined_results, indent=2))
    lines = ["# Optimized Summary", "", "| Scenario | Status | P95 Completion Latency (ms) | Throughput (rps) |", "|---|---|---|---|"]
    for sid, r in combined_results.items():
        lines.append(f"| {sid} | {r['status']} | {r['client']['completion_latency_ms_p95']:.1f} | {r['client']['throughput_rps']:.2f} |")
    (RESULTS_DIR / "optimized_summary.md").write_text("\n".join(lines))

    # Shutdown
    try:
        httpx.post(f"{SERVER_URL}/shutdown", timeout=2.0)
    except Exception:
        pass
    stop_process(node_proc)
    stop_process(grpc_proc)
