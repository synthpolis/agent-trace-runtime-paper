"""Deterministic replay and report generation."""

from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any

from .policies import POLICIES, replay_policy


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    index = min(len(values) - 1, max(0, int(round((p / 100.0) * (len(values) - 1)))))
    return values[index]


def summarize(results: list[dict[str, Any]]) -> dict[str, Any]:
    by_policy: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result in results:
        by_policy[result["policy"]].append(result)

    summary: dict[str, Any] = {}
    for policy, rows in by_policy.items():
        latencies = [float(row["latency_ms"]) for row in rows]
        ttfts = [float(row["ttft_ms"]) for row in rows]
        costs = [float(row["cost_usd"]) for row in rows]
        summary[policy] = {
            "trace_count": len(rows),
            "avg_latency_ms": round(statistics.mean(latencies), 2),
            "p95_latency_ms": round(percentile(latencies, 95), 2),
            "avg_ttft_ms": round(statistics.mean(ttfts), 2),
            "p95_ttft_ms": round(percentile(ttfts, 95), 2),
            "cache_hit_rate": round(sum(1 for row in rows if row["cache_hit"]) / max(len(rows), 1), 4),
            "success_rate": round(sum(1 for row in rows if row["success"]) / max(len(rows), 1), 4),
            "cost_per_1k_tasks_usd": round(sum(costs) / max(len(rows), 1) * 1000, 4),
        }
    return summary


def replay_records(records: list[dict[str, Any]], policies: list[str] | None = None) -> dict[str, Any]:
    policies = policies or POLICIES
    all_results: list[dict[str, Any]] = []

    for policy in policies:
        seen_prefixes: set[str] = set()
        for idx, record in enumerate(records):
            result = replay_policy(record, policy, seen_prefixes)
            all_results.append(
                {
                    "trace_id": record.get("trace_id", f"trace-{idx:04d}"),
                    "workload": record.get("workload", "unknown"),
                    "app_name": record.get("app_name", "generated-app"),
                    "app_description": record.get("app_description", ""),
                    "requested_change": record.get("requested_change", ""),
                    "example_prompt": record.get("example_prompt", ""),
                    "public_generated_content": bool(record.get("public_generated_content", False)),
                    "public_dataset_content": bool(record.get("public_dataset_content", False)),
                    "policy": result.policy,
                    "latency_ms": result.latency_ms,
                    "ttft_ms": result.ttft_ms,
                    "cache_hit": result.cache_hit,
                    "success": result.success,
                    "cost_usd": result.cost_usd,
                    "notes": result.notes,
                    "raw_content_logged": False,
                }
            )

    summary = summarize(all_results)
    naive = summary.get("naive", {})
    best = summary.get("policy-model", {})
    baseline_latency = float(naive.get("avg_latency_ms", 0) or 0)
    optimized_latency = float(best.get("avg_latency_ms", 0) or 0)
    improvement = 0.0
    if baseline_latency:
        improvement = (baseline_latency - optimized_latency) / baseline_latency

    return {
        "title": "Agent Traces Are Not Chat",
        "subtitle": "Benchmark for runtime policy optimization on RTX 3090",
        "trace_count": len(records),
        "policies": policies,
        "summary": summary,
        "hero": {
            "baseline_policy": "naive",
            "optimized_policy": "policy-model",
            "avg_latency_improvement_pct": round(improvement * 100, 2),
            "baseline_avg_latency_ms": round(baseline_latency, 2),
            "optimized_avg_latency_ms": round(optimized_latency, 2),
        },
        "results": all_results,
        "privacy": {
            "raw_content_logged": False,
            "training_uses_raw_personal_data": False,
            "logged_fields": "hashes, counts, timings, workload labels, routing decisions",
        },
    }
