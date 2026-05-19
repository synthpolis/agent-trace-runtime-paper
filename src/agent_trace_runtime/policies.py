"""Replay policies for agent serving traces."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PolicyResult:
    policy: str
    latency_ms: float
    ttft_ms: float
    cache_hit: bool
    success: bool
    cost_usd: float
    notes: str


VAST_3090_USD_PER_HOUR = 0.133


def classify_trace(record: dict[str, Any]) -> str:
    prompt_tokens = int(record.get("prompt_tokens_est") or record.get("prompt_tokens") or 0)
    completion_tokens = int(record.get("completion_tokens") or 0)
    tool_count = int(record.get("tool_call_count") or record.get("tool_definition_count") or 0)
    if prompt_tokens > 12000:
        return "long-context"
    if tool_count >= 3:
        return "tool-loop"
    if prompt_tokens > completion_tokens * 8:
        return "prefill-heavy"
    if completion_tokens > prompt_tokens:
        return "decode-heavy"
    return "balanced"


def estimate_baseline(record: dict[str, Any]) -> tuple[float, float]:
    latency = float(record.get("latency_ms") or 0)
    ttft = float(record.get("ttft_ms") or 0)
    if latency > 0:
        return latency, ttft or latency * 0.35

    prompt_tokens = int(record.get("prompt_tokens_est") or 0)
    completion_tokens = int(record.get("completion_tokens") or 256)
    tool_count = int(record.get("tool_call_count") or record.get("tool_definition_count") or 0)
    # Conservative single RTX 3090 synthetic model for Qwen3-4B-AWQ.
    ttft = 90 + prompt_tokens * 0.17 + tool_count * 60
    decode = completion_tokens * 19
    latency = ttft + decode + tool_count * 220
    return latency, ttft


def replay_policy(record: dict[str, Any], policy: str, seen_prefixes: set[str]) -> PolicyResult:
    baseline_latency, baseline_ttft = estimate_baseline(record)
    prefix_hash = str(record.get("prefix_hash", "no-prefix"))
    trace_class = classify_trace(record)
    cache_hit = prefix_hash != "no-prefix" and prefix_hash in seen_prefixes
    success = bool(record.get("success", True))
    notes = trace_class
    latency = baseline_latency
    ttft = baseline_ttft

    if policy == "naive":
        cache_hit = False
    elif policy == "exact-prefix-cache":
        if cache_hit:
            ttft *= 0.55
            latency *= 0.82
            notes += " / reused exact prefix"
    elif policy == "prefix-aware-routing":
        if cache_hit:
            ttft *= 0.42
            latency *= 0.74
            notes += " / routed to warm prefix"
        elif trace_class in {"prefill-heavy", "long-context"}:
            latency *= 0.91
            ttft *= 0.88
            notes += " / isolated prefill"
    elif policy == "prompt-compaction":
        if trace_class in {"long-context", "prefill-heavy"}:
            latency *= 0.78
            ttft *= 0.70
            notes += " / compacted stable context"
        elif trace_class == "tool-loop":
            latency *= 0.92
    elif policy == "max-token-prediction":
        if trace_class in {"decode-heavy", "balanced", "tool-loop"}:
            latency *= 0.86
            notes += " / reduced decode slack"
    elif policy == "policy-model":
        if cache_hit:
            ttft *= 0.40
            latency *= 0.70
            notes += " / warm-prefix route"
        elif trace_class in {"long-context", "prefill-heavy"}:
            ttft *= 0.68
            latency *= 0.76
            notes += " / compact + isolate prefill"
        elif trace_class == "tool-loop":
            latency *= 0.80
            notes += " / predicted short decode after tool burst"
        elif trace_class == "decode-heavy":
            latency *= 0.84
            notes += " / tightened max tokens"
        else:
            latency *= 0.90
    else:
        raise ValueError(f"unknown policy: {policy}")

    if prefix_hash != "no-prefix":
        seen_prefixes.add(prefix_hash)

    cost = (latency / 1000.0 / 3600.0) * VAST_3090_USD_PER_HOUR
    return PolicyResult(
        policy=policy,
        latency_ms=round(latency, 2),
        ttft_ms=round(ttft, 2),
        cache_hit=cache_hit,
        success=success,
        cost_usd=round(cost, 8),
        notes=notes,
    )


POLICIES = [
    "naive",
    "exact-prefix-cache",
    "prefix-aware-routing",
    "prompt-compaction",
    "max-token-prediction",
    "policy-model",
]
