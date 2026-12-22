#!/usr/bin/env python3
"""
Full BF16 fine-tuning of google/gemma-3-270m for Tajik keyboard-layout restoration
using the exact same dataset (ml/data/train_mix.jsonl, ml/data/val.jsonl).

Uses a compact prompt format suited for a base (non-instruct) 270M model:
    <input_text>\n=>\n<corrected_text><eos>
with loss computed ONLY on the corrected target tokens + <eos>.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import torch
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

DEFAULT_MODEL_ID = "google/gemma-3-270m"
SEP = "\n=>\n"


def format_prompt(user_text: str) -> str:
    return f"{user_text}{SEP}"


class GemmaTajikDataset(Dataset):
    def __init__(self, path: Path, tokenizer: Any, max_length: int = 384, limit: int = 0) -> None:
        self.samples: list[dict[str, list[int]]] = []
        skipped = 0
        lines = path.read_text(encoding="utf-8").splitlines()
        if limit > 0:
            lines = lines[:limit]

        bos = [tokenizer.bos_token_id] if tokenizer.bos_token_id is not None else []
        eos = [tokenizer.eos_token_id] if tokenizer.eos_token_id is not None else []

        for ln in lines:
            if not ln.strip():
                continue
            row = json.loads(ln)
            inp = row["messages"][1]["content"].strip()
            out = row["messages"][2]["content"].strip()

            prompt_ids = bos + tokenizer(format_prompt(inp), add_special_tokens=False)["input_ids"]
            target_ids = tokenizer(out, add_special_tokens=False)["input_ids"] + eos
            full_ids = prompt_ids + target_ids

            if len(full_ids) > max_length or not target_ids:
                skipped += 1
                continue

            labels = [-100] * len(prompt_ids) + target_ids
            self.samples.append({
                "input_ids": full_ids,
                "attention_mask": [1] * len(full_ids),
                "labels": labels,
            })

        print(f"[data] {path.name}: loaded {len(self.samples)} examples (skipped {skipped} > {max_length} tokens)")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int) -> dict[str, list[int]]:
        return self.samples[idx]


@dataclass
class DynamicPadCollator:
    pad_token_id: int

    def __call__(self, features: list[dict[str, list[int]]]) -> dict[str, torch.Tensor]:
        max_len = max(len(f["input_ids"]) for f in features)
        max_len = ((max_len + 7) // 8) * 8
        input_ids, attention_mask, labels = [], [], []
        for f in features:
            pad_n = max_len - len(f["input_ids"])
            input_ids.append(f["input_ids"] + [self.pad_token_id] * pad_n)
            attention_mask.append(f["attention_mask"] + [0] * pad_n)
            labels.append(f["labels"] + [-100] * pad_n)
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "attention_mask": torch.tensor(attention_mask, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--train-file", type=Path, default=Path("ml/data/train_mix.jsonl"))
    parser.add_argument("--val-file", type=Path, default=Path("ml/data/val.jsonl"))
    parser.add_argument("--output-dir", type=Path, default=Path("ml/outputs/gemma3-270m-tojmon"))
    parser.add_argument("--max-length", type=int, default=384)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument("--train-limit", type=int, default=0)
    parser.add_argument("--val-limit", type=int, default=300)
    parser.add_argument("--resume", type=str, default=None)
    args = parser.parse_args()

    t0 = time.perf_counter()
    print(f"CUDA: {torch.cuda.is_available()} | GPU: {torch.cuda.get_device_name(0)}")
    print(f"Loading model: {args.model_id}")

    tokenizer = AutoTokenizer.from_pretrained(args.model_id)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        args.model_id,
        dtype=torch.bfloat16,
        attn_implementation="eager",
    ).to("cuda")
    model.config.use_cache = False

    n_params = sum(p.numel() for p in model.parameters())
    print(f"Full fine-tuning params: {n_params:,}")

    train_ds = GemmaTajikDataset(args.train_file, tokenizer, max_length=args.max_length, limit=args.train_limit)
    val_ds = GemmaTajikDataset(args.val_file, tokenizer, max_length=args.max_length, limit=args.val_limit)

    eff_batch = args.batch_size * args.grad_accum
    steps_per_epoch = math.ceil(len(train_ds) / eff_batch)
    total_steps = args.max_steps if args.max_steps > 0 else int(steps_per_epoch * args.epochs)
    eval_steps = max(50, min(1000, total_steps // 6)) if total_steps > 50 else 20
    print(f"[plan] eff_batch={eff_batch} | total_steps={total_steps} | eval_steps={eval_steps}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    train_args = TrainingArguments(
        output_dir=str(args.output_dir / "checkpoints"),
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        lr_scheduler_type="cosine",
        warmup_steps=max(10, int(total_steps * 0.05)),
        weight_decay=0.01,
        bf16=True,
        tf32=True,
        optim="adamw_torch_fused",
        logging_steps=25,
        eval_strategy="steps",
        eval_steps=eval_steps,
        save_strategy="steps",
        save_steps=eval_steps,
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        report_to="none",
        dataloader_num_workers=2,
    )

    trainer = Trainer(
        model=model,
        args=train_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        data_collator=DynamicPadCollator(pad_token_id=tokenizer.pad_token_id),
    )

    trainer.train(resume_from_checkpoint=args.resume)

    model.save_pretrained(str(args.output_dir))
    tokenizer.save_pretrained(str(args.output_dir))
    elapsed = time.perf_counter() - t0
    print(f"\n=== TRAINING COMPLETE in {elapsed/60:.1f} min ===")
    print(f"Saved model to: {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
