from fastapi.testclient import TestClient

from agent_trace_runtime.web_app import app


def test_htmx_app_index_loads():
    client = TestClient(app)
    response = client.get("/")
    assert response.status_code == 200
    assert "Agent traces are not chat" in response.text
    assert "hx-get" in response.text


def test_trace_filter_fragment_loads():
    client = TestClient(app)
    response = client.get("/partials/trace-results", params={"workload": "long-context-review"})
    assert response.status_code == 200
    assert "matching traces" in response.text
    assert "long-context-review" in response.text


def test_router_fragment_selects_policy():
    client = TestClient(app)
    response = client.get(
        "/partials/router-result",
        params={
            "prompt_tokens": 16000,
            "completion_tokens": 128,
            "tool_calls": 7,
            "message_count": 18,
            "cache_state": "warm",
        },
    )
    assert response.status_code == 200
    assert "prefix-aware-routing" in response.text or "policy-model" in response.text
