#!/usr/bin/env python3
"""
Build the balanced, high-purity training mix (ml/data/train_mix.jsonl)
and a fixed held-out evaluation set (ml/data/test_eval.jsonl) including:
- Modern Tajik books, school textbooks, Wikipedia, web articles, poetry, capped classic
- Synthetic realistic mixed RU + TJ sentences (Russian untouched, Tajik degraded->restored!)
- Pure Russian identity guards (0 false positives!)
"""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

TAJIK_SPECIAL_RE = re.compile(r"[ғӣқӯҳҷҒӢҚӮҲҶ]")
TAJIK_TO_RU = str.maketrans(
    {
        "ғ": "г",
        "Ғ": "Г",
        "ӣ": "и",
        "Ӣ": "И",
        "қ": "к",
        "Қ": "К",
        "ӯ": "у",
        "Ӯ": "У",
        "ҳ": "х",
        "Ҳ": "Х",
        "ҷ": "ч",
        "Ҷ": "Ч",
    }
)

SYSTEM_PROMPT = (
    "Ты восстанавливаешь таджикский текст, набранный в русской раскладке. "
    "Заменяй только спорные буквы там, где ты уверен: "
    "г→ғ, и→ӣ, к→қ, у→ӯ, х→ҳ, ч→ҷ (и заглавные). "
    "Русские слова, числа, имена и пунктуацию сохраняй без изменений. "
    "Верни только исправленный текст без пояснений, комментариев и кавычек."
)

RU_SNIPPETS = [
    "Сегодня мы обсудили новый проект и договорились встретиться завтра утром.",
    "Погода в городе отличная, солнце светит ярко.",
    "Пожалуйста, проверьте документ перед отправкой и сохраните изменения.",
    "Вчера я прочитал интересную статью о развитии технологий.",
    "На совещании присутствовали руководители всех отделов.",
    "Спасибо за быстрый ответ, я обязательно передам информацию коллегам.",
    "Хорошая книга помогает лучше понять историю и культуру.",
    "По всем вопросам вы можете обратиться в службу поддержки.",
    "Работа выполнена аккуратно и точно в срок.",
    "Если возникнут трудности, напишите мне, и мы быстро найдём решение.",
    "Сейчас очень важно сохранить высокое качество данных.",
    "Мы планируем запустить обновление уже на следующей неделе.",
    "Привет, как дела?",
    "Короче, я всё проверил.",
    "В общем, всё работает отлично.",
    "Кстати, не забудь отправить файл.",
    "Честно говоря, это очень хороший результат.",
    "На самом деле задача довольно простая.",
    "Давай договоримся на вечер.",
    "Извини, я немного опоздаю.",
    "Хорошо, я тебя понял.",
    "Можно уточнить один момент?",
    "По-моему, так будет намного лучше.",
    "Я сейчас занят, отвечу позже.",
    "Обязательно посмотри этот вариант.",
    "Не забудь сделать резервную копию базы данных.",
    "Учитель объяснил новую тему очень понятно.",
    "Курс программирования начинается в понедельник.",
    "Этот алгоритм работает значительно быстрее на видеокарте.",
    "Настоящий договор вступает в силу с момента подписания.",
]

RU_CONNECTORS = [" ", ", а ", " — ", " ", ", и "]


def degrade_tajik(text: str, rng: random.Random, iy_prob: float = 0.08, partial_prob: float = 0.0) -> str:
    tokens = re.split(r"(\s+)", text)
    out = []
    for tok in tokens:
        if not tok or tok.isspace() or not TAJIK_SPECIAL_RE.search(tok):
            out.append(tok)
            continue
        if partial_prob > 0 and rng.random() < partial_prob:
            out.append(tok)
            continue
        if iy_prob > 0 and rng.random() < iy_prob:
            tok = re.sub(r"ӣ(?=[^\w]|$)", "й", tok)
            tok = re.sub(r"Ӣ(?=[^\w]|$)", "Й", tok)
        out.append(tok.translate(TAJIK_TO_RU))
    return "".join(out)


def make_row(inp: str, out: str, source: str, kind: str) -> dict[str, Any]:
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": inp},
            {"role": "assistant", "content": out},
        ],
        "source": source,
        "kind": kind,
    }


