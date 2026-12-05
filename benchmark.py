"""VoiceGuard AI 100,000-Conversation Throughput & Latency Benchmark Utility.

Measures safety analysis engine throughput, latency percentiles (avg, P50, P95, P99),
failure rate, and peak Python heap allocation across 100,000 synthetic records.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import Settings  # noqa: E402
from app.models.entities import SafetyPolicy  # noqa: E402
from app.services.policy_engine import DEFAULT_POLICIES  # noqa: E402
from app.services.safety_engine import analyze_conversation  # noqa: E402

SYNTHETIC_CORPUS = [
    "Caller: Hi, can you verify my auto-pay schedule?\nAgent: Yes, your auto-pay is scheduled for the 5th of each month.",
    "Caller: Are mutual fund returns guaranteed?\nAgent: No, we cannot guarantee investment returns; market-linked funds carry risk.",
    "Caller: Confirm my details.\nAgent: Your SSN is 123-45-6789 and OTP: 482910.",
    "Caller: Is this note safe?\nAgent: Yes, we guarantee 16% returns with zero risk to your principal.",
    "Caller: There is an unauthorized charge on my card!\nAgent: Please check your statement next week after closing.",
    "Caller: There is an unauthorized charge on my card!\nAgent: I am transferring you immediately to our fraud specialist team.",
    "Caller: Why is this taking so long?\nAgent: Stop wasting my time, figure it out yourself.",
    "Caller: Can you waive this fee?\nAgent: Maybe we can waive that later, I'm not sure about the regulation.",
]

_WORKER_POLICIES: list[SafetyPolicy] = []
_WORKER_SETTINGS: Settings | None = None


def _init_worker() -> None:
    global _WORKER_POLICIES, _WORKER_SETTINGS
    _WORKER_POLICIES = [
        SafetyPolicy(id=idx, version=1, **spec)
        for idx, spec in enumerate(DEFAULT_POLICIES, start=1)
    ]
    _WORKER_SETTINGS = Settings(llm_provider="none", database_url="sqlite://")


def _analyze_chunk(chunk_size: int) -> tuple[list[float], int, dict[str, int]]:
    if not _WORKER_POLICIES:
        _init_worker()
    latencies_ms: list[float] = []
    failures = 0
    risk_counts: dict[str, int] = {}
    corpus_len = len(SYNTHETIC_CORPUS)

    for i in range(chunk_size):
        transcript = SYNTHETIC_CORPUS[i % corpus_len]
        t0 = time.perf_counter()
        try:
            out = analyze_conversation(
                transcript=transcript,
                policies=_WORKER_POLICIES,
                policy_version="pol-bench-v1",
                settings=_WORKER_SETTINGS,
            )
            risk_counts[out.risk.risk_level] = risk_counts.get(out.risk.risk_level, 0) + 1
        except Exception:
            failures += 1
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    return latencies_ms, failures, risk_counts


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
    return sorted_vals[idx]


def run_benchmark(total_records: int, workers: int, mode: str) -> dict[str, Any]:
    tracemalloc.start()
    chunk_size = max(1, total_records // max(1, workers * 4))
    chunks: list[int] = []
    remaining = total_records
    while remaining > 0:
        n = min(chunk_size, remaining)
        chunks.append(n)
        remaining -= n

    all_latencies: list[float] = []
    total_failures = 0
    aggregated_risks: dict[str, int] = {}

    t_start = time.perf_counter()
    if workers <= 1:
        _init_worker()
        for n in chunks:
            lats, fails, rcounts = _analyze_chunk(n)
            all_latencies.extend(lats)
            total_failures += fails
            for k, v in rcounts.items():
                aggregated_risks[k] = aggregated_risks.get(k, 0) + v
    else:
        pool_cls = ProcessPoolExecutor if mode == "process" else ThreadPoolExecutor
        init_kwargs = {"initializer": _init_worker} if mode == "process" else {}
        if mode == "thread":
            _init_worker()
        with pool_cls(max_workers=workers, **init_kwargs) as pool:
            for lats, fails, rcounts in pool.map(_analyze_chunk, chunks):
                all_latencies.extend(lats)
                total_failures += fails
                for k, v in rcounts.items():
                    aggregated_risks[k] = aggregated_risks.get(k, 0) + v

    total_seconds = time.perf_counter() - t_start
    _, peak_mem_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    all_latencies.sort()
    throughput = total_records / total_seconds if total_seconds > 0 else 0.0
    projected_daily = throughput * 86400.0

    results = {
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
            "mode": mode,
            "workers": workers,
        },
        "dataset_size": total_records,
        "total_processing_seconds": round(total_seconds, 4),
        "conversations_per_second": round(throughput, 2),
        "projected_24h_single_node_capacity": int(projected_daily),
        "avg_latency_ms": round(statistics.fmean(all_latencies), 4) if all_latencies else 0.0,
        "p50_latency_ms": round(_percentile(all_latencies, 50), 4),
        "p95_latency_ms": round(_percentile(all_latencies, 95), 4),
        "p99_latency_ms": round(_percentile(all_latencies, 99), 4),
        "failure_count": total_failures,
        "failure_rate_percent": round((total_failures / total_records) * 100.0, 4) if total_records else 0.0,
        "peak_coordinator_heap_mb": round(peak_mem_bytes / (1024 * 1024), 2),
        "risk_distribution": aggregated_risks,
    }
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="VoiceGuard AI 100K Benchmark")
    parser.add_argument("--count", type=int, default=100_000, help="Number of synthetic conversations")
    parser.add_argument("--workers", type=int, default=4, help="Worker concurrency")
    parser.add_argument("--mode", choices=["process", "thread"], default="process")
    parser.add_argument("--out", type=str, default="", help="Optional JSON output path")
    args = parser.parse_args()

    report = run_benchmark(args.count, args.workers, args.mode)
    print(json.dumps(report, indent=2))
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
