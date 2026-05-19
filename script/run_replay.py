#!/usr/bin/env python3
"""Run deterministic policy replay and write a publishable report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_trace_runtime.replay import replay_records
from agent_trace_runtime.schema import iter_public_records, read_ndjson, write_json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--traces", default=str(ROOT / "data" / "synthetic_traces.ndjson"))
    parser.add_argument("--out", default=str(ROOT / "reports" / "demo_report.json"))
    args = parser.parse_args()

    records = list(iter_public_records(read_ndjson(args.traces)))
    report = replay_records(records)
    write_json(args.out, report)
    hero = report["hero"]
    print(
        "policy-model improvement: "
        f"{hero['avg_latency_improvement_pct']}% "
        f"({hero['baseline_avg_latency_ms']}ms -> {hero['optimized_avg_latency_ms']}ms)"
    )


if __name__ == "__main__":
    main()
