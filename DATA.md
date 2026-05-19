# Data

## What's allowed

1. **Generated prompt / app / change tasks** built by `script/generate_synthetic_traces.py`. Safe to show, useful for explaining how a trace shape maps to a serving policy.
2. **Public software-engineering datasets**: SWE-bench (real public GitHub issues and patches), SWE-Hero / OpenHands trajectories (public agent runs), AgentBench-style traces.
3. **Metadata-only traces**: hashes, token counts, timings, routing decisions. Useful for measuring real runtime shape without storing content.

## What's not allowed

No private prompts, responses, messages, repo contents, or secrets. The proxy is built to log metadata only by default. Training files reject any row flagged as private.

## Public sources used

- SWE-bench datasets: https://www.swebench.com/SWE-bench/guides/datasets/
- SWE-Hero OpenHands trajectories: https://huggingface.co/datasets/nvidia/SWE-Hero-openhands-trajectories
- OpenHands trajectory collection: https://huggingface.co/collections/nebius/openhands-trajectories
- AgentBench: https://github.com/THUDM/AgentBench

## Pulling more

The generated set is enough to demo the dashboard. To sample more public tasks:

```bash
pip install datasets
python3 script/ingest_hf_agent_dataset.py --limit 200
```

The generated and public task files contain human-readable prompt/app/change text. The proxy trace file still defaults to metadata-only logging.
