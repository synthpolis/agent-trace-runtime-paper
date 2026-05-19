"""Runtime policy selection."""

from __future__ import annotations

from typing import Any


POLICIES = ["naive", "prefix-aware-routing", "prompt-compaction", "max-token-prediction"]


def choose_policy(features: dict[str, Any]) -> dict[str, Any]:
    """Choose a conservative serving policy from metadata only.

    This mirrors the current metadata-classifier target and is safe to run in
    the proxy without loading a model. The learned MLP can replace it once the
    router has a stable inference path.
    """
    prompt_tokens = int(features.get("prompt_tokens_est") or 0)
    completion_tokens = int(features.get("completion_tokens") or 0)
    tool_count = int(features.get("tool_definition_count") or features.get("tool_call_count") or 0)
    prefix_hash = str(features.get("prefix_hash") or "no-prefix")

    if prompt_tokens > 9000:
        return {"policy": "prompt-compaction", "reason": "very_long_prompt"}
    if tool_count >= 5 or completion_tokens > max(prompt_tokens, 1):
        return {"policy": "max-token-prediction", "reason": "tool_or_decode_heavy"}
    if prefix_hash != "no-prefix" and prompt_tokens > 1500:
        return {"policy": "prefix-aware-routing", "reason": "warmable_prefix"}
    if prompt_tokens > 5000:
        return {"policy": "prompt-compaction", "reason": "long_prompt"}
    return {"policy": "naive", "reason": "small_or_uncached"}
