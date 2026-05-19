"""Data loading and derived views for the interactive paper app."""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from .policies import POLICIES, classify_trace, replay_policy
from .schema import read_ndjson

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "reports"
DATA_DIR = PROJECT_ROOT / "data"


BENCHMARK_FILES = [
    (
        "vllm-swe",
        "vLLM / SWE-bench Verified",
        "live_swe_verified_prefill_benchmark.json",
        "Public SWE issue prompts with repeated agent preamble.",
    ),
    (
        "sglang-swe",
        "SGLang / SWE-bench Verified",
        "sglang_swe_verified_prefill_benchmark.json",
        "Second backend check on the same public task shape.",
    ),
    (
        "sglang-success",
        "SGLang / Success Controlled",
        "sglang_swe_verified_success_benchmark.json",
        "Same task success requirement, CUDA graph disabled.",
    ),
    (
        "sglang-8b",
        "SGLang / Qwen3-8B-AWQ Smoke",
        "sglang_qwen3_8b_swe_smoke_benchmark.json",
        "8B fit and prefix behavior on one 24 GB RTX 3090.",
    ),
    (
        "vllm-generated",
        "vLLM / Generated Public Apps",
        "live_vllm_prefill_benchmark.json",
        "Synthetic app/change tasks designed for public sharing.",
    ),
    (
        "vllm-freeform",
        "vLLM / Freeform Completion",
        "live_vllm_benchmark.json",
        "Counterexample: shared prefix is not automatically enough.",
    ),
]


PAPER_SECTIONS = {
    "abstract": {
        "title": "Abstract",
        "lede": "Agent inference is not chat inference with a longer prompt. Agents repeatedly resend stable state, tool contracts, repo facts, failures, diffs, and plans. That changes the serving problem from single-turn generation to runtime policy control.",
        "bullets": [
            "One rented RTX 3090 was enough to surface a large prefill-side effect.",
            "Public SWE-bench prompts improved 69.33% on vLLM and 86.38% on SGLang when stable prefixes were shared.",
            "A metadata router reached 87.5% held-out accuracy without training on private user data.",
        ],
    },
    "claim": {
        "title": "Central Claim",
        "lede": "The unit of optimization should be the agent trace, not the chat request. Once context repeats across turns and tasks, runtime decisions can improve latency and cost without touching model weights.",
        "bullets": [
            "Prefix reuse matters most when the stable context is large and repeated.",
            "Prompt compaction matters when long traces contain stale prose but important IDs, errors, and diffs.",
            "Max-token prediction matters when decode budgets are padded for safety.",
            "Isolation matters when prefill-heavy jobs block short edit jobs.",
        ],
    },
    "method": {
        "title": "Method",
        "lede": "The artifact combines a privacy-preserving trace schema, deterministic replay, live vLLM/SGLang measurements, public agent trajectory shape analysis, and a tiny router trained on metadata labels.",
        "bullets": [
            "Trace fields store hashes, token counts, timings, cache keys, workload labels, and outcomes.",
            "Replay compares naive serving against exact cache, prefix routing, compaction, decode budgeting, and a learned policy.",
            "Live GPU runs use Qwen3 AWQ models on the RTX 3090 through OpenAI-compatible serving stacks.",
        ],
    },
    "results": {
        "title": "Results",
        "lede": "The strongest result is not a single number. It is consistency across independent views: live public prompts, generated public prompts, replay, and OpenHands trajectory shapes.",
        "bullets": [
            "vLLM Qwen3-4B-AWQ: 69.33% avg latency reduction on public SWE-bench Verified prompts.",
            "SGLang Qwen3-4B-AWQ: 86.38% avg latency reduction on the same task family.",
            "Success-controlled SGLang: 47.56% avg latency reduction with 100% success in both modes.",
            "OpenHands public trajectories average 122.5 turns and 37.7k estimated tokens.",
        ],
    },
    "limitations": {
        "title": "Limitations",
        "lede": "This is a first research artifact, not a final benchmark suite. The important move is making the runtime control surface visible and measurable.",
        "bullets": [
            "The success-controlled benchmark is a runtime classification task, not a full SWE-bench solve.",
            "SGLang and vLLM were installed into the same remote environment during exploration; future runs should split venvs.",
            "The Qwen LoRA router experiments are documented negative and smoke results; the metadata classifier is the practical router.",
        ],
    },
    "privacy": {
        "title": "Privacy",
        "lede": "The public artifact is intentionally built from public datasets and generated traces. Private command-center content is not a training corpus.",
        "bullets": [
            "Synthetic traces are generated app/change examples.",
            "SWE-bench and OpenHands/SWE-Hero rows are public benchmark data.",
            "The trace proxy is designed to store metadata only: hashes, counts, timings, routing decisions, and outcomes.",
        ],
    },
}