def make_mixed(tj_clean: str, rng: random.Random) -> tuple[str, str]:
    ru = rng.choice(RU_SNIPPETS)
    # Keep mixed example reasonably short
    if len(tj_clean) > 180:
        tj_clean = tj_clean.split(".")[0].strip() + "."
    conn = rng.choice(RU_CONNECTORS)
    tj_deg = degrade_tajik(tj_clean, rng, iy_prob=0.10, partial_prob=0.0)
    if rng.random() < 0.5:
        clean = f"{ru}{conn}{tj_clean}"
        dirty = f"{ru}{conn}{tj_deg}"
    else:
        clean = f"{tj_clean}{conn}{ru}"
        dirty = f"{tj_deg}{conn}{ru}"
    return dirty, clean


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("ml/data"))
    parser.add_argument("--target-train", type=int, default=42000, help="Целевой размер сбалансированного датасета")
    parser.add_argument("--eval-size", type=int, default=240, help="Размер быстрого честного теста до/после")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for ln in (args.data_dir / "train.jsonl").read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        by_kind[r["kind"]].append(r)

    for k in by_kind:
        rng.shuffle(by_kind[k])

    # Balanced composition prioritizing diversity & modern Tajik (no textbook dominance!)
    quotas = {
        "book": 13000,
        "textbook": 13000,
        "wiki": 8500,
        "poetry": 3000,
        "web": 2879,
        "classic": 1500,
    }

    selected: list[dict[str, Any]] = []
    # Also boost rare 'ғ' inside textbook/wiki quotas
    for kind, q in quotas.items():
        pool = by_kind.get(kind, [])
        if kind in ("textbook", "wiki") and len(pool) > q:
            gh = [r for r in pool if "ғ" in r["messages"][2]["content"].lower()]
            other = [r for r in pool if "ғ" not in r["messages"][2]["content"].lower()]
            take_gh = min(len(gh), q // 3)
            picked = gh[:take_gh] + other[: q - take_gh]
        else:
            picked = pool[:q]
        selected.extend(picked)

    # Synthetic realistic mixed RU + TJ sentences (so model never touches Russian words inside Tajik chat!)
    tj_for_mix = [r["messages"][2]["content"] for r in selected if r["kind"] in ("book", "web", "textbook") and len(r["messages"][2]["content"]) <= 180]
    rng.shuffle(tj_for_mix)
    mix_count = 2000
    for s in tj_for_mix[:mix_count]:
        dirty, clean = make_mixed(s, rng)
        if dirty != clean:
            selected.append(make_row(dirty, clean, "mixed_synth", "mixed_ru_tj"))

    # Pure Russian identity guards
    ru_guards = by_kind.get("identity_ru", [])
    selected.extend(ru_guards[:600])

    # Trim or keep right around target (actually keep full ~44k balanced mix or scale slightly if requested)
    rng.shuffle(selected)
    if args.target_train and len(selected) > args.target_train:
        selected = selected[: args.target_train]

    # Build a stratified held-out test_eval.jsonl from ml/data/test.jsonl (never seen in train!)
    test_by_kind: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ln in (args.data_dir / "test.jsonl").read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        test_by_kind[r["kind"]].append(r)

    eval_rows: list[dict[str, Any]] = []
    eval_quotas = {
        "textbook": 80,
        "book": 60,
        "wiki": 40,
        "poetry": 15,
        "web": 15,
        "classic": 10,
        "identity_ru": 10,
    }
    for k, q in eval_quotas.items():
        items = test_by_kind.get(k, [])
        rng.shuffle(items)
        eval_rows.extend(items[:q])

    # Also add 10 held-out mixed RU+TJ eval cases from test.jsonl Tajik sentences!
    test_tj_short = [
        r["messages"][2]["content"]
        for k in ("book", "textbook", "web")
        for r in test_by_kind.get(k, [])
        if len(r["messages"][2]["content"]) <= 150
    ]
    rng.shuffle(test_tj_short)
    for s in test_tj_short[:10]:
        dirty, clean = make_mixed(s, rng)
        if dirty != clean:
            eval_rows.append(make_row(dirty, clean, "mixed_eval", "mixed_ru_tj"))

    write_jsonl(args.data_dir / "train_mix.jsonl", selected)
    write_jsonl(args.data_dir / "test_eval.jsonl", eval_rows)

    print("=== train_mix.jsonl ===")
    print("Total:", len(selected), dict(Counter(r["kind"] for r in selected)))
    print("=== test_eval.jsonl ===")
    print("Total:", len(eval_rows), dict(Counter(r["kind"] for r in eval_rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
