#!/usr/bin/env python3
"""Run a live public-content benchmark through the trace proxy.

This benchmark uses generated app/change prompts only. It is designed to
measure whether repeated stable prefixes produce better served-task latency
than unique prefixes on the same vLLM backend.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from pathlib import Path

import httpx

CLASSES = ["prefill-heavy", "decode-heavy", "cacheable-prefix", "tool-loop"]
POLICIES = ["naive", "prefix-aware-routing", "prompt-compaction", "max-token-prediction"]

APPS = [
    "repo-map",
    "issue-triage",
    "release-runner",
    "invoice-audit",
]

CHANGES = [
    "cache stable project instructions between turns",
    "predict maximum answer length before generation",
    "isolate long prefill requests from short edit requests",
    "strip repeated tool observations while preserving IDs and error lines",
    "reuse identical repository summaries across follow-up edits",
    "route requests with the same prefix to the same warm worker",
]

STABLE_CONTEXT = """
You are operating a public software-engineering agent benchmark. The app is
small, deterministic, and synthetic. The repository has a FastAPI backend, a
SQLite task store, a static dashboard, pytest tests, and a CLI runner. The
agent must make the smallest safe change, avoid unrelated refactors, preserve
existing behavior, and return a concise implementation plan with validation.
The important runtime detail is that this project description repeats across
many turns, while the requested change and final answer vary.
""".strip()


def load_tasks(path: str | None) -> list[dict[str, str]]:
    if not path:
        return [
            {"app_name": app, "requested_change": change, "app_description": "Generated public benchmark app."}
            for app in APPS
            for change in CHANGES
        ]
    rows = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            rows.append(
                {
                    "app_name": str(row.get("app_name") or "public-repo"),
                    "requested_change": str(row.get("requested_change") or "")[:1400],
                    "app_description": str(row.get("app_description") or "Public task."),
                }
            )
    return rows


def request_payload(
    model: str,
    app: str,
    app_description: str,
    change: str,
    mode: str,
    idx: int,
    max_tokens: int,
    context_repeat: int,
) -> dict:
    if mode == "shared-prefix":
        context = "\n".join([STABLE_CONTEXT] * context_repeat)
    else:
        context = "\n".join([STABLE_CONTEXT + f"\nUnique public fixture id: {idx}-{app}-{change}-{rep}." for rep in range(context_repeat)])

    prompt = f"""
App: {app}

App description:
{app_description}

Stable project context:
{context}

Requested change:
{change}

Task:
Classify this request as prefill-heavy, decode-heavy, cacheable-prefix, or tool-loop.
Then choose one serving policy: naive, prefix-aware-routing, prompt-compaction, or max-token-prediction.
Return exactly two terse lines:
class=<one class>
policy=<one policy>
/no_think
""".strip()
    return {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0.0,
    }


def summarize(rows: list[dict]) -> dict:
    by_mode: dict[str, list[dict]] = {}
    for row in rows:
        by_mode.setdefault(row["mode"], []).append(row)

    out = {}
    for mode, mode_rows in by_mode.items():
        latencies = [r["latency_ms"] for r in mode_rows]
        tokens = [r["completion_tokens"] for r in mode_rows]
        out[mode] = {
            "count": len(mode_rows),
            "avg_latency_ms": round(statistics.mean(latencies), 2),
            "p95_latency_ms": round(sorted(latencies)[max(0, int(len(latencies) * 0.95) - 1)], 2),
            "avg_completion_tokens": round(statistics.mean(tokens), 2),
            "avg_tokens_per_s": round(statistics.mean([r["tokens_per_s"] for r in mode_rows]), 2),
            "success_rate": round(sum(1 for r in mode_rows if r["task_success"]) / max(len(mode_rows), 1), 4),
        }
    if "unique-prefix" in out and "shared-prefix" in out:
        base = out["unique-prefix"]["avg_latency_ms"]
        opt = out["shared-prefix"]["avg_latency_ms"]
        out["shared_prefix_improvement_pct"] = round((base - opt) / base * 100, 2)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8081/v1/chat/completions")
    parser.add_argument("--model", default="Qwen/Qwen3-4B-AWQ")
    parser.add_argument("--out", default="reports/live_vllm_benchmark.json")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--max-tokens", type=int, default=32)
    parser.add_argument("--context-repeat", type=int, default=24)
    parser.add_argument("--tasks", default=None, help="Optional NDJSON task file with app_name/requested_change fields.")
    parser.add_argument("--limit", type=int, default=0, help="Optional task limit.")
    args = parser.parse_args()

    rows = []
    tasks = load_tasks(args.tasks)
    if args.limit:
        tasks = tasks[: args.limit]
    with httpx.Client(timeout=180) as client:
        # Prime shared prefix once so the measured shared-prefix pass tests a warm route.
        first = tasks[0]
        client.post(
            args.url,
            json=request_payload(
                args.model,
                first["app_name"],
                first["app_description"],
                first["requested_change"],
                "shared-prefix",
                -1,
                args.max_tokens,
                args.context_repeat,
            ),
        )

        idx = 0
        for mode in ["unique-prefix", "shared-prefix"]:
            for _ in range(args.rounds):
                for task in tasks:
                    payload = request_payload(
                        args.model,
                        task["app_name"],
                        task["app_description"],
                        task["requested_change"],
                        mode,
                        idx,
                        args.max_tokens,
                        args.context_repeat,
                    )
                    t0 = time.perf_counter()
                    response = client.post(args.url, json=payload)
                    elapsed_ms = (time.perf_counter() - t0) * 1000
                    response.raise_for_status()
                    body = response.json()
                    usage = body.get("usage", {})
                    completion_tokens = int(usage.get("completion_tokens") or 0)
                    content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
                    lowered = str(content).lower()
                    task_success = any(item in lowered for item in CLASSES) and any(
                        item in lowered for item in POLICIES
                    )
                    rows.append(
                        {
                            "idx": idx,
                            "mode": mode,
                            "app": task["app_name"],
                            "change": task["requested_change"][:220],
                            "latency_ms": round(elapsed_ms, 2),
                            "completion_tokens": completion_tokens,
                            "tokens_per_s": round(completion_tokens / max(elapsed_ms / 1000, 0.001), 2),
                            "task_success": task_success,
                            "trace_id": body.get("agent_trace_runtime", {}).get("trace_id"),
                        }
                    )
                    idx += 1

    report = {
        "title": "Live RTX 3090 vLLM Prefix Benchmark",
        "model": args.model,
        "raw_personal_data_used": False,
        "rows": rows,
        "summary": summarize(rows),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
