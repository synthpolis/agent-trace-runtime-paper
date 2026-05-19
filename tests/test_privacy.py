import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_trace_runtime.privacy import extract_request_features
from agent_trace_runtime.router import choose_policy


def test_request_features_do_not_store_raw_content():
    payload = {
        "model": "Qwen/Qwen3-4B-AWQ",
        "messages": [
            {"role": "system", "content": "private system prompt"},
            {"role": "user", "content": "my password is secret and sk-test12345678901234567890"},
        ],
    }
    features = extract_request_features(payload)
    serialized = str(features)
    assert "private system prompt" not in serialized
    assert "my password" not in serialized
    assert "sk-test" not in serialized
    assert features["has_secret_pattern"] is True
    assert features["raw_content_logged"] is False


def test_router_uses_metadata_only():
    decision = choose_policy(
        {
            "prompt_tokens_est": 3200,
            "completion_tokens": 200,
            "tool_definition_count": 2,
            "prefix_hash": "abc123",
        }
    )
    assert decision["policy"] == "prefix-aware-routing"