def project_file(*parts: str) -> Path:
    return PROJECT_ROOT.joinpath(*parts)


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def report(name: str) -> dict[str, Any]:
    return load_json(REPORTS_DIR / name)


def as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def pct_change(before: float, after: float) -> float:
    if not before:
        return 0.0
    return round((before - after) / before * 100, 2)


def short_text(value: str | None, limit: int = 150) -> str:
    text = " ".join((value or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "..."


@lru_cache(maxsize=1)
def benchmark_cards() -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for key, title, filename, note in BENCHMARK_FILES:
        payload = report(filename)
        summary = payload.get("summary", {})
        unique = summary.get("unique-prefix", {})
        shared = summary.get("shared-prefix", {})
        unique_avg = as_float(unique.get("avg_latency_ms"))
        shared_avg = as_float(shared.get("avg_latency_ms"))
        cards.append(
            {
                "key": key,
                "title": title,
                "note": note,
                "model": payload.get("model", "Qwen/Qwen3-4B-AWQ"),
                "count": as_int(unique.get("count") or shared.get("count")),
                "unique_avg": round(unique_avg, 2),
                "shared_avg": round(shared_avg, 2),
                "unique_p95": round(as_float(unique.get("p95_latency_ms")), 2),
                "shared_p95": round(as_float(shared.get("p95_latency_ms")), 2),
                "improvement": round(as_float(summary.get("shared_prefix_improvement_pct")), 2),
                "unique_tps": round(as_float(unique.get("avg_tokens_per_s")), 2),
                "shared_tps": round(as_float(shared.get("avg_tokens_per_s")), 2),
                "unique_success": unique.get("success_rate"),
                "shared_success": shared.get("success_rate"),
                "raw_personal_data_used": payload.get("raw_personal_data_used", False),
            }
        )
    return cards


@lru_cache(maxsize=1)
def public_report() -> dict[str, Any]:
    openhands = report("openhands_trace_shapes.json")
    classifier = report("metadata_policy_classifier_report.json")
    demo = report("demo_report.json")
    sweep = report("swe_prefix_length_sweep.json")
    hero_card = benchmark_cards()[0]
    return {
        "title": "Agent Traces Are Not Chat",
        "subtitle": "An interactive paper for runtime policy optimization.",
        "hero": hero_card,
        "benchmarks": benchmark_cards(),
        "openhands_summary": openhands.get("summary", {}),
        "policy_summary": demo.get("summary", {}),
        "classifier": classifier,
        "sweep": sweep.get("results", []),
        "privacy": demo.get("privacy", {}),
        "inventory": data_inventory(),
    }


@lru_cache(maxsize=1)
def synthetic_records() -> list[dict[str, Any]]:
    return read_ndjson(DATA_DIR / "synthetic_traces.ndjson")


@lru_cache(maxsize=1)
def swe_records() -> list[dict[str, Any]]:
    return read_ndjson(DATA_DIR / "swe_bench_verified_tasks.ndjson")


@lru_cache(maxsize=1)
def openhands_records() -> list[dict[str, Any]]:
    return report("openhands_trace_shapes.json").get("rows", [])


@lru_cache(maxsize=1)
def replay_results_by_trace() -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in report("demo_report.json").get("results", []):
        grouped[str(row.get("trace_id", ""))].append(row)
    return dict(grouped)


@lru_cache(maxsize=1)
def trace_rows() -> list[dict[str, Any]]:
    grouped = replay_results_by_trace()
    rows: list[dict[str, Any]] = []
    for record in synthetic_records():
        trace_id = str(record.get("trace_id"))
        results = grouped.get(trace_id, [])
        naive = next((row for row in results if row.get("policy") == "naive"), None)
        policy_model = next((row for row in results if row.get("policy") == "policy-model"), None)
        best = min(results, key=lambda row: as_float(row.get("latency_ms")), default=None)
        naive_latency = as_float((naive or record).get("latency_ms"))
        best_latency = as_float((best or policy_model or naive or record).get("latency_ms"))
        row = {
            **record,
            "trace_class": classify_trace(record),
            "naive_latency_ms": round(naive_latency, 2),
            "policy_latency_ms": round(as_float((policy_model or {}).get("latency_ms")), 2),
            "best_policy": (best or {}).get("policy", "naive"),
            "best_latency_ms": round(best_latency, 2),
            "latency_gain_pct": pct_change(naive_latency, best_latency),
            "prompt_tokens_est": as_int(record.get("prompt_tokens_est")),
            "completion_tokens": as_int(record.get("completion_tokens")),
            "tool_call_count": as_int(record.get("tool_call_count")),
            "message_count": as_int(record.get("message_count")),
            "app_description_short": short_text(record.get("app_description"), 96),
            "requested_change_short": short_text(record.get("requested_change"), 116),
        }
        rows.append(row)
    return rows


def filtered_traces(
    q: str = "",
    workload: str = "all",
    trace_class: str = "all",
    outcome: str = "all",
    min_prompt_tokens: int = 0,
    sort: str = "gain",
    limit: int = 40,
) -> dict[str, Any]:
    query = q.strip().lower()
    rows = trace_rows()
    if query:
        rows = [
            row
            for row in rows
            if query in str(row.get("trace_id", "")).lower()
            or query in str(row.get("app_name", "")).lower()
            or query in str(row.get("requested_change", "")).lower()
            or query in str(row.get("workload", "")).lower()
        ]
    if workload != "all":
        rows = [row for row in rows if row.get("workload") == workload]
    if trace_class != "all":
        rows = [row for row in rows if row.get("trace_class") == trace_class]
    if outcome != "all":
        expected = outcome == "success"
        rows = [row for row in rows if bool(row.get("success")) is expected]
    if min_prompt_tokens:
        rows = [row for row in rows if as_int(row.get("prompt_tokens_est")) >= min_prompt_tokens]

    sorters = {
        "gain": lambda row: as_float(row.get("latency_gain_pct")),
        "latency": lambda row: as_float(row.get("naive_latency_ms")),
        "tokens": lambda row: as_float(row.get("prompt_tokens_est")),
        "tools": lambda row: as_float(row.get("tool_call_count")),
    }
    rows = sorted(rows, key=sorters.get(sort, sorters["gain"]), reverse=True)
    selected = rows[:limit]
    return {
        "rows": selected,
        "count": len(rows),
        "shown": len(selected),
        "avg_gain": round(sum(as_float(row.get("latency_gain_pct")) for row in rows) / len(rows), 2) if rows else 0,
        "avg_prompt_tokens": round(sum(as_int(row.get("prompt_tokens_est")) for row in rows) / len(rows), 1) if rows else 0,
    }


def trace_detail(trace_id: str) -> dict[str, Any] | None:
    row = next((item for item in trace_rows() if item.get("trace_id") == trace_id), None)
    if not row:
        return None
    policies = sorted(replay_results_by_trace().get(trace_id, []), key=lambda item: as_float(item.get("latency_ms")))
    max_latency = max((as_float(item.get("latency_ms")) for item in policies), default=1)
    return {
        "trace": row,
        "policies": [{**item, "bar": max(4, as_float(item.get("latency_ms")) / max_latency * 100)} for item in policies],
    }


@lru_cache(maxsize=1)
def trace_filter_options() -> dict[str, Any]:
    rows = trace_rows()
    return {
        "workloads": sorted({str(row.get("workload")) for row in rows}),
        "classes": sorted({str(row.get("trace_class")) for row in rows}),
        "sorts": [
            ("gain", "largest policy gain"),
            ("latency", "slowest naive run"),
            ("tokens", "largest prompt"),
            ("tools", "most tools"),
        ],
    }


def workload_stats() -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in trace_rows():
        grouped[str(row.get("workload"))].append(row)
    stats = []
    for name, rows in grouped.items():
        count = len(rows)
        stats.append(
            {
                "name": name,
                "count": count,
                "avg_gain": round(sum(as_float(row.get("latency_gain_pct")) for row in rows) / count, 2),
                "avg_prompt": round(sum(as_int(row.get("prompt_tokens_est")) for row in rows) / count),
                "avg_latency": round(sum(as_float(row.get("naive_latency_ms")) for row in rows) / count),
                "top_policy": Counter(str(row.get("best_policy")) for row in rows).most_common(1)[0][0],
            }
        )
    return sorted(stats, key=lambda row: row["avg_gain"], reverse=True)


def openhands_view(repo: str = "all", sort: str = "tokens", limit: int = 30) -> dict[str, Any]:
    rows = openhands_records()
    if repo != "all":
        rows = [row for row in rows if row.get("repo") == repo]
    sorters = {
        "tokens": lambda row: as_float(row.get("estimated_trajectory_tokens")),
        "turns": lambda row: as_float(row.get("turn_count")),
        "prefill": lambda row: as_float(row.get("prefill_heavy_score")),
        "patch": lambda row: as_float(row.get("patch_tokens")),
    }
    rows = sorted(rows, key=sorters.get(sort, sorters["tokens"]), reverse=True)
    count = len(rows)
    summary = {
        "count": count,
        "avg_turns": round(sum(as_int(row.get("turn_count")) for row in rows) / count, 1) if count else 0,
        "avg_tokens": round(sum(as_int(row.get("estimated_trajectory_tokens")) for row in rows) / count, 1) if count else 0,
        "avg_prefill": round(sum(as_float(row.get("prefill_heavy_score")) for row in rows) / count, 2) if count else 0,
    }
    return {
        "rows": rows[:limit],
        "summary": summary,
        "repos": ["all"] + sorted({str(row.get("repo")) for row in openhands_records()}),
        "sort": sort,
        "repo": repo,
    }


def router_scenario(
    prompt_tokens: int = 6400,
    completion_tokens: int = 384,
    tool_calls: int = 5,
    message_count: int = 10,
    cache_state: str = "warm",
) -> dict[str, Any]:
    prefix_hash = "scenario-prefix" if cache_state != "none" else "no-prefix"
    record = {
        "trace_id": "scenario",
        "prompt_tokens_est": prompt_tokens,
        "completion_tokens": completion_tokens,
        "tool_call_count": tool_calls,
        "tool_definition_count": max(tool_calls, 1),
        "message_count": message_count,
        "prefix_hash": prefix_hash,
        "latency_ms": 0,
        "success": True,
    }
    warm_prefixes = {prefix_hash} if cache_state == "warm" and prefix_hash != "no-prefix" else set()
    results = [replay_policy(record, policy, set(warm_prefixes)) for policy in POLICIES]
    best = min(results, key=lambda item: item.latency_ms)
    baseline = next(item for item in results if item.policy == "naive")
    return {
        "trace_class": classify_trace(record),
        "results": sorted(results, key=lambda item: item.latency_ms),
        "best": best,
        "baseline": baseline,
        "gain": pct_change(baseline.latency_ms, best.latency_ms),
        "max_latency": max(item.latency_ms for item in results) or 1,
    }


def model_cards() -> list[dict[str, Any]]:
    classifier = report("metadata_policy_classifier_report.json")
    lora_v1 = report("policy_lora_train_report.json")
    lora_v2 = report("policy_lora_v2_train_report.json")
    lora_4b = report("policy_lora_qwen3_4b_smoke_report.json")
    return [
        {
            "name": "Metadata MLP router",
            "status": "practical router",
            "before": None,
            "after": classifier.get("accuracy"),
            "macro_f1": classifier.get("macro_f1"),
            "rows": f"{classifier.get('train_rows')} train / {classifier.get('eval_rows')} eval",
            "note": "Metadata-only policy classifier. This is the route worth using.",
        },
        {
            "name": "Qwen3-0.6B LoRA v1",
            "status": "positive but biased",
            "before": lora_v1.get("before", {}).get("accuracy"),
            "after": lora_v1.get("after", {}).get("accuracy"),
            "macro_f1": lora_v1.get("after", {}).get("macro_f1"),
            "rows": f"{lora_v1.get('train_rows')} train / {lora_v1.get('eval_rows')} eval",
            "note": "Learned the shape but over-preferred prefix-aware-routing.",
        },
        {
            "name": "Qwen3-0.6B LoRA v2",
            "status": "negative result",
            "before": lora_v2.get("before", {}).get("accuracy"),
            "after": lora_v2.get("after", {}).get("accuracy"),
            "macro_f1": lora_v2.get("after", {}).get("macro_f1"),
            "rows": f"{lora_v2.get('train_rows')} train / {lora_v2.get('eval_rows')} eval",
            "note": "Free-form SFT collapsed toward max-token-prediction.",
        },
        {
            "name": "Qwen3-4B LoRA smoke",
            "status": "fits on 3090",
            "before": lora_4b.get("before", {}).get("accuracy"),
            "after": lora_4b.get("after", {}).get("accuracy"),
            "macro_f1": lora_4b.get("after", {}).get("macro_f1"),
            "rows": f"{lora_4b.get('train_rows')} train / {lora_4b.get('eval_rows')} eval",
            "note": "20-step smoke test only, useful as feasibility evidence.",
        },
    ]


def report_manifest() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(REPORTS_DIR.glob("*.json")):
        payload = load_json(path)
        rows.append(
            {
                "name": path.name,
                "rows": len(payload.get("rows", payload.get("results", []))) if isinstance(payload, dict) else 0,
                "summary": "yes" if isinstance(payload, dict) and payload.get("summary") else "no",
                "private": "yes" if isinstance(payload, dict) and payload.get("raw_personal_data_used") else "no",
            }
        )
    return rows


def data_inventory() -> dict[str, Any]:
    return {
        "synthetic_traces": len(read_ndjson(DATA_DIR / "synthetic_traces.ndjson")),
        "swe_tasks": len(read_ndjson(DATA_DIR / "swe_bench_verified_tasks.ndjson")),
        "policy_rows": len(read_ndjson(DATA_DIR / "policy_sft_public.jsonl")),
        "openhands_rows": len(report("openhands_trace_shapes.json").get("rows", [])),
        "reports": len(list(REPORTS_DIR.glob("*.json"))),
    }


def paper_section(section: str) -> dict[str, Any]:
    return PAPER_SECTIONS.get(section, PAPER_SECTIONS["abstract"])


def paper_sections() -> list[tuple[str, str]]:
    return [(key, value["title"]) for key, value in PAPER_SECTIONS.items()]


def api_bundle() -> dict[str, Any]:
    return {
        "report": public_report(),
        "workloads": workload_stats(),
        "models": model_cards(),
        "reports": report_manifest(),
        "privacy": {
            "raw_personal_data_used": False,
            "source": "public datasets plus generated public traces",
        },
    }
