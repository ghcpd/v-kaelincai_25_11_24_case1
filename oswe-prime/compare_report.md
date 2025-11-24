# Compare Report

{
  "baseline": {
    "requests": 50,
    "ok": 0,
    "p50_latency_ms": 922.5248098373413,
    "p95_latency_ms": 1795.680284500122,
    "throughput_rps": 0.9937773904848907,
    "cpu_avg_percent": 0.0,
    "node_event_loop_lag_samples_ms": [
      502,
      553,
      553,
      553,
      553
    ]
  },
  "optimized": {
    "requests": 50,
    "ok": 0,
    "p50_latency_ms": null,
    "p95_latency_ms": null,
    "throughput_rps": 0,
    "cpu_avg_percent": 0.0,
    "node_event_loop_lag_samples_ms": [
      19,
      19,
      19,
      19,
      19
    ]
  },
  "p50_delta_ms": 922.5248098373413,
  "p95_delta_ms": 1795.680284500122,
  "throughput_multiplier": 0.0,
  "cpu_change_percent": 0,
  "sqlite_lock_waits_delta": 0
}