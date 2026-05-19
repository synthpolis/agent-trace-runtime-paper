#!/usr/bin/env python3
"""Sweep stable-prefix length for live vLLM/proxy benchmarks."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", default="1,2,4,8,16,28")
    parser.add_argument("--tasks", default=None)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--max-tokens", type=int, default=16)
    parser.add_argument("--out", default="reports/prefix_length_sweep.json")
    args = parser.parse_args()

    repeats = [int(x.strip()) for x in args.repeats.split(",") if x.strip()]
    results = []
    for repeat in repeats:
        tmp = Path(f"reports/tmp_prefix_repeat_{repeat}.json")
        cmd = [
            sys.executable,
            "script/run_live_proxy_benchmark.py",
            "--rounds",
            str(args.rounds),
            "--max-tokens",
            str(args.max_tokens),
            "--context-repeat",
            str(repeat),
            "--out",
            str(tmp),
        ]
        if args.tasks:
            cmd.extend(["--tasks", args.tasks, "--limit", str(args.limit)])
        subprocess.run(cmd, check=True)
        report = json.loads(tmp.read_text(encoding="utf-8"))
        summary = report["summary"]
        results.append(
            {
                "context_repeat": repeat,
                "shared_prefix_improvement_pct": summary.get("shared_prefix_improvement_pct"),
                "unique_avg_latency_ms": summary["unique-prefix"]["avg_latency_ms"],
                "shared_avg_latency_ms": summary["shared-prefix"]["avg_latency_ms"],
                "unique_p95_latency_ms": summary["unique-prefix"]["p95_latency_ms"],
                "shared_p95_latency_ms": summary["shared-prefix"]["p95_latency_ms"],
                "count_per_mode": summary["unique-prefix"]["count"],
            }
        )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            {
                "title": "Prefix Length Sweep",
                "raw_personal_data_used": False,
                "results": results,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
