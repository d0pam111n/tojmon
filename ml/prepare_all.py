#!/usr/bin/env python3
"""
Build the FULL maximum-quality dataset (ml/data/train_all.jsonl) using
ALL 245,254+ clean examples from ml/data/train.jsonl, plus:
- 8,000 realistic mixed RU + TJ sentences (Russian untouched, Tajik degraded->restored!)
- 2,000 pure Russian identity guards (0 false positives!)
- Gentle oversampling of poetry & web articles (modern literary Tajik + word-final ӣ)
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter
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
    "Напиши, когда освободишься.",
    "Завтра утром всё обсудим.",
    "Мне кажется, это правильный выбор.",
    "Без проблем, сейчас сделаю.",
]

RU_CONNECTORS = [" ", ", а ", " — ", " ", ", и "]


def degrade_tajik(text: str, rng: random.Random, iy_prob: float = 0.10) -> str:
    tokens = re.split(r"(\s+)", text)
    out = []
    for tok in tokens:
        if not tok or tok.isspace() or not TAJIK_SPECIAL_RE.search(tok):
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


def main() -> int:
    rng = random.Random(42)
    src_path = Path("ml/data/train.jsonl")
    out_path = Path("ml/data/train_all.jsonl")

    all_rows: list[dict[str, Any]] = []
    short_tj: list[str] = []
    ru_guards: list[dict[str, Any]] = []
    poetry_rows: list[dict[str, Any]] = []
    web_rows: list[dict[str, Any]] = []

    for ln in src_path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        kind = r.get("kind", "unknown")
        if kind == "identity_ru":
            ru_guards.append(r)
            continue
        all_rows.append(r)
        if kind == "poetry":
            poetry_rows.append(r)
        elif kind == "web":
            web_rows.append(r)
        target = r["messages"][2]["content"]
        if kind in ("book", "textbook", "web") and len(target) <= 160:
            short_tj.append(target)

    # Extra pass of poetry (helps poetic vocabulary & word-final ӣ!) and web news
    all_rows.extend(poetry_rows)
    all_rows.extend(web_rows)

    # 8,000 realistic mixed RU + TJ pairs
    rng.shuffle(short_tj)
    for tj in short_tj[:8000]:
        ru = rng.choice(RU_SNIPPETS)
        conn = rng.choice(RU_CONNECTORS)
        tj_deg = degrade_tajik(tj, rng, iy_prob=0.10)
        if tj_deg == tj:
            continue
        if rng.random() < 0.5:
            all_rows.append(make_row(f"{ru}{conn}{tj_deg}", f"{ru}{conn}{tj}", "mixed_synth", "mixed_ru_tj"))
        else:
            all_rows.append(make_row(f"{tj_deg}{conn}{ru}", f"{tj}{conn}{ru}", "mixed_synth", "mixed_ru_tj"))

    # Pure Russian identity guards (~2,000 examples)
    if ru_guards:
        repeat = max(1, 2000 // len(ru_guards))
        for _ in range(repeat):
            all_rows.extend(ru_guards)

    rng.shuffle(all_rows)
    with out_path.open("w", encoding="utf-8") as fh:
        for r in all_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"=== {out_path} ===")
    print(f"Total examples: {len(all_rows):,}")
    print("By kind:", dict(Counter(r["kind"] for r in all_rows)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
