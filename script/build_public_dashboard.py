#!/usr/bin/env python3
"""Build compact public dashboard data from measured reports."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"


def read(name: str) -> dict:
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


def main() -> None:
    swe = read("live_swe_verified_prefill_benchmark.json")
    sglang = read("sglang_swe_verified_prefill_benchmark.json")
    sglang_success = read("sglang_swe_verified_success_benchmark.json")
    sglang_8b = read("sglang_qwen3_8b_swe_smoke_benchmark.json")
    generated = read("live_vllm_prefill_benchmark.json")
    replay = read("demo_report.json")
    sweep = read("swe_prefix_length_sweep.json")
    shapes = read("openhands_trace_shapes.json")
    metadata = read("metadata_policy_classifier_report.json")
    lora = read("policy_lora_train_report.json")
    lora_v2 = read("policy_lora_v2_train_report.json")
    lora_4b = read("policy_lora_qwen3_4b_smoke_report.json")

    unique = swe["summary"]["unique-prefix"]
    shared = swe["summary"]["shared-prefix"]
    p95_gain = (unique["p95_latency_ms"] - shared["p95_latency_ms"]) / unique["p95_latency_ms"] * 100

    payload = {
        "title": "Agent Traces Are Not Chat",
        "subtitle": "A runtime benchmark for agentic inference on an RTX 3090.",
        "hero": {
            "avg_latency_improvement_pct": swe["summary"]["shared_prefix_improvement_pct"],
            "p95_latency_improvement_pct": round(p95_gain, 2),
            "unique_avg_latency_ms": unique["avg_latency_ms"],
            "shared_avg_latency_ms": shared["avg_latency_ms"],
            "unique_p95_latency_ms": unique["p95_latency_ms"],
            "shared_p95_latency_ms": shared["p95_latency_ms"],
            "task_count": unique["count"],
            "dataset": "SWE-bench Verified public tasks",
            "model": swe["model"],
            "private_data_used": False,
        },
        "generated_result": {
            "avg_latency_improvement_pct": generated["summary"]["shared_prefix_improvement_pct"],
            "unique_avg_latency_ms": generated["summary"]["unique-prefix"]["avg_latency_ms"],
            "shared_avg_latency_ms": generated["summary"]["shared-prefix"]["avg_latency_ms"],
            "count": generated["summary"]["unique-prefix"]["count"],
        },
        "sglang_result": {
            "avg_latency_improvement_pct": sglang["summary"]["shared_prefix_improvement_pct"],
            "unique_avg_latency_ms": sglang["summary"]["unique-prefix"]["avg_latency_ms"],
            "shared_avg_latency_ms": sglang["summary"]["shared-prefix"]["avg_latency_ms"],
            "unique_p95_latency_ms": sglang["summary"]["unique-prefix"]["p95_latency_ms"],
            "shared_p95_latency_ms": sglang["summary"]["shared-prefix"]["p95_latency_ms"],
            "count": sglang["summary"]["unique-prefix"]["count"],
        },
        "sglang_success_result": {
            "avg_latency_improvement_pct": sglang_success["summary"]["shared_prefix_improvement_pct"],
            "unique_avg_latency_ms": sglang_success["summary"]["unique-prefix"]["avg_latency_ms"],
            "shared_avg_latency_ms": sglang_success["summary"]["shared-prefix"]["avg_latency_ms"],
            "unique_success_rate": sglang_success["summary"]["unique-prefix"]["success_rate"],
            "shared_success_rate": sglang_success["summary"]["shared-prefix"]["success_rate"],
            "count": sglang_success["summary"]["unique-prefix"]["count"],
        },
        "sglang_8b_smoke": {
            "avg_latency_improvement_pct": sglang_8b["summary"]["shared_prefix_improvement_pct"],
            "unique_avg_latency_ms": sglang_8b["summary"]["unique-prefix"]["avg_latency_ms"],
            "shared_avg_latency_ms": sglang_8b["summary"]["shared-prefix"]["avg_latency_ms"],
            "unique_p95_latency_ms": sglang_8b["summary"]["unique-prefix"]["p95_latency_ms"],
            "shared_p95_latency_ms": sglang_8b["summary"]["shared-prefix"]["p95_latency_ms"],
            "count": sglang_8b["summary"]["unique-prefix"]["count"],
            "model": "Qwen/Qwen3-8B-AWQ",
        },
        "synthetic_replay": {
            "avg_latency_improvement_pct": replay["hero"]["avg_latency_improvement_pct"],
            "baseline_avg_latency_ms": replay["hero"]["baseline_avg_latency_ms"],
            "optimized_avg_latency_ms": replay["hero"]["optimized_avg_latency_ms"],
            "trace_count": replay["trace_count"],
        },
        "openhands": {
            "sample_count": shapes["sample_count"],
            **shapes["summary"],
        },
        "prefix_sweep": sweep["results"],
        "policy_models": {
            "metadata_classifier": {
                "accuracy": metadata["accuracy"],
                "macro_f1": metadata["macro_f1"],
                "train_rows": metadata["train_rows"],
                "eval_rows": metadata["eval_rows"],
            },
            "qwen_lora_v1": {
                "before_accuracy": lora["before"]["accuracy"],
                "after_accuracy": lora["after"]["accuracy"],
                "note": "Worked but over-learned prefix-aware-routing.",
            },
            "qwen_lora_v2": {
                "before_accuracy": lora_v2["before"]["accuracy"],
                "after_accuracy": lora_v2["after"]["accuracy"],
                "note": "Negative result: free-form SFT collapsed to max-token-prediction.",
            },
            "qwen_lora_4b_smoke": {
                "before_accuracy": lora_4b["before"]["accuracy"],
                "after_accuracy": lora_4b["after"]["accuracy"],
                "note": "20-step 4B smoke: fits on the RTX 3090, not the final router.",
            },
        },
        "hardware": {
            "gpu": "NVIDIA RTX 3090",
            "vram_gb": 24,
            "backend": "vLLM 0.21.0",
            "secondary_backend": "SGLang 0.5.9",
            "model": "Qwen/Qwen3-4B-AWQ",
            "observed_kv_cache_tokens": 111392,
            "max_concurrency_at_8k": 13.6,
        },
        "sources": [
            {"label": "Qwen3-4B-AWQ", "url": "https://huggingface.co/Qwen/Qwen3-4B-AWQ"},
            {"label": "SWE-bench datasets", "url": "https://www.swebench.com/SWE-bench/guides/datasets/"},
            {
                "label": "SWE-Hero OpenHands trajectories",
                "url": "https://huggingface.co/datasets/nvidia/SWE-Hero-openhands-trajectories",
            },
            {"label": "vLLM docs", "url": "https://docs.vllm.ai/"},
        ],
    }

    out = ROOT / "dashboard" / "report-data.js"
    out.write_text(
        "window.ATR_PUBLIC_REPORT = "
        + json.dumps(payload, indent=2, sort_keys=True)
        + ";\n",
        encoding="utf-8",
    )
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
