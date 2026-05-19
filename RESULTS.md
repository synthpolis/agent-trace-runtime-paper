# Results Log

## 2026-05-18: RTX 3090 Qwen3-4B-AWQ Bringup

Hardware:
- a rented Vast.ai instance
- `1x NVIDIA RTX 3090`
- `24 GB` VRAM
- CUDA driver `13.2`
- vLLM `0.21.0`
- Torch `2.11.0+cu130`

Serving command:

```bash
HF_HOME=/workspace/.hf_home VLLM_WORKER_MULTIPROC_METHOD=spawn \
  vllm serve Qwen/Qwen3-4B-AWQ \
  --host 127.0.0.1 \
  --port 8000 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.82
```

Observed vLLM properties:
- AWQ Marlin kernel
- FlashAttention 2
- prefix caching enabled
- chunked prefill enabled
- GPU KV cache size: `111,392` tokens
- maximum concurrency at 8,192 tokens/request: `13.60x`

## 2026-05-18: Generated Public Prefix Benchmark

Report:
- `reports/live_vllm_prefill_benchmark.json`

Setup:
- Qwen3-4B-AWQ through vLLM
- trace proxy on `8081`
- generated public app/change prompts
- long repeated public project context
- short fixed decode budget

Result:

| Mode | Count | Avg Latency | P95 Latency | Avg Completion Tokens |
|---|---:|---:|---:|---:|
| unique-prefix | 48 | 644.23 ms | 659.58 ms | 15.96 |
| shared-prefix | 48 | 222.25 ms | 535.10 ms | 15.83 |

Improvement:
- average latency: `65.5%`

Interpretation:
- When the stable public context is long enough and decode is controlled, prefix reuse dominates.
- The earlier short-context run did not show improvement; it was the wrong benchmark shape.

## 2026-05-18: SWE-bench Verified Public Prefix Benchmark

Report:
- `reports/live_swe_verified_prefill_benchmark.json`

Setup:
- 20 public tasks sampled from `SWE-bench/SWE-bench_Verified`
- public GitHub issue/change text
- Qwen3-4B-AWQ through vLLM
- trace proxy on `8081`
- repeated public benchmark context
- short fixed decode budget

Result:

| Mode | Count | Avg Latency | P95 Latency | Avg Completion Tokens |
|---|---:|---:|---:|---:|
| unique-prefix | 20 | 644.17 ms | 752.96 ms | 15.00 |
| shared-prefix | 20 | 197.58 ms | 216.30 ms | 15.05 |

Improvement:
- average latency: `69.33%`
- p95 latency: `71.27%`

Interpretation:
- Public SWE-style tasks show the same shape as the generated benchmark.
- The result is not task-solution quality yet; it is runtime-policy evidence for prefill-heavy public agent workloads.

## 2026-05-18: SGLang SWE-bench Verified Public Prefix Benchmark

Report:
- `reports/sglang_swe_verified_prefill_benchmark.json`

Setup:
- 20 public tasks sampled from `SWE-bench/SWE-bench_Verified`
- Qwen3-4B-AWQ through SGLang `0.5.9`
- AWQ Marlin kernel
- `--context-length 8192`
- `--quantization awq_marlin`
- `--enable-cache-report`
- repeated public benchmark context
- short fixed decode budget

Result:

| Mode | Count | Avg Latency | P95 Latency | Avg Completion Tokens |
|---|---:|---:|---:|---:|
| unique-prefix | 20 | 976.30 ms | 966.66 ms | 15.00 |
| shared-prefix | 20 | 132.97 ms | 142.12 ms | 15.05 |

Improvement:
- average latency: `86.38%`
- p95 latency: `85.30%`

Interpretation:
- SGLang shows an even stronger prefix effect than vLLM on the same public benchmark shape.
- The install did warn that SGLang C++ extensions were skipped under Torch `2.9.1+cu128`, so a clean SGLang venv with Torch `>=2.11` should be used for final reproducibility.

## 2026-05-18: SGLang Qwen3-8B-AWQ Smoke

Report:
- `reports/sglang_qwen3_8b_swe_smoke_benchmark.json`

Setup:
- 10 public tasks sampled from `SWE-bench/SWE-bench_Verified`
- Qwen3-8B-AWQ through SGLang `0.5.9`
- `--context-length 8192`
- `--quantization awq_marlin`
- `--mem-fraction-static 0.70`
- short fixed decode budget

