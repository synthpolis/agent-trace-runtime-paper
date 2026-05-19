# Agent Traces Are Not Chat

Agents reuse context. A coding agent carries project instructions, repository summaries, tool observations, errors, diffs, and follow-up edits across many turns. So agent serving spends most of its time on repeated prefixes and long context, not on generating new tokens.

That changes what serving should optimize. Tokens per second is the wrong metric. Time and cost per completed task is closer to the right one. And there is room to improve both without changing model weights.

This repo has three pieces:

1. `trace-proxy` - OpenAI-compatible proxy that records metadata, hashes, timing, token counts, and policy decisions.
2. `trace-replay` - deterministic replay harness that compares naive serving against prefix-aware routing, prompt compaction, max-token prediction, and policy-model routing.
3. `trace-dashboard` - public dashboard with the measured RTX 3090 numbers.

No private content was used. Data comes from generated public-style tasks, SWE-bench Verified, and public OpenHands/SWE-Hero trajectories.

## Main result

Twenty public SWE-bench Verified tasks, Qwen3-4B-AWQ:

| Backend | Unique prefix avg | Shared prefix avg | Avg cut | Unique P95 | Shared P95 | P95 cut |
|---|---:|---:|---:|---:|---:|---:|
| vLLM 0.21.0 | 644.17 ms | 197.58 ms | 69.33% | 752.96 ms | 216.30 ms | 71.27% |
| SGLang 0.5.9 | 976.30 ms | 132.97 ms | 86.38% | 966.66 ms | 142.12 ms | 85.30% |

Decode budget was fixed and short, so the comparison reflects prefill and reusable state, not output-length noise.

A second SGLang run with CUDA graph disabled added a task-success check (the model had to return one workload class and one serving policy). Both modes hit 100% success; shared-prefix still cut average latency by 47.56%.

## Why this matters

The OpenHands/SWE-Hero sample shows the workload shape:

| Metric | Value |
|---|---:|
| Public trajectories sampled | 120 |
| Avg turns | 122.5 |
| P95 turns | 177 |
| Avg estimated trajectory tokens | 37,655 |
| P95 estimated trajectory tokens | 61,042 |
| Avg prefill-heavy score | 25.01 |

These runs accumulate state. Cache placement, prefix-aware routing, prompt compaction, and decode-budget prediction matter because the same context gets reprocessed turn after turn.

## Policy model

The practical router is a small MLP over runtime metadata:

- prompt tokens
- completion tokens
- tool-call count
- prefix-present flag
- prompt/completion ratio
- workload class

Eval scores on a held-out split:

| Model | Accuracy | Macro-F1 |
|---|---:|---:|
| Metadata MLP | 87.5% | 0.8794 |

Two Qwen3-0.6B LoRA experiments and a Qwen3-4B LoRA smoke also ran. They are reported as-is in `RESULTS.md`. The takeaway from them: free-form generation of the policy name is not the right first objective for routing. A classifier or ranking head fits better.

## Hardware

- One Vast.ai RTX 3090, 24 GB VRAM
- Qwen/Qwen3-4B-AWQ (primary), Qwen/Qwen3-8B-AWQ (smoke)
- vLLM 0.21.0, SGLang 0.5.9

vLLM reported ~111,392 GPU KV-cache tokens and ~13.6x max concurrency at 8K context. SGLang reported ~108,035 KV-cache tokens in the tested configuration.

## Sources

- Qwen3-4B-AWQ: https://huggingface.co/Qwen/Qwen3-4B-AWQ
- SWE-bench: https://www.swebench.com/SWE-bench/guides/datasets/
- SWE-Hero OpenHands trajectories: https://huggingface.co/datasets/nvidia/SWE-Hero-openhands-trajectories
- vLLM: https://docs.vllm.ai/
- SGLang: https://sgl-project.github.io/
