"""Privacy-preserving feature extraction for agent traces.

The default path never stores raw prompts, raw responses, file contents,
email/message text, command output, or tool payload bodies. It stores only
structural metadata and salted hashes.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from typing import Any


DEFAULT_SALT = os.environ.get("TRACE_HASH_SALT", "agent-trace-runtime-local")

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*[^\s,;}]+"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S),
]


def stable_hash(value: Any, salt: str = DEFAULT_SALT) -> str:
    """Return a short salted hash for content or structured values."""
    if not isinstance(value, str):
        value = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    digest = hashlib.sha256((salt + "\n" + value).encode("utf-8")).hexdigest()
    return digest[:24]


def approx_token_count(text: str) -> int:
    """Cheap tokenizer-free approximation used only for metadata."""
    if not text:
        return 0
    # Roughly matches English/code token density without depending on model files.
    return max(1, int(len(text) / 3.8))


def contains_secret(text: str) -> bool:
    return any(pattern.search(text or "") for pattern in SECRET_PATTERNS)


def message_text(message: dict[str, Any]) -> str:
    content = message.get("content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict):
                value = item.get("text") or item.get("content") or ""
                if isinstance(value, str):
                    parts.append(value)
        return "\n".join(parts)
    return str(content)


def extract_request_features(payload: dict[str, Any]) -> dict[str, Any]:
    """Extract trace features from an OpenAI-compatible chat request.

    No raw prompt text is returned.
    """
    messages = payload.get("messages") or []
    if not isinstance(messages, list):
        messages = []

    texts = [message_text(msg) for msg in messages if isinstance(msg, dict)]
    roles = [str(msg.get("role", "unknown")) for msg in messages if isinstance(msg, dict)]
    full_text = "\n".join(texts)
    prefix_text = "\n".join(texts[:-1])
    last_text = texts[-1] if texts else ""
    tool_defs = payload.get("tools") or payload.get("functions") or []

    prompt_tokens = sum(approx_token_count(text) for text in texts)
    tool_count = len(tool_defs) if isinstance(tool_defs, list) else 0
    role_counts = {role: roles.count(role) for role in sorted(set(roles))}
    has_secret = any(contains_secret(text) for text in texts)

    return {
        "schema_version": 1,
        "timestamp": time.time(),
        "model": str(payload.get("model", "unknown")),
        "message_count": len(messages),
        "role_counts": role_counts,
        "tool_definition_count": tool_count,
        "prompt_tokens_est": prompt_tokens,
        "last_message_tokens_est": approx_token_count(last_text),
        "prefix_tokens_est": max(0, prompt_tokens - approx_token_count(last_text)),
        "prompt_hash": stable_hash(full_text),
        "prefix_hash": stable_hash(prefix_text) if prefix_text else "no-prefix",
        "last_message_hash": stable_hash(last_text),
        "has_secret_pattern": has_secret,
        "raw_content_logged": False,
    }


def extract_response_features(response_json: dict[str, Any], latency_ms: float, ttft_ms: float | None = None) -> dict[str, Any]:
    usage = response_json.get("usage") if isinstance(response_json, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    choices = response_json.get("choices") if isinstance(response_json, dict) else []

    response_text = ""
    if choices and isinstance(choices, list):
        message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
        content = message.get("content", "") if isinstance(message, dict) else ""
        response_text = content if isinstance(content, str) else str(content)

    completion_tokens = int(usage.get("completion_tokens") or approx_token_count(response_text))
    prompt_tokens = int(usage.get("prompt_tokens") or 0)
    total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))
    tokens_per_s = completion_tokens / max(latency_ms / 1000.0, 0.001)

    return {
        "response_hash": stable_hash(response_text),
        "completion_tokens": completion_tokens,
        "prompt_tokens_reported": prompt_tokens,
        "total_tokens_reported": total_tokens,
        "latency_ms": round(latency_ms, 2),
        "ttft_ms": round(ttft_ms if ttft_ms is not None else latency_ms, 2),
        "tokens_per_s": round(tokens_per_s, 2),
        "raw_content_logged": False,
    }