Observed serving state:
- model loaded successfully on the RTX 3090
- KV cache tokens: `76,683`
- available GPU memory after cache allocation: about `6.14 GB`

Result:

| Mode | Count | Avg Latency | P95 Latency | Avg Completion Tokens |
|---|---:|---:|---:|---:|
| unique-prefix | 10 | 945.66 ms | 1131.92 ms | 15.00 |
| shared-prefix | 10 | 199.09 ms | 208.59 ms | 15.20 |

Improvement:
- average latency: `78.95%`
- p95 latency: `81.57%`

Interpretation:
- Qwen3-8B-AWQ fits and serves at useful 8K context on the 24 GB RTX 3090.
- The prefix effect remains large at 8B.

## 2026-05-18: SGLang Success-Controlled Public Benchmark

Report:
- `reports/sglang_swe_verified_success_benchmark.json`

Setup:
- 20 public tasks sampled from `SWE-bench/SWE-bench_Verified`
- Qwen3-4B-AWQ through SGLang `0.5.9`
- CUDA graph disabled for faster benchmark bringup
- short fixed decode budget
- task success check: response must contain one workload class and one serving policy

Result:

| Mode | Count | Avg Latency | P95 Latency | Success Rate |
|---|---:|---:|---:|---:|
| unique-prefix | 20 | 915.74 ms | 1041.20 ms | 100.0% |
| shared-prefix | 20 | 480.19 ms | 488.80 ms | 100.0% |

Improvement:
- average latency: `47.56%`
- p95 latency: `53.05%`
- task success delta: `0.0%`

Interpretation:
- Even with CUDA graph disabled, shared-prefix serving reduced latency without reducing the benchmark task success rate.

## Next Research Steps

1. Add a no-prefix-cache vLLM baseline by restarting with prefix caching disabled if supported by the current CLI.
2. Add an ablation table: exact-prefix cache, prompt compaction, max-token prediction, and policy model.
3. Extract trace-shape statistics from OpenHands/SWE-Hero trajectories.
4. Train a small policy classifier on public/generated traces.
5. Measure solved-task efficiency on a minimal coding-agent loop, not just classification prompts.

## 2026-05-18: Backend Install State

vLLM:
- installed and serving successfully
- version: `0.21.0`
- first validated stack: Torch `2.11.0+cu130`

SGLang:
- installed successfully
- version: `0.5.9`
- installing it changed the shared venv to Torch `2.9.1+cu128`

Current import check after SGLang install:
- Torch: `2.9.1+cu128`
- CUDA available: yes
- vLLM imports: yes
- SGLang imports: yes

Research note:
- For clean benchmarking, vLLM and SGLang should probably live in separate venvs. The current vLLM server was already running before the SGLang install, so existing vLLM results are valid, but future restarts should use a clean vLLM env if reproducibility matters.

## 2026-05-18: Runtime Policy LoRA

Report:
- `reports/policy_lora_train_report.json`

Adapter:
- `models/policy-qwen3-0.6b-lora/`

Setup:
- base model: `Qwen/Qwen3-0.6B`
- training rows: `646`
- eval rows: `114`
- max steps: `60`
- trainable parameters: `5,046,272`
- trainable share: `0.8395%`
- raw personal data used: `false`

Result:

| Metric | Before | After |
|---|---:|---:|
| eval accuracy | 12.5% | 60.0% |

Per-label after training:
- `prefix-aware-routing`: `47 / 53`
- `naive`: `1 / 11`
- `max-token-prediction`: `0 / 15`
- `prompt-compaction`: `0 / 1`

Interpretation:
- The LoRA loop works end to end and creates a real policy adapter.
- The dataset is label-imbalanced and the adapter over-learns `prefix-aware-routing`.
- Next pass should balance generated labels, add more decode-heavy and compaction-heavy examples, and evaluate macro-F1 rather than only accuracy.

## 2026-05-18: Runtime Policy LoRA 4B Smoke

Report:
- `reports/policy_lora_qwen3_4b_smoke_report.json`

Adapter:
- `models/policy-qwen3-4b-lora-smoke/`

Setup:
- base model: `Qwen/Qwen3-4B`
- training rows: `646`
- eval rows: `114`
- eval limit: `20`
- max steps: `20`
- trainable parameters: `16,515,072`
- trainable share: `0.4089%`
- raw personal data used: `false`

Result:

| Metric | Before | After |
|---|---:|---:|
| eval accuracy on 20-row smoke slice | 40.0% | 50.0% |

