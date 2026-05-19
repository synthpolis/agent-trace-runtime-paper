#!/usr/bin/env python3
"""Optional public-data ingestion for agent traces.

This script is intentionally opt-in. It never touches local private folders.
It can sample public Hugging Face datasets such as:
- nvidia/SWE-Hero-openhands-trajectories
- SWE-bench/SWE-bench_Verified

The default output is a prompt/app/change task file, not private telemetry.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_trace_runtime.privacy import approx_token_count, stable_hash
from agent_trace_runtime.schema import append_ndjson


def require_datasets():
    try:
        from datasets import load_dataset
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise SystemExit("Install optional dependency first: python3 -m pip install datasets") from exc
    return load_dataset


def text_of(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=True, default=str)


def ingest_swe_bench(dataset: str, split: str, limit: int, out: Path) -> None:
    load_dataset = require_datasets()
    rows = load_dataset(dataset, split=split, streaming=True)
    if out.exists():
        out.unlink()
    count = 0
    for row in rows:
        repo = text_of(row.get("repo"))
        problem = text_of(row.get("problem_statement") or row.get("issue"))
        patch = text_of(row.get("patch"))
        record = {
            "source": dataset,
            "public_generated_content": False,
            "public_dataset_content": True,
            "app_name": repo or "public-repo",
            "app_description": f"Public GitHub repository task from {dataset}.",
            "requested_change": problem[:1200],
            "example_prompt": "Resolve the public GitHub issue, edit the repository, and validate the patch.",
            "prompt_tokens_est": approx_token_count(problem),
            "completion_tokens": approx_token_count(patch) if patch else 400,
            "prefix_hash": stable_hash(repo),
            "prompt_hash": stable_hash(problem),
            "raw_content_logged": False,
        }
        append_ndjson(out, record)
        count += 1
        if count >= limit:
            break
    print(f"wrote {count} public tasks to {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="SWE-bench/SWE-bench_Verified")
    parser.add_argument("--split", default="test")
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--out", default=str(ROOT / "data" / "public_agent_tasks.ndjson"))
    args = parser.parse_args()
    ingest_swe_bench(args.dataset, args.split, args.limit, Path(args.out))


if __name__ == "__main__":
    main()
