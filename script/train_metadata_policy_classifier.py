#!/usr/bin/env python3
"""Train a tiny metadata-only runtime policy classifier."""

from __future__ import annotations

import argparse
import json
import math
import random
from collections import Counter
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

POLICIES = ["naive", "prefix-aware-routing", "prompt-compaction", "max-token-prediction"]
WORKLOADS = ["coding-edit", "test-debug", "repo-search", "research-synthesis", "long-context-review", "unknown"]


def read_rows(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            user = row["messages"][0]["content"]
            label = row["policy_label"]
            feats = {}
            for raw in user.splitlines():
                line = raw.strip()
                if line.startswith("- ") and ":" in line:
                    key, value = line[2:].split(":", 1)
                    feats[key.strip()] = value.strip()
            rows.append({"features": feats, "label": label})
    return rows


def num(value: str) -> float:
    try:
        return float(value)
    except Exception:
        return 0.0


def vectorize(row: dict) -> list[float]:
    feats = row["features"]
    prompt_tokens = num(feats.get("prompt_tokens_est", "0"))
    completion_tokens = num(feats.get("completion_tokens", "0"))
    tool_calls = num(feats.get("tool_call_count", "0"))
    prefix_present = 1.0 if feats.get("prefix_hash_present", "False") == "True" else 0.0
    workload = feats.get("workload", "unknown")
    vec = [
        math.log1p(prompt_tokens) / 10,
        math.log1p(completion_tokens) / 10,
        min(tool_calls, 10) / 10,
        prefix_present,
        math.log1p(prompt_tokens / max(completion_tokens, 1)) / 10,
    ]
    vec.extend([1.0 if workload == name else 0.0 for name in WORKLOADS])
    return vec


class PolicyMLP(nn.Module):
    def __init__(self, in_dim: int):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, len(POLICIES)),
        )

    def forward(self, x):
        return self.net(x)


def macro_f1(preds: list[int], labels: list[int]) -> float:
    scores = []
    for klass in range(len(POLICIES)):
        tp = sum(1 for p, y in zip(preds, labels) if p == klass and y == klass)
        fp = sum(1 for p, y in zip(preds, labels) if p == klass and y != klass)
        fn = sum(1 for p, y in zip(preds, labels) if p != klass and y == klass)
        precision = tp / max(tp + fp, 1)
        recall = tp / max(tp + fn, 1)
        scores.append(2 * precision * recall / max(precision + recall, 1e-9))
    return sum(scores) / len(scores)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/policy_sft_public.jsonl")
    parser.add_argument("--out", default="models/metadata-policy-classifier.pt")
    parser.add_argument("--report", default="reports/metadata_policy_classifier_report.json")
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    rows = read_rows(Path(args.data))
    random.shuffle(rows)
    split = int(len(rows) * 0.8)
    train_rows, eval_rows = rows[:split], rows[split:]
    x_train = torch.tensor([vectorize(row) for row in train_rows], dtype=torch.float32)
    y_train = torch.tensor([POLICIES.index(row["label"]) for row in train_rows], dtype=torch.long)
    x_eval = torch.tensor([vectorize(row) for row in eval_rows], dtype=torch.float32)
    y_eval = torch.tensor([POLICIES.index(row["label"]) for row in eval_rows], dtype=torch.long)

    counts = Counter(y_train.tolist())
    weights = torch.tensor([len(y_train) / max(counts.get(i, 1), 1) for i in range(len(POLICIES))], dtype=torch.float32)
    model = PolicyMLP(x_train.shape[1])
    opt = torch.optim.AdamW(model.parameters(), lr=2e-3)
    loss_fn = nn.CrossEntropyLoss(weight=weights)
    loader = DataLoader(TensorDataset(x_train, y_train), batch_size=64, shuffle=True)
    for _ in range(args.epochs):
        model.train()
        for xb, yb in loader:
            opt.zero_grad(set_to_none=True)
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()

    model.eval()
    with torch.no_grad():
        logits = model(x_eval)
        pred = logits.argmax(dim=-1)
    preds = pred.tolist()
    labels = y_eval.tolist()
    accuracy = sum(int(p == y) for p, y in zip(preds, labels)) / max(len(labels), 1)
    report = {
        "model": "metadata-mlp",
        "train_rows": len(train_rows),
        "eval_rows": len(eval_rows),
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1(preds, labels), 4),
        "label_counts": dict(Counter([row["label"] for row in rows])),
        "raw_personal_data_used": False,
        "policies": POLICIES,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    torch.save({"state_dict": model.state_dict(), "policies": POLICIES, "workloads": WORKLOADS}, args.out)
    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    Path(args.report).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
