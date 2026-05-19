# Goal

Build a small GPU-first lab that records agent traces, replays them under different serving policies, and shows where runtime decisions can improve latency or cost without changing model weights.

The premise: agent workloads have repeated prefixes, long context state, tool-call bursts, retries, and prefill spikes. Chat-style serving ignores most of those properties. A trace-aware serving layer can do better.

## Hardware

One rented Vast.ai RTX 3090 with 24 GB VRAM, ~805 GB/s memory bandwidth, Xeon Gold 6138, CUDA 13.2, 32 GB root disk. Connect with:

```bash
ssh -i ~/.ssh/your_key -p PORT root@HOST -L 8080:localhost:8080
```

A local laptop drives the run.

## Stack

- vLLM and SGLang for serving (both behind their OpenAI-compatible APIs).
- `transformers`, `datasets`, `peft`, `trl`, `bitsandbytes` for adapter training.
- LMCache for KV-cache experiments if it fits.

## Model

Start with `Qwen/Qwen3-4B-AWQ`: official Qwen, 4-bit AWQ, 32K native context, runs on a 3090 with room for KV cache. Move to `Qwen/Qwen3-8B` or an 8B AWQ variant after baseline. Skip 14B+ and 128K context on 24 GB VRAM - KV management dominates the run before any benchmark exists. For training, use QLoRA/LoRA, not full fine-tunes.

## What the policy model learns

Given request metadata (prompt and completion token counts, prior tool calls, prefix hashes, latency and cache history), predict:

- cacheable span
- prefix-reuse key
- expected output length
- prefill-heavy vs decode-heavy class
- tool-loop likelihood
- prompt compaction decision
- small/large model route
- batch vs isolate

Labels come from replay. Whichever policy produced the lowest latency at the same task outcome becomes the supervised target.

## Three pieces

1. `trace-proxy` - OpenAI-compatible proxy that records hashes, token counts, timings, and routing decisions, then forwards to vLLM or SGLang.
2. `trace-replay` - deterministic harness that replays the same corpus through naive forwarding, exact-prefix cache, prefix-aware routing, prompt compaction, max-token prediction, small/large routing, and policy-model routing.
3. `trace-dashboard` - web view showing TTFT, tokens/sec, p50/p95 latency, prompt/completion tokens, cache-hit rate, VRAM pressure, task outcome, and baseline-vs-policy improvement.

## What done looks like

A repo, a dashboard, an anonymized trace schema, RTX 3090 vLLM/SGLang baselines, a trained policy adapter, and one chart showing lower time-to-final-answer (or lower cost per task) without hurting task success. Title: *Agent Traces Are Not Chat: A Benchmark for Runtime Policy Optimization.*
