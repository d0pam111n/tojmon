#!/usr/bin/env python3
"""
Evaluate base or fine-tuned google/gemma-3-270m on ml/data/test_eval.jsonl.
Uses the exact same metrics as eval_model.py for a fair apples-to-apples comparison
against Qwen2.5-3B-Instruct LoRA.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

TAJIK_SPECIAL = ("ғ", "ӣ", "қ", "ӯ", "ҳ", "ҷ")
SEP = "\n=>\n"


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
    parser.add_argument("--model-path", default="ml/outputs/gemma3-270m-tojmon")
    parser.add_argument("--eval-file", type=Path, default=Path("ml/data/test_eval.jsonl"))
    parser.add_argument("--save-json", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    rows = [json.loads(l) for l in args.eval_file.read_text(encoding="utf-8").splitlines() if l.strip()]
    if args.limit > 0:
        rows = rows[: args.limit]

    print(f"Loading {args.model_path} ...")
    t0 = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.model_path)
    model = AutoModelForCausalLM.from_pretrained(
        args.model_path,
        dtype=torch.bfloat16,
        attn_implementation="eager",
    ).to("cuda")
    model.eval()
    print(f"Loaded in {time.perf_counter() - t0:.2f}s | eval rows: {len(rows)}")

    exact = 0
    total_chars = 0
    total_edit = 0
    by_kind_ok: Counter[str] = Counter()
    by_kind_tot: Counter[str] = Counter()
    tp, fp, fn = Counter(), Counter(), Counter()
    samples = []

    t_start = time.perf_counter()
    for idx, row in enumerate(rows, 1):
        inp = row["messages"][1]["content"].strip()
        expected = row["messages"][2]["content"].strip()
        kind = row.get("kind", "unknown")

        prompt = f"{inp}{SEP}"
        inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
        in_len = inputs["input_ids"].shape[1]
        max_new = min(384, max(48, int(len(expected) * 0.9) + 32))

        with torch.inference_mode():
            out = model.generate(
                **inputs,
                max_new_tokens=max_new,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
                eos_token_id=tokenizer.eos_token_id,
            )
        pred = tokenizer.decode(out[0][in_len:], skip_special_tokens=True).strip()
        # Safety trim in case base model emits another separator
        if SEP.strip() in pred:
            pred = pred.split(SEP.strip())[0].strip()

        by_kind_tot[kind] += 1
        if pred == expected:
            exact += 1
            by_kind_ok[kind] += 1

        total_chars += max(1, len(expected))
        total_edit += levenshtein(pred, expected)

        exp_c = letter_counts(expected)
        pred_c = letter_counts(pred)
        for ch in TAJIK_SPECIAL:
            common = min(exp_c[ch], pred_c[ch])
            tp[ch] += common
            fp[ch] += max(0, pred_c[ch] - exp_c[ch])
            fn[ch] += max(0, exp_c[ch] - pred_c[ch])

        if idx <= 4 or (kind == "mixed_ru_tj" and len(samples) < 6):
            samples.append({
                "kind": kind,
                "in": inp,
                "pred": pred,
                "exp": expected,
                "ok": pred == expected,
            })

        if idx % 60 == 0 or idx == len(rows):
            print(f"  [{idx}/{len(rows)}] exact={exact}/{idx} ({100*exact/idx:.1f}%) | {time.perf_counter()-t_start:.1f}s")

    em = round(100.0 * exact / len(rows), 2)
    cer = round(100.0 * total_edit / total_chars, 2)
    tot_tp, tot_fp, tot_fn = sum(tp.values()), sum(fp.values()), sum(fn.values())
    micro_f1 = round(100.0 * (2 * tot_tp) / max(1, 2 * tot_tp + tot_fp + tot_fn), 2)

    print(f"\n=== RESULTS ({args.model_path}) ===")
    print(f"Exact Match : {exact}/{len(rows)} ({em}%)")
    print(f"CER         : {cer}%")
    print(f"Micro F1    : {micro_f1}% (TP={tot_tp} FP={tot_fp} FN={tot_fn})")
    per_letter = {}
    for ch in TAJIK_SPECIAL:
        p = 100.0 * tp[ch] / max(1, tp[ch] + fp[ch])
        r = 100.0 * tp[ch] / max(1, tp[ch] + fn[ch])
        f1 = 100.0 * (2 * tp[ch]) / max(1, 2 * tp[ch] + fp[ch] + fn[ch])
        per_letter[ch] = {"precision": round(p, 1), "recall": round(r, 1), "f1": round(f1, 1), "support": tp[ch] + fn[ch]}
        print(f"  {ch}: P={p:5.1f}%  R={r:5.1f}%  F1={f1:5.1f}%  (n={tp[ch]+fn[ch]})")
    by_kind = {}
    for k in sorted(by_kind_tot):
        acc = round(100.0 * by_kind_ok[k] / by_kind_tot[k], 1)
        by_kind[k] = f"{by_kind_ok[k]}/{by_kind_tot[k]} ({acc}%)"
        print(f"  {k:14s}: {by_kind[k]}")

    payload = {
        "label": args.model_path,
        "exact_match_pct": em,
        "cer_pct": cer,
        "micro_f1_pct": micro_f1,
        "per_letter": per_letter,
        "by_kind": by_kind,
        "samples": samples,
    }
    if args.save_json:
        args.save_json.parent.mkdir(parents=True, exist_ok=True)
        args.save_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