Interpretation:
- Qwen3-4B LoRA fits on the RTX 3090 and the adapter path works.
- This is a smoke, not the final policy model. The practical router remains the metadata classifier until the objective is changed to train a larger policy model properly.

## 2026-05-18: Runtime Policy LoRA V2

Report:
- `reports/policy_lora_v2_train_report.json`

Adapter:
- `models/policy-qwen3-0.6b-lora-v2/`

Change:
- rebuilt public-only SFT labels with a better class distribution:
  - `prefix-aware-routing`: `334`
  - `max-token-prediction`: `200`
  - `naive`: `157`
  - `prompt-compaction`: `69`

Result:

| Metric | Before | After |
|---|---:|---:|
| eval accuracy | 13.75% | 30.0% |

Per-label after training:
- `max-token-prediction`: `24 / 24`
- `naive`: `0 / 13`
- `prefix-aware-routing`: `0 / 31`
- `prompt-compaction`: `0 / 12`

Interpretation:
- V2 improved the label distribution but the generative SFT objective collapsed to `max-token-prediction`.
- The next policy model should likely be a classifier head or reward/ranking model over candidate policies, not free-form generation of the policy name.

## 2026-05-18: Metadata Policy Classifier

Report:
- `reports/metadata_policy_classifier_report.json`

Model:
- `models/metadata-policy-classifier.pt`

Setup:
- tiny MLP over runtime metadata
- features: prompt tokens, completion tokens, tool-call count, prefix-present flag, prompt/completion ratio, workload one-hot
- train rows: `608`
- eval rows: `152`
- raw personal data used: `false`

Result:

| Metric | Value |
|---|---:|
| eval accuracy | 87.5% |
| macro-F1 | 0.8794 |

Interpretation:
- For routing, a small metadata classifier is currently better than a free-form generative LoRA.
- This is the practical runtime policy model to wire into `trace-proxy` first.
- The LLM adapter path should be reframed as optional policy explanation or ranking, not the critical path for routing.

## 2026-05-18: OpenHands / SWE-Hero Trace Shapes

Report:
- `reports/openhands_trace_shapes.json`

Setup:
- public dataset: `nvidia/SWE-Hero-openhands-trajectories`
- streamed `120` trajectories
- no private data
- extracted structure only: turn count, estimated tokens, role counts, patch size, prefill-heavy score

Result:

| Metric | Value |
|---|---:|
| sample count | 120 |
| avg turn count | 122.5 |
| p95 turn count | 177 |
| avg estimated trajectory tokens | 37,655.05 |
| p95 estimated trajectory tokens | 61,042 |
| avg prefill-heavy score | 25.01 |
| p95 prefill-heavy score | 119.34 |

Role counts:
- assistant: `7,290`
- tool observation: `7,170`
- tool action: `120`
- user: `120`

Top repos:
- `pandas-dev/pandas`: `64`
- `numpy/numpy`: `24`
- `scrapy/scrapy`: `8`
- `aio-libs/aiohttp`: `8`
- `Pylons/pyramid`: `7`

Interpretation:
- Public agent trajectories are long, multi-turn, and heavily prefill/state dominated.
- This supports the core thesis: agent serving should be optimized around repeated state, cache placement, context compaction, and routing, not only raw decode tokens/sec.

## 2026-05-18: SWE Prefix-Length Sweep

Report:
- `reports/swe_prefix_length_sweep.json`

Setup:
- public SWE-bench Verified tasks
- Qwen3-4B-AWQ through vLLM and trace proxy
- fixed short decode budget
- varied repeated public context length

Result:

| Context Repeat | Unique Avg | Shared Avg | Avg Improvement | Unique P95 | Shared P95 |
|---:|---:|---:|---:|---:|---:|
| 1 | 139.56 ms | 132.14 ms | 5.32% | 144.66 ms | 134.48 ms |
| 2 | 144.83 ms | 138.54 ms | 4.34% | 155.52 ms | 145.67 ms |
| 4 | 156.14 ms | 138.47 ms | 11.32% | 161.01 ms | 151.29 ms |
| 8 | 183.25 ms | 151.47 ms | 17.34% | 195.41 ms | 161.57 ms |
| 16 | 222.37 ms | 162.56 ms | 26.90% | 232.51 ms | 166.99 ms |

Interpretation:
- The cache/routing effect grows with stable context length.
- Short prompts do not justify elaborate runtime policy; long agent state does.
- This is the right shape for a serious paper/chart: agent workloads are only interesting because state accumulates.
