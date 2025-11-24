import asyncio
import time
import statistics
from typing import List, Dict, Any

import httpx


def percentile(data: List[float], pct: float) -> float:
    if not data:
        return 0.0
    k = (len(data)-1) * pct / 100.0
    f = int(k)
    c = min(f + 1, len(data) - 1)
    if f == c:
        return data[int(k)]
    d0 = data[f] * (c - k)
    d1 = data[c] * (k - f)
    return d0 + d1


async def _worker(name: str, client: httpx.AsyncClient, url: str, payload: bytes, headers: Dict[str, str], requests: int, latencies: List[float], errors: List[str], response_handler=None):
    for _ in range(requests):
        start = time.perf_counter()
        try:
            resp = await client.post(url, content=payload, headers=headers, timeout=30.0)
            elapsed_ms = (time.perf_counter() - start) * 1000
            latencies.append(elapsed_ms)
            if resp.status_code >= 400:
                errors.append(f"HTTP {resp.status_code}: {resp.text[:200]}")
            if response_handler:
                try:
                    response_handler(resp)
                except Exception:
                    pass
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start) * 1000
            latencies.append(elapsed_ms)
            errors.append(str(e))


async def run_http_load(url: str, payload: bytes, headers: Dict[str, str], total_requests: int, concurrency: int, response_handler=None) -> Dict[str, Any]:
    latencies: List[float] = []
    errors: List[str] = []
    per_worker = total_requests // concurrency
    tasks = []
    async with httpx.AsyncClient() as client:
        for i in range(concurrency):
            tasks.append(asyncio.create_task(_worker(f"w{i}", client, url, payload, headers, per_worker, latencies, errors, response_handler=response_handler)))
        # distribute any remainder to first worker
        remainder = total_requests - per_worker * concurrency
        if remainder > 0:
            tasks.append(asyncio.create_task(_worker("w_extra", client, url, payload, headers, remainder, latencies, errors, response_handler=response_handler)))
        start_time = time.perf_counter()
        await asyncio.gather(*tasks)
        total_time = time.perf_counter() - start_time
    latencies_sorted = sorted(latencies)
    throughput = total_requests / total_time if total_time > 0 else 0
    result = {
        "requests": total_requests,
        "concurrency": concurrency,
        "duration_s": total_time,
        "throughput_rps": throughput,
        "latency_ms_p50": percentile(latencies_sorted, 50),
        "latency_ms_p95": percentile(latencies_sorted, 95),
        "latency_ms_avg": statistics.mean(latencies_sorted) if latencies_sorted else 0,
        "errors": errors,
    }
    return result
