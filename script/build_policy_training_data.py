#!/usr/bin/env python3
"""Build public-only SFT rows for the runtime policy model.

This does not fine-tune the model. It creates auditable training rows from
generated/public traces and replay labels.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def choose_label(row: dict) -> str:
    prompt_tokens = int(row.get("prompt_tokens_est") or 0)
    completion_tokens = int(row.get("completion_tokens") or 0)
    tool_calls = int(row.get("tool_call_count") or row.get("tool_definition_count") or 0)
    prefix_hash = str(row.get("prefix_hash") or "no-prefix")
    if prompt_tokens > 9000:
        return "prompt-compaction"
    if tool_calls >= 5 or completion_tokens > max(prompt_tokens, 1):
        return "max-token-prediction"
    if prefix_hash != "no-prefix" and prompt_tokens > 1500:
        return "prefix-aware-routing"
    if prompt_tokens > 5000:
        return "prompt-compaction"
    if completion_tokens > prompt_tokens:
        return "max-token-prediction"
    return "naive"


def make_prompt(row: dict) -> str:
    public_context = ""
    if row.get("app_name") or row.get("requested_change"):
        public_context = f"""
App: {row.get('app_name', 'public-app')}
Change: {row.get('requested_change', '')[:800]}
""".strip()

    return f"""
You are a runtime policy classifier for an agentic LLM serving system.
Choose one policy: naive, prefix-aware-routing, prompt-compaction, max-token-prediction.

Public task context:
{public_context}

Trace metadata:
- prompt_tokens_est: {row.get('prompt_tokens_est', 0)}
- completion_tokens: {row.get('completion_tokens', 0)}
- tool_call_count: {row.get('tool_call_count', row.get('tool_definition_count', 0))}
- prefix_hash_present: {str(row.get('prefix_hash', 'no-prefix')) != 'no-prefix'}
- workload: {row.get('workload', 'unknown')}

Return only the policy name.
""".strip()


def read_ndjson(path: Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", nargs="+", required=True)
    parser.add_argument("--out", default="data/policy_sft_public.jsonl")
    args = parser.parse_args()

    rows = []
    for input_path in args.inputs:
        rows.extend(read_ndjson(Path(input_path)))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            if row.get("raw_content_logged") is True:
                continue
            label = choose_label(row)
            record = {
                "messages": [
                    {"role": "user", "content": make_prompt(row)},
                    {"role": "assistant", "content": label},
                ],
                "policy_label": label,
                "source_is_private": False,
            }
            handle.write(json.dumps(record, ensure_ascii=True) + "\n")
            count += 1
    print(f"wrote {count} public-only policy SFT rows to {out}")


if __name__ == "__main__":
    main()
