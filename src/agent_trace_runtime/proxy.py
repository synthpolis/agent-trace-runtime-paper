"""OpenAI-compatible privacy-preserving trace proxy."""

from __future__ import annotations

import os
import time
import uuid
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .privacy import extract_request_features, extract_response_features
from .router import choose_policy
from .schema import append_ndjson


BACKEND_URL = os.environ.get("ATR_BACKEND_URL", "http://127.0.0.1:8000")
TRACE_PATH = os.environ.get("ATR_TRACE_PATH", "data/traces.ndjson")
MOCK_BACKEND = os.environ.get("ATR_MOCK_BACKEND", "0") == "1"

app = FastAPI(title="Agent Trace Runtime Proxy")


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "backend_url": BACKEND_URL,
        "trace_path": TRACE_PATH,
        "mock_backend": MOCK_BACKEND,
        "raw_content_logged": False,
    }


def mock_chat_completion(payload: dict[str, Any]) -> dict[str, Any]:
    model = payload.get("model", "mock-qwen")
    return {
        "id": "chatcmpl-" + uuid.uuid4().hex[:16],
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Synthetic response for trace capture. Raw request content was not logged.",
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 14,
            "total_tokens": 14,
        },
    }


@app.post("/v1/chat/completions")
async def chat_completions(request: Request) -> JSONResponse:
    payload = await request.json()
    if payload.get("stream"):
        raise HTTPException(status_code=400, detail="Streaming is not logged in this prototype; send stream=false.")

    trace_id = uuid.uuid4().hex
    request_features = extract_request_features(payload)
    policy_decision = choose_policy(request_features)
    start = time.perf_counter()

    if MOCK_BACKEND:
        response_json = mock_chat_completion(payload)
        status_code = 200
    else:
        async with httpx.AsyncClient(timeout=None) as client:
            backend_response = await client.post(f"{BACKEND_URL}/v1/chat/completions", json=payload)
        status_code = backend_response.status_code
        try:
            response_json = backend_response.json()
        except Exception as exc:  # pragma: no cover - defensive path
            raise HTTPException(status_code=status_code, detail=backend_response.text[:500]) from exc

    latency_ms = (time.perf_counter() - start) * 1000
    response_features = extract_response_features(response_json, latency_ms)

    trace_record = {
        "trace_id": trace_id,
        "status_code": status_code,
        **request_features,
        "runtime_policy": policy_decision["policy"],
        "runtime_policy_reason": policy_decision["reason"],
        **response_features,
        "success": 200 <= status_code < 300,
        "raw_content_logged": False,
    }
    append_ndjson(TRACE_PATH, trace_record)
    response_json.setdefault("agent_trace_runtime", {})
    response_json["agent_trace_runtime"]["trace_id"] = trace_id
    response_json["agent_trace_runtime"]["raw_content_logged"] = False
    return JSONResponse(response_json, status_code=status_code)
