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
from load_utils import run_http_load  # noqa: E402

RESULTS_DIR = PROJECT_ROOT / 'results'
LOGS_DIR = PROJECT_ROOT / 'logs'
DATA_DIR = PROJECT_ROOT / 'data'

RESULTS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)

SCENARIOS_PATH = ROOT / 'test_scenarios.json'
SCENARIOS = json.loads(SCENARIOS_PATH.read_text())

SERVER_PORT = int(os.getenv('BASELINE_PORT', '3001'))
SERVER_URL = f"http://127.0.0.1:{SERVER_PORT}"


def start_server():
    env = os.environ.copy()
    env['PORT'] = str(SERVER_PORT)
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


def wait_for_server(timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{SERVER_URL}/metrics", timeout=1.0)
            if r.status_code == 200:
                return True
        except Exception:
            time.sleep(0.5)
    return False


def stop_server():
    try:
        httpx.post(f"{SERVER_URL}/shutdown", timeout=2.0)
    except Exception:
        pass


@pytest.mark.asyncio
async def test_run_scenarios():
    proc = start_server()
    assert wait_for_server(), "Server did not start in time"
    combined_results = {}
    for scenario in SCENARIOS:
        sid = scenario['id']
        csv_path = generate_for_scenario(scenario, base_dir=DATA_DIR, filename=f"{sid}.csv")
        payload = Path(csv_path).read_bytes()
        total_requests = max(1, int((scenario['requests_per_minute'] / 60.0) * scenario['duration_seconds']))
        headers = { 'Content-Type': scenario.get('payload_type', 'text/csv') }
        # Run load
        lock_waits = []
        cpu_percents = []
        def response_handler(resp):
            try:
                data = resp.json()
                if 'sqlite_lock_wait_ms' in data:
                    lock_waits.append(data['sqlite_lock_wait_ms'])
                if 'cpu_percent' in data:
                    cpu_percents.append(data['cpu_percent'])
            except Exception:
                pass

        client_metrics = await run_http_load(
            url=f"{SERVER_URL}/ingest",
            payload=payload,
            headers=headers,
            total_requests=total_requests,
            concurrency=scenario['concurrency'],
            response_handler=response_handler
        )
        # Fetch server metrics
        server_metrics = httpx.get(f"{SERVER_URL}/metrics", timeout=5.0).json()
        # Evaluate expectations
        expectations = scenario['baseline_expectations']
        status = 'pass'
        if client_metrics['latency_ms_p95'] > expectations['latency_ms_p95_max']:
            status = 'fail'
        if client_metrics['throughput_rps'] < expectations['throughput_rps_min']:
            status = 'fail'
        if server_metrics.get('event_loop_lag_ms_p95', 0) > expectations.get('sqlite_lock_ms_max', 1e9):
            # reuse sqlite_lock_ms_max as a guard for lag; not ideal but baseline
            status = 'warn' if status == 'pass' else status
        scenario_result = {
            'client': client_metrics,
            'server': server_metrics,
            'status': status,
            'expected': expectations
        }
        if lock_waits:
            scenario_result['client']['sqlite_lock_wait_ms_p95'] = sorted(lock_waits)[int(0.95 * (len(lock_waits)-1))]
        if cpu_percents:
            scenario_result['client']['cpu_percent_avg'] = sum(cpu_percents)/len(cpu_percents)
        # Save per-scenario results
        (RESULTS_DIR / f"baseline_results_{sid}.json").write_text(json.dumps(scenario_result, indent=2))
        combined_results[sid] = scenario_result
    # Write aggregated metrics
    (RESULTS_DIR / "baseline_metrics.json").write_text(json.dumps(combined_results, indent=2))
    # Summary markdown
    lines = ["# Baseline Summary", "", "| Scenario | Status | P95 Latency (ms) | Throughput (rps) |", "|---|---|---|---|"]
    for sid, r in combined_results.items():
        lines.append(f"| {sid} | {r['status']} | {r['client']['latency_ms_p95']:.1f} | {r['client']['throughput_rps']:.2f} |")
    (RESULTS_DIR / "baseline_summary.md").write_text("\n".join(lines))
    stop_server()
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
