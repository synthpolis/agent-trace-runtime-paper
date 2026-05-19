#!/usr/bin/env python3
"""Extract public trace-shape statistics from OpenHands/SWE-Hero trajectories."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path


def approx_tokens(text: str) -> int:
    return max(1, int(len(text or "") / 3.8))


def p95(values: list[float]) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    return values[max(0, min(len(values) - 1, int(len(values) * 0.95) - 1))]


def classify_message(item: dict) -> str:
    role = str(item.get("role") or item.get("source") or item.get("type") or "unknown").lower()
    content = str(item.get("content") or "")
    if "tool" in role or "observation" in role:
        return "tool-observation"
    if "assistant" in role:
        return "assistant"
    if "user" in role:
        return "user"
    if "execute" in content.lower() or "bash" in content.lower() or "command" in content.lower():
        return "tool-action"
    return role


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="nvidia/SWE-Hero-openhands-trajectories")
    parser.add_argument("--split", default="train")
    parser.add_argument("--limit", type=int, default=120)
    parser.add_argument("--out", default="reports/openhands_trace_shapes.json")
    args = parser.parse_args()

    from datasets import load_dataset

    ds = load_dataset(args.dataset, split=args.split, streaming=True)
    rows = []
    role_counter = Counter()
    repo_counter = Counter()

    for idx, row in enumerate(ds):
        trajectory = row.get("trajectory") or []
        if not isinstance(trajectory, list):
            continue
        token_counts = []
        role_counts = Counter()
        for item in trajectory:
            if not isinstance(item, dict):
                continue
            role = classify_message(item)
            role_counts[role] += 1
            role_counter[role] += 1
            token_counts.append(approx_tokens(str(item.get("content") or "")))
        patch_tokens = approx_tokens(str(row.get("model_patch") or ""))
        repo = str(row.get("repo") or "unknown")
        repo_counter[repo] += 1
        total_tokens = sum(token_counts)
        max_turn_tokens = max(token_counts or [0])
        rows.append(
            {
                "instance_id": row.get("instance_id"),
                "repo": repo,
                "trajectory_id": row.get("trajectory_id"),
                "turn_count": len(trajectory),
                "estimated_trajectory_tokens": total_tokens,
                "max_turn_tokens": max_turn_tokens,
                "assistant_turns": role_counts.get("assistant", 0),
                "tool_observation_turns": role_counts.get("tool-observation", 0),
                "tool_action_turns": role_counts.get("tool-action", 0),
                "patch_tokens": patch_tokens,
                "prefill_heavy_score": round(total_tokens / max(patch_tokens, 1), 2),
            }
        )
        if len(rows) >= args.limit:
            break

    turn_counts = [r["turn_count"] for r in rows]
    traj_tokens = [r["estimated_trajectory_tokens"] for r in rows]
    prefill_scores = [r["prefill_heavy_score"] for r in rows]
    report = {
        "dataset": args.dataset,
        "sample_count": len(rows),
        "summary": {
            "avg_turn_count": round(statistics.mean(turn_counts), 2),
            "p95_turn_count": p95(turn_counts),
            "avg_trajectory_tokens_est": round(statistics.mean(traj_tokens), 2),
            "p95_trajectory_tokens_est": p95(traj_tokens),
            "avg_prefill_heavy_score": round(statistics.mean(prefill_scores), 2),
            "p95_prefill_heavy_score": p95(prefill_scores),
            "role_counts": dict(role_counter),
            "top_repos": repo_counter.most_common(10),
        },
        "rows": rows,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
