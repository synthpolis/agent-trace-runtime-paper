# Benchmarks

## Research question

Can runtime policies cut time-to-final-answer and cost per completed agent task without lowering task success?

## What every run tracks

- solved task rate
- time-to-final-answer
- cost per solved task
- tool calls per solved task
- prompt tokens per solved task
- completion tokens per solved task
- cache-hit rate
- p95 latency
- replay determinism

## Benchmarks

### Generated trace bench

Fast iteration set: generated prompt / app / change tasks across coding, debugging, repo-search, research, and long-context.

- 720 synthetic traces
- policy-model avg latency: 11,323.55 ms → 8,175.38 ms
- improvement: 27.8%

### SWE-bench / SWE-bench Verified

Public software-engineering tasks. Used as prompt/app/change sources. Goal isn't to win SWE-bench with Qwen3-4B; the result is runtime behavior - for the same task stream, how much latency and token waste can policy routing remove?

### OpenHands / SWE-Hero trajectories

Public multi-turn agent runs. Used for trace-shape stats (turn counts, tool bursts, repeated prefixes) to ground the policy model in real loop structure rather than synthetic assumptions.

### AgentBench-style tool tasks

Public tool-using tasks beyond coding. Goal: show policy improvements across at least two non-coding task families.

## What "done" looks like

- public or synthetic data only
- deterministic replay
- real GPU numbers from a 3090
- baseline vs optimized policy
- task success held flat or improved
- 25%+ lower average time-to-final-answer
- p95 improvement, not just mean
- ablation across cache, compaction, decode prediction, policy model
- one chart that makes the result obvious

## Live RTX 3090 bench

With vLLM on 8000 and the proxy on 8081:

```bash
python3 script/run_live_proxy_benchmark.py
```

Compares:

- `unique-prefix` - every task has a distinct stable-context prefix.
- `shared-prefix` - tasks share the same stable preamble; the cache can reuse it.

First score to beat: naive unique-prefix average latency. Real score: p95 time-to-final-answer at equal max tokens.

## OpenHands shape report

```bash
python3 script/analyze_openhands_trajectories.py --limit 120
```

Writes `reports/openhands_trace_shapes.json`.
