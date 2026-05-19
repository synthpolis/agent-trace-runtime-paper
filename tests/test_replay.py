import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from agent_trace_runtime.replay import replay_records


def test_policy_model_improves_synthetic_repeated_prefixes():
    records = []
    for idx in range(30):
        records.append(
            {
                "trace_id": f"t-{idx}",
                "workload": "coding-edit",
                "prompt_tokens_est": 3000,
                "completion_tokens": 400,
                "tool_call_count": 3,
                "prefix_hash": "shared-prefix",
                "latency_ms": 10000,
                "ttft_ms": 1200,
                "success": True,
                "raw_content_logged": False,
            }
        )
    report = replay_records(records)
    assert report["privacy"]["training_uses_raw_personal_data"] is False
    assert report["hero"]["avg_latency_improvement_pct"] > 20
