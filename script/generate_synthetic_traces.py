#!/usr/bin/env python3
"""Generate publishable synthetic agent traces.

No personal data is read. The output is structural metadata only.
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_trace_runtime.privacy import stable_hash
from agent_trace_runtime.schema import append_ndjson


WORKLOADS = [
    ("coding-edit", 0.32),
    ("test-debug", 0.24),
    ("repo-search", 0.18),
    ("research-synthesis", 0.16),
    ("long-context-review", 0.10),
]

APPS = [
    ("issue-triage", "A small GitHub issue triage app with labels, assignees, and SLA timers."),
    ("invoice-audit", "A CSV invoice auditor that flags duplicate vendors and suspicious totals."),
    ("repo-map", "A repository map generator that summarizes modules, tests, and owners."),
    ("paper-digest", "A research-paper digest tool that extracts claims, evidence, and open questions."),
    ("release-runner", "A release checklist runner for changelog, tests, migration notes, and deploy state."),
    ("support-router", "A support-ticket router with priority, product area, and escalation fields."),
]

CHANGES = [
    "Add a retry-safe background job and show failures in the dashboard.",
    "Reduce repeated context by caching stable project instructions between turns.",
    "Add a compact mode that preserves IDs, errors, and diffs while removing redundant prose.",
    "Route long-context analysis to an isolated queue so short edits do not wait behind prefill-heavy jobs.",
    "Predict the maximum answer length before generation and tighten the decode budget.",
    "Add a public export view that hides private content but keeps timing and routing evidence.",
]

PROMPTS = [
    "Inspect the app, identify the smallest safe change, edit the code, and explain the test you would run.",
    "Find the bottleneck in this workflow and propose a patch that reduces latency without changing behavior.",
    "Given the current trace, decide whether this request should reuse cache, compact context, or run normally.",
    "Implement the requested change and return a concise summary with files touched and validation status.",
    "Compare the baseline and optimized run, then explain why the policy improved or failed.",
]


def choose_workload(rng: random.Random) -> str:
    x = rng.random()
    total = 0.0
    for name, weight in WORKLOADS:
        total += weight
        if x <= total:
            return name
    return WORKLOADS[-1][0]


def synth_record(index: int, rng: random.Random) -> dict:
    workload = choose_workload(rng)
    app_name, app_description = rng.choice(APPS)
    change = rng.choice(CHANGES)
    prompt = rng.choice(PROMPTS)
    session = rng.randint(1, 72)
    prefix_hash = stable_hash(f"synthetic-session-{session}")
    tool_calls = {
        "coding-edit": rng.randint(1, 4),
        "test-debug": rng.randint(2, 6),
        "repo-search": rng.randint(3, 8),
        "research-synthesis": rng.randint(1, 5),
        "long-context-review": rng.randint(0, 3),
    }[workload]
    prompt_base = {
        "coding-edit": 1800,
        "test-debug": 2600,
        "repo-search": 1400,
        "research-synthesis": 5200,
        "long-context-review": 14500,
    }[workload]
    completion_base = {
        "coding-edit": 450,
        "test-debug": 380,
        "repo-search": 260,
        "research-synthesis": 800,
        "long-context-review": 650,
    }[workload]
    prompt_tokens = max(100, int(rng.gauss(prompt_base, prompt_base * 0.28)))
    completion_tokens = max(80, int(rng.gauss(completion_base, completion_base * 0.30)))
    ttft_ms = 90 + prompt_tokens * 0.17 + tool_calls * 60 + rng.randint(0, 220)
    latency_ms = ttft_ms + completion_tokens * rng.uniform(17.0, 23.0) + tool_calls * rng.uniform(160, 260)

    return {
        "trace_id": f"synthetic-{index:04d}",
        "timestamp": time.time() + index,
        "model": "Qwen/Qwen3-4B-AWQ",
        "workload": workload,
        "public_generated_content": True,
        "app_name": app_name,
        "app_description": app_description,
        "requested_change": change,
        "example_prompt": prompt,
        "message_count": rng.randint(2, 14),
        "tool_call_count": tool_calls,
        "tool_definition_count": rng.randint(3, 12),
        "prompt_tokens_est": prompt_tokens,
        "last_message_tokens_est": rng.randint(40, 900),
        "prefix_tokens_est": max(0, prompt_tokens - rng.randint(40, 900)),
        "completion_tokens": completion_tokens,
        "prompt_hash": stable_hash(f"synthetic-prompt-{index}-{workload}"),
        "prefix_hash": prefix_hash if rng.random() > 0.08 else "no-prefix",
        "last_message_hash": stable_hash(f"synthetic-last-message-{index}"),
        "latency_ms": round(latency_ms, 2),
        "ttft_ms": round(ttft_ms, 2),
        "tokens_per_s": round(completion_tokens / max(latency_ms / 1000.0, 0.001), 2),
        "success": rng.random() > 0.035,
        "has_secret_pattern": False,
        "raw_content_logged": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "data" / "synthetic_traces.ndjson"))
    parser.add_argument("--count", type=int, default=720)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()

    out = Path(args.out)
    if out.exists():
        out.unlink()
    rng = random.Random(args.seed)
    for idx in range(args.count):
        append_ndjson(out, synth_record(idx, rng))
    print(f"wrote {args.count} synthetic metadata-only traces to {out}")


if __name__ == "__main__":
    main()
