#!/usr/bin/env python3
"""Fine-tune a small Qwen runtime policy adapter on public-only rows."""

from __future__ import annotations

import argparse
import json
import random
from dataclasses import dataclass
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from torch.utils.data import DataLoader
from transformers import AutoModelForCausalLM, AutoTokenizer


POLICIES = ["naive", "prefix-aware-routing", "prompt-compaction", "max-token-prediction"]


def load_rows(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("source_is_private") is True:
                continue
            rows.append(row)
    return rows


def row_prompt(row: dict) -> tuple[str, str]:
    user = row["messages"][0]["content"]
    answer = row["messages"][1]["content"].strip()
    return user + "\n\nPolicy:", answer


@dataclass
class Collator:
    tokenizer: AutoTokenizer
    max_length: int

    def __call__(self, rows: list[dict]) -> dict[str, torch.Tensor]:
        input_ids = []
        labels = []
        for row in rows:
            prompt, answer = row_prompt(row)
            prompt_ids = self.tokenizer(prompt, add_special_tokens=True).input_ids
            answer_ids = self.tokenizer(" " + answer + self.tokenizer.eos_token, add_special_tokens=False).input_ids
            ids = (prompt_ids + answer_ids)[: self.max_length]
            label = ([-100] * len(prompt_ids) + answer_ids)[: self.max_length]
            input_ids.append(torch.tensor(ids, dtype=torch.long))
            labels.append(torch.tensor(label, dtype=torch.long))

        max_len = max(len(x) for x in input_ids)
        pad_id = self.tokenizer.pad_token_id
        batch_ids = torch.full((len(rows), max_len), pad_id, dtype=torch.long)
        batch_labels = torch.full((len(rows), max_len), -100, dtype=torch.long)
        attention = torch.zeros((len(rows), max_len), dtype=torch.long)
        for i, ids in enumerate(input_ids):
            batch_ids[i, : len(ids)] = ids
            batch_labels[i, : len(labels[i])] = labels[i]
            attention[i, : len(ids)] = 1
        return {"input_ids": batch_ids, "attention_mask": attention, "labels": batch_labels}


def predict(model, tokenizer, prompt: str, device: str) -> str:
    inputs = tokenizer(prompt + "\n\nPolicy:", return_tensors="pt", truncation=True, max_length=768).to(device)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=10, do_sample=False, pad_token_id=tokenizer.pad_token_id)
    text = tokenizer.decode(out[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True).strip().lower()
    for policy in POLICIES:
        if policy in text:
            return policy
    return text.split()[0] if text else ""


def evaluate(model, tokenizer, rows: list[dict], device: str, limit: int = 80) -> dict:
    sample = rows[:limit]
    correct = 0
    per_label = {policy: {"correct": 0, "total": 0} for policy in POLICIES}
    examples = []
    for row in sample:
        prompt, expected = row_prompt(row)
        got = predict(model, tokenizer, prompt, device)
        expected = expected.strip()
        ok = got == expected
        correct += int(ok)
        if expected in per_label:
            per_label[expected]["total"] += 1
            per_label[expected]["correct"] += int(ok)
        if len(examples) < 8:
            examples.append({"expected": expected, "predicted": got, "ok": ok})
    return {
        "count": len(sample),
        "accuracy": round(correct / max(len(sample), 1), 4),
        "per_label": per_label,
        "examples": examples,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/policy_sft_public.jsonl")
    parser.add_argument("--model", default="Qwen/Qwen3-0.6B")
    parser.add_argument("--out", default="models/policy-qwen3-0.6b-lora")
    parser.add_argument("--report", default="reports/policy_lora_train_report.json")
    parser.add_argument("--max-steps", type=int, default=80)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--eval-limit", type=int, default=80)
    args = parser.parse_args()

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    rows = load_rows(Path(args.data))
    random.shuffle(rows)
    split = max(1, int(len(rows) * 0.85))
    train_rows = rows[:split]
    eval_rows = rows[split:]

    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.float16 if device == "cuda" else torch.float32,
        trust_remote_code=True,
    ).to(device)

    lora = LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    before = evaluate(model, tokenizer, eval_rows, device, limit=args.eval_limit)
    loader = DataLoader(
        train_rows,
        batch_size=args.batch_size,
        shuffle=True,
        collate_fn=Collator(tokenizer=tokenizer, max_length=768),
    )
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    model.train()
    step = 0
    total_loss = 0.0
    opt.zero_grad(set_to_none=True)
    while step < args.max_steps:
        for batch in loader:
            batch = {k: v.to(device) for k, v in batch.items()}
            out = model(**batch)
            loss = out.loss / args.grad_accum
            loss.backward()
            total_loss += float(loss.detach().cpu()) * args.grad_accum
            if (step + 1) % args.grad_accum == 0:
                opt.step()
                opt.zero_grad(set_to_none=True)
            step += 1
            if step >= args.max_steps:
                break

    model.eval()
    after = evaluate(model, tokenizer, eval_rows, device, limit=args.eval_limit)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)

    report = {
        "base_model": args.model,
        "adapter_path": str(out_dir),
        "train_rows": len(train_rows),
        "eval_rows": len(eval_rows),
        "max_steps": args.max_steps,
        "avg_train_loss": round(total_loss / max(step, 1), 4),
        "before": before,
        "after": after,
        "raw_personal_data_used": False,
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
