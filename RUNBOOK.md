# Runbook

## Interactive app

```bash
PYTHONPATH=src python3 -m uvicorn agent_trace_runtime.web_app:app --host 127.0.0.1 --port 8081
```

Open `http://127.0.0.1:8081`. Useful routes:

- `/` - interactive paper
- `/partials/results?focus=sglang` - benchmark fragment
- `/partials/trace-results?workload=long-context-review` - filtered trace table
- `/partials/router-result?prompt_tokens=16000&completion_tokens=128&tool_calls=7&message_count=18&cache_state=warm` - router replay
- `/api/report` - machine-readable bundle

## Connect to a GPU box

```bash
ssh -i ~/.ssh/your_key -p PORT root@HOST -L 8080:localhost:8080
```

Verified target: a Vast.ai RTX 3090, 24 GB VRAM, CUDA 13.2, Python 3.12.3.

## Local demo

```bash
python3 script/run_demo.py
python3 -m http.server 8080 -d dashboard
# open http://localhost:8080
```

## Proxy

Install:

```bash
pip install -r requirements.txt
```

Mock backend:

```bash
ATR_MOCK_BACKEND=1 ATR_TRACE_PATH=data/traces.ndjson \
  uvicorn agent_trace_runtime.proxy:app --app-dir src --host 0.0.0.0 --port 8080
```

Against a live vLLM backend:

```bash
ATR_BACKEND_URL=http://127.0.0.1:8000 ATR_TRACE_PATH=data/traces.ndjson \
  uvicorn agent_trace_runtime.proxy:app --app-dir src --host 0.0.0.0 --port 8080
```

If 8080 is occupied, use 8081.

## vLLM

Start with the Qwen AWQ model:

```bash
HF_HOME=/workspace/.hf_home VLLM_WORKER_MULTIPROC_METHOD=spawn \
  vllm serve Qwen/Qwen3-4B-AWQ \
  --host 127.0.0.1 \
  --port 8000 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.82
```

## Live benchmark

vLLM on 8000, proxy on 8081:

```bash
python3 script/run_live_proxy_benchmark.py
```

## Policy training

Build public-only SFT rows:

```bash
python3 script/build_policy_training_data.py \
  --inputs data/synthetic_traces.ndjson data/swe_bench_verified_tasks.ndjson \
  --out data/policy_sft_public.jsonl
```

LoRA adapter:

```bash
python3 script/train_policy_lora.py \
  --data data/policy_sft_public.jsonl \
  --model Qwen/Qwen3-0.6B \
  --max-steps 80
```

Metadata classifier:

```bash
python3 script/train_metadata_policy_classifier.py
```
