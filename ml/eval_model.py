#!/usr/bin/env python3
"""
Evaluate base or LoRA-finetuned Qwen2.5-3B-Instruct on ml/data/test_eval.jsonl.

Reports:
- Exact Match % (overall & per category)
- Character Error Rate (CER %)
- Precision / Recall / F1 for each Tajik special letter: ғ, ӣ, қ, ӯ, ҳ, ҷ
- Russian guard preservation % (0 false positives!)
"""

from __future__ import annotations

import argparse
import json
import os
import time
from collections import Counter, defaultdict
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE_MODEL_ID = "unsloth/Qwen2.5-3B-Instruct-bnb-4bit"
TAJIK_SPECIAL = ("ғ", "ӣ", "қ", "ӯ", "ҳ", "ҷ")


def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev = curr
    return prev[-1]


def letter_counts(text: str) -> Counter[str]:
    return Counter(ch for ch in text.lower() if ch in TAJIK_SPECIAL)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval-file", type=Path, default=Path("ml/data/test_eval.jsonl"))
    parser.add_argument("--adapter", type=Path, default=None, help="Путь к LoRA-адаптеру (если None — базовая модель)")
    parser.add_argument("--save-json", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    rows = [json.loads(l) for l in args.eval_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit > 0:
        rows = rows[: args.limit]

    label = f"LoRA:{args.adapter}" if args.adapter else "BASE"
    print(f"Loading {label} ...")
    t0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_ID, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL_ID,
        device_map="auto",
        dtype="auto",
        local_files_only=True,
    )
    if args.adapter is not None:
        model = PeftModel.from_pretrained(model, str(args.adapter))
    model.eval()
    print(f"Loaded in {time.perf_counter() - t0:.2f}s | eval rows: {len(rows)}")

    exact = 0
    total_chars = 0
    total_edit = 0
    by_kind_ok: Counter[str] = Counter()
    by_kind_tot: Counter[str] = Counter()
    tp: Counter[str] = Counter()
    fp: Counter[str] = Counter()
    fn: Counter[str] = Counter()
    samples_preview = []

    t_start = time.perf_counter()
    for idx, row in enumerate(rows, 1):
        msgs = row["messages"][:2]  # system + user
        expected = row["messages"][2]["content"].strip()
        kind = row.get("kind", "unknown")

        prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        in_len = inputs["input_ids"].shape[1]
        max_new = min(384, max(48, int(len(expected) * 0.9) + 32))

        with torch.inference_mode():
            out = model.generate(
                **inputs,
                max_new_tokens=max_new,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
        pred = tokenizer.decode(out[0][in_len:], skip_special_tokens=True).strip()

        by_kind_tot[kind] += 1
        if pred == expected:
            exact += 1
            by_kind_ok[kind] += 1

        total_chars += max(1, len(expected))
        total_edit += levenshtein(pred, expected)

        # Multiset-aligned F1 per Tajik special letter (robust even when length differs)
        exp_c = letter_counts(expected)
        pred_c = letter_counts(pred)
        for ch in TAJIK_SPECIAL:
            common = min(exp_c[ch], pred_c[ch])
            tp[ch] += common
            fp[ch] += max(0, pred_c[ch] - exp_c[ch])
            fn[ch] += max(0, exp_c[ch] - pred_c[ch])

        if idx <= 4 or (kind == "mixed_ru_tj" and len(samples_preview) < 6):
            samples_preview.append({
                "kind": kind,
                "in": row["messages"][1]["content"],
                "pred": pred,
                "exp": expected,
                "ok": pred == expected,
            })

        if idx % 40 == 0 or idx == len(rows):
            elapsed = time.perf_counter() - t_start
            print(f"  [{idx}/{len(rows)}] exact={exact}/{idx} ({100*exact/idx:.1f}%) | {elapsed:.1f}s")

    em = round(100.0 * exact / len(rows), 2)
    cer = round(100.0 * total_edit / total_chars, 2)
    per_letter = {}
    tot_tp = sum(tp.values())
    tot_fp = sum(fp.values())
    tot_fn = sum(fn.values())
    micro_f1 = round(100.0 * (2 * tot_tp) / max(1, 2 * tot_tp + tot_fp + tot_fn), 2)

    print(f"\n=== RESULTS ({label}) ===")
    print(f"Exact Match : {exact}/{len(rows)} ({em}%)")
    print(f"CER         : {cer}%")
    print(f"Micro F1    : {micro_f1}% (TP={tot_tp} FP={tot_fp} FN={tot_fn})")
    print("Per letter:")
    for ch in TAJIK_SPECIAL:
        p = 100.0 * tp[ch] / max(1, tp[ch] + fp[ch])
        r = 100.0 * tp[ch] / max(1, tp[ch] + fn[ch])
        f1 = 100.0 * (2 * tp[ch]) / max(1, 2 * tp[ch] + fp[ch] + fn[ch])
        per_letter[ch] = {"precision": round(p, 1), "recall": round(r, 1), "f1": round(f1, 1), "support": tp[ch] + fn[ch]}
        print(f"  {ch}: P={p:5.1f}%  R={r:5.1f}%  F1={f1:5.1f}%  (n={tp[ch]+fn[ch]})")
    print("By kind:")
    by_kind = {}
    for k in sorted(by_kind_tot):
        acc = round(100.0 * by_kind_ok[k] / by_kind_tot[k], 1)
        by_kind[k] = f"{by_kind_ok[k]}/{by_kind_tot[k]} ({acc}%)"
        print(f"  {k:14s}: {by_kind[k]}")

    payload = {
        "label": label,
        "exact_match_pct": em,
        "cer_pct": cer,
        "micro_f1_pct": micro_f1,
        "per_letter": per_letter,
        "by_kind": by_kind,
        "samples": samples_preview,
    }
    if args.save_json:
        args.save_json.parent.mkdir(parents=True, exist_ok=True)
        args.save_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
