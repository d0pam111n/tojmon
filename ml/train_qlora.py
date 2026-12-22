#!/usr/bin/env python3
"""
QLoRA fine-tuning of unsloth/Qwen2.5-3B-Instruct-bnb-4bit for Tajik keyboard-layout restoration.

Optimized for RTX 4060 Laptop (8 GB VRAM):
- 4-bit NF4 base weights (loaded offline from HF cache)
- BF16 compute + gradient checkpointing + paged_adamw_8bit
- Assistant-only loss masking (loss computed ONLY on corrected Tajik output!)
- LoRA r=32, alpha=64 on ALL attention + MLP projections
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
logging.getLogger("kernels._internals.hf_hub").setLevel(logging.ERROR)

import torch
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
)

BASE_MODEL_ID = "unsloth/Qwen2.5-3B-Instruct-bnb-4bit"


class TajikRestorationDataset(Dataset):
    def __init__(self, path: Path, tokenizer: Any, max_length: int = 384, limit: int = 0) -> None:
        self.samples: list[dict[str, list[int]]] = []
        skipped = 0
        lines = path.read_text(encoding="utf-8").splitlines()
        if limit > 0:
            lines = lines[:limit]

        for ln in lines:
            if not ln.strip():
                continue
            row = json.loads(ln)
            msgs = row["messages"]
            prompt_text = tokenizer.apply_chat_template(
                msgs[:2], tokenize=False, add_generation_prompt=True
            )
            full_text = tokenizer.apply_chat_template(
                msgs, tokenize=False, add_generation_prompt=False
            )

            prompt_ids = tokenizer(prompt_text, add_special_tokens=False)["input_ids"]
            full_ids = tokenizer(full_text, add_special_tokens=False)["input_ids"]

            if len(full_ids) > max_length or len(prompt_ids) >= len(full_ids):
                skipped += 1
                continue

            labels = [-100] * len(prompt_ids) + full_ids[len(prompt_ids) :]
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
        # Round up to multiple of 8 for Tensor Core efficiency
        max_len = ((max_len + 7) // 8) * 8
        input_ids = []
        attention_mask = []
        labels = []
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
    parser.add_argument("--train-file", type=Path, default=Path("ml/data/train_mix.jsonl"))
    parser.add_argument("--val-file", type=Path, default=Path("ml/data/val.jsonl"))
    parser.add_argument("--output-dir", type=Path, default=Path("ml/outputs/qwen25-3b-tojmon"))
    parser.add_argument("--max-length", type=int, default=448)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--grad-accum", type=int, default=4)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-steps", type=int, default=-1)
    parser.add_argument("--train-limit", type=int, default=0)
    parser.add_argument("--lora-r", type=int, default=32)
    parser.add_argument("--lora-alpha", type=int, default=64)
    parser.add_argument("--val-limit", type=int, default=160)
    args = parser.parse_args()

    t0 = time.perf_counter()
    print(f"CUDA: {torch.cuda.is_available()} | GPU: {torch.cuda.get_device_name(0)}")
    print(f"Loading tokenizer & 4-bit base model: {BASE_MODEL_ID}")

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID, local_files_only=True)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        device_map="auto",
        dtype=torch.bfloat16,
        local_files_only=True,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)

    lora_cfg = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_alpha,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=[
            "q_proj",
            "k_proj",
            "v_proj",
            "o_proj",
            "gate_proj",
            "up_proj",
            "down_proj",
        ],
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    train_ds = TajikRestorationDataset(args.train_file, tokenizer, max_length=args.max_length, limit=args.train_limit)
    val_ds = TajikRestorationDataset(args.val_file, tokenizer, max_length=args.max_length, limit=args.val_limit)

    steps_per_epoch = math.ceil(len(train_ds) / (args.batch_size * args.grad_accum))
    total_steps = args.max_steps if args.max_steps > 0 else int(steps_per_epoch * args.epochs)
    print(f"[plan] eff_batch={args.batch_size * args.grad_accum} | total_steps={total_steps}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    eval_steps = max(50, min(100, total_steps // 4)) if total_steps > 50 else 20

    train_args = TrainingArguments(
        output_dir=str(args.output_dir / "checkpoints"),
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        learning_rate=args.lr,
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        lr_scheduler_type="cosine",
        warmup_steps=max(2, int(total_steps * 0.05)),
        weight_decay=0.01,
        bf16=True,
        tf32=True,
        optim="paged_adamw_8bit",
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

    trainer.train()

    # Save best LoRA adapter cleanly to output_dir
    model.save_pretrained(str(args.output_dir))
    tokenizer.save_pretrained(str(args.output_dir))
    elapsed = time.perf_counter() - t0
    print(f"\n=== TRAINING COMPLETE in {elapsed/60:.1f} min ===")
    print(f"Saved adapter to: {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
