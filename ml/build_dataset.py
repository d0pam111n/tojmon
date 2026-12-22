#!/usr/bin/env python3
"""
High-purity dataset builder for Tojmon (Qwen2.5-3B-Instruct QLoRA).

Sources:
1. ml/data/local_raw.jsonl    (clean + Legacy A/B decoded books & poetry from ml/raw/)
2. ml/data/web_scraped.jsonl  (modern articles & poetry from donish.su, khovar.tj)
3. ml/data/tajik_wiki.parquet (clean diverse Tajik Wikipedia articles, stubs excluded)

Strict quality filters applied to EVERY row:
- Reject stray legacy/foreign Cyrillic chars (њ, љ, ќ, ѓ, ї, ў, і, ѕ, є, etc.)
- Reject mixed Latin/Cyrillic homoglyphs inside a single word (e.g. "aввали", "Kаcеpo")
- Reject bibliography/catalog lines (//, ISBN, Муҳаррир, Мураттиб, С.12-20, – 48 с.)
- Reject SEO keyword-stuffing & social CTAs (дар ин мақола, обуна шавед, ©, 2026 маълумот)
- Reject spaced-out headings ("М у н д а р и ҷ а"), leading list numbers, TOC dot leaders
- Reject archaic "ҳеч" (modern Tajik standard is "ҳеҷ") so we don't confuse ч/ҷ
- Reject excessive digits, broken punctuation (,, / ..), unbalanced quotes/parens
- Reject Russian-village stubs & template pages from Tajik Wikipedia
- Deduplicate globally (case-insensitive blake2b hash)

Saves:
- ml/data/train.jsonl
- ml/data/val.jsonl
- ml/data/test.jsonl
- ml/data/dataset_report.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

TAJIK_SPECIAL = ("ғ", "ӣ", "қ", "ӯ", "ҳ", "ҷ")
TAJIK_SPECIAL_RE = re.compile(r"[ғӣқӯҳҷҒӢҚӮҲҶ]")
STRAY_BAD_RE = re.compile(r"[њЊљЉќЌѓЃїЇўЎіІѕЅєЄџЏјЈћЋђЂ\[\]{}^~`_|\\<>@#*¬¦¤§©®™•▪]")
MIXED_LAT_CYR_RE = re.compile(r"[а-яёғӣқӯҳҷ][a-z]|[a-z][а-яёғӣқӯҳҷ]", re.I)
BIBLIO_RE = re.compile(
    r"//|ISBN|саҳ\.|с\.\s*\d+\s*[-–—]\s*\d+|С\.\s*\d|[-–—]\s*\d+\s*с\.|"
    r"\bМуҳаррир\b|\bМураттиб\b|\bКитобнома\b|\bНашриёт\b|Сборник науч|"
    r"Душанбе,\s*\d{4}\.\s*[-–—]\s*\d|№\s*\d",
    re.I,
)
SEO_CTA_RE = re.compile(
    r"дар ин ма[қк]ола|маълумот дар бораи|лайлатул|202[456]\s+маълумот|"
    r"обуна\s+шавед|телеграм|ба\s+канал|дар\s+сомонаи|хондани\s+мақола|"
    r"https?://|www\.|\.tj\b|\.su\b|\.ru\b|\.com\b",
    re.I,
)
LEADING_NUM_RE = re.compile(r"^\s*\d+[.)\s]\s*\d*[.)]?")
MISSING_SPACE_NUM_DOT_RE = re.compile(r"\d+\.[А-ЯЁҒӢҚӮҲҶ]")
SPACED_LETTERS_RE = re.compile(r"(?:\b[а-яёғӣқӯҳҷ]\s+){4,}", re.I)
ARCHAIC_HECH_RE = re.compile(r"\bҳеч\b", re.I)
DOUBLE_PUNCT_RE = re.compile(r"[,;:]{2,}|\.{4,}")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+(?=[А-ЯЁҒӢҚӮҲҶ«\"„(])")

WIKI_STUB_RE = re.compile(
    r"яке аз маҳаллаҳои аҳолинишини Федератсияи Русия|"
    r"дар ҳайати ноҳияи .+?, ки дар вилояти .+?,? қарор дорад|"
    r"дар бораи ин .+?\s*—?\s*нопурра|"
    r"аҳолиаш то .+?\s+нафар аст|"
    r"мақолаи хурд дар бораи",
    re.I,
)

# Also skip pure bibliographic catalog PDFs
SKIP_LOCAL_SOURCES = {
    "kitobkhon-net-gulzori-gulnazar-kitobnomai-sharhih.pdf",
    "kitobkhon-net-karomatullo-olimov-kitobnomai-sharh.pdf",
}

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


def normalize_clean(text: str) -> str:
    text = text.replace("\u045e", "ӯ").replace("\u040e", "Ӯ")
    text = text.replace("\u00a0", " ").replace("\xad", "")
    text = re.sub(r"[\u200b-\u200f\ufeff]", "", text)
    # Collapse double dots inside non-ellipsis text carefully? Only collapse spaces.
    text = "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n"))
    return text.strip()


def reject_reason(s: str, is_poetry: bool = False) -> str | None:
    if not s or not TAJIK_SPECIAL_RE.search(s):
        return "no_tajik_special"
    if STRAY_BAD_RE.search(s):
        return "stray_bad_char"
    if MIXED_LAT_CYR_RE.search(s):
        return "mixed_latin_cyrillic"
    if BIBLIO_RE.search(s):
        return "bibliography"
    if SEO_CTA_RE.search(s):
        return "seo_or_cta"
    if SPACED_LETTERS_RE.search(s):
        return "spaced_letters"
    if ARCHAIC_HECH_RE.search(s):
        return "archaic_hech"
    if DOUBLE_PUNCT_RE.search(s):
        return "double_punct"
    if s.count("«") != s.count("»") or s.count("(") != s.count(")"):
        return "unbalanced_delims"
    if is_poetry:
        if len(s) < 25 or len(s) > 360:
            return "length"
        if sum(c.isdigit() for c in s) > 4:
            return "digits"
        return None

    if len(s) < 30 or len(s) > 360:
        return "length"
    if LEADING_NUM_RE.search(s) or MISSING_SPACE_NUM_DOT_RE.search(s):
        return "list_or_verse_num"
    if sum(c.isdigit() for c in s) > len(s) * 0.12:
        return "digits"
    if sum(1 for c in s if "a" <= c.lower() <= "z") > len(s) * 0.04:
        return "latin_ratio"
    if len(s.split()) < 5:
        return "too_few_words"
    # Reject trailing bibliography years like ", 2005."
    if re.search(r",\s*(?:19|20)\d{2}\.$", s):
        return "trailing_year"
    # Reject sentences with too many uppercase letters (headings)
    alphas = [c for c in s if c.isalpha()]
    if alphas and sum(1 for c in alphas if c.isupper()) > len(alphas) * 0.45:
        return "all_caps_like"
    return None


def degrade_text(
    text: str,
    rng: random.Random,
    partial_prob: float = 0.0,
    iy_as_y_prob: float = 0.08,
) -> str:
    tokens = re.split(r"(\s+)", text)
    out: list[str] = []
    for tok in tokens:
        if not tok or tok.isspace() or not TAJIK_SPECIAL_RE.search(tok):
            out.append(tok)
            continue
        if partial_prob > 0 and rng.random() < partial_prob:
            out.append(tok)
            continue
        if iy_as_y_prob > 0 and rng.random() < iy_as_y_prob:
            tok = re.sub(r"ӣ(?=[^\w]|$)", "й", tok)
            tok = re.sub(r"Ӣ(?=[^\w]|$)", "Й", tok)
        out.append(tok.translate(TAJIK_TO_RU))
    return "".join(out)


def make_example(inp: str, out: str, source: str, kind: str) -> dict[str, Any]:
    return {
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": inp},
            {"role": "assistant", "content": out},
        ],
        "source": source,
        "kind": kind,
    }


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("ml/data"))
    parser.add_argument("--max-wiki", type=int, default=25000)
    parser.add_argument("--max-tabari", type=int, default=5000)
    parser.add_argument("--val-size", type=int, default=1000)
    parser.add_argument("--test-size", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    seen: set[str] = set()
    rejected: Counter[str] = Counter()
    pool: list[tuple[str, str, str]] = []

    def try_add(text: str, source: str, kind: str) -> bool:
        t = normalize_clean(text)
        reason = reject_reason(t, is_poetry=(kind == "poetry"))
        if reason is not None:
            rejected[reason] += 1
            return False
        h = hashlib.blake2b(t.lower().encode("utf-8"), digest_size=12).hexdigest()
        if h in seen:
            rejected["duplicate"] += 1
            return False
        seen.add(h)
        pool.append((t, source, kind))
        return True

    # 1. Local books & poetry (excluding bibliographic catalog PDFs)
    local_path = args.data_dir / "local_raw.jsonl"
    tabari_buf: list[tuple[str, str, str]] = []
    if local_path.exists():
        for ln in local_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            src = r.get("source", "local")
            if src in SKIP_LOCAL_SOURCES:
                rejected["skipped_catalog_pdf"] += 1
                continue
            kind = r.get("kind", "book")
            if "tafsiri-tabari" in src:
                tabari_buf.append((r["text"], src, "classic"))
            else:
                try_add(r["text"], src, kind)

    rng.shuffle(tabari_buf)
    tabari_added = 0
    for text, src, kind in tabari_buf:
        if tabari_added >= args.max_tabari:
            break
        if try_add(text, src, kind):
            tabari_added += 1

    # 2. Scraped modern articles & poetry
    web_path = args.data_dir / "web_scraped.jsonl"
    if web_path.exists():
        for ln in web_path.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            try_add(r["text"], r.get("source", "web"), r.get("kind", "web"))

    # 3. Tajik Wikipedia (prioritize rich non-stub articles, boost rare 'ғ' slightly)
    wiki_path = args.data_dir / "tajik_wiki.parquet"
    wiki_added = 0
    if wiki_path.exists():
        table = pq.read_table(str(wiki_path))
        contents = table["content"].to_pylist()
        indices = list(range(len(contents)))
        rng.shuffle(indices)

        # Pass 1: collect up to 6,000 sentences rich in 'ғ' (the rarest letter!)
        for idx in indices:
            if wiki_added >= min(6000, args.max_wiki // 3):
                break
            art = contents[idx]
            if not isinstance(art, str) or len(art) < 600 or "ғ" not in art.lower():
                continue
            if WIKI_STUB_RE.search(art):
                continue
            art_norm = re.sub(r"\s+", " ", art.replace("\u045e", "ӯ").replace("\u040e", "Ӯ")).strip()
            sents = [s for s in SENTENCE_SPLIT_RE.split(art_norm) if "ғ" in s.lower()]
            rng.shuffle(sents)
            for s in sents[:2]:
                if try_add(s, "tajik_wiki", "wiki"):
                    wiki_added += 1
                    break

        # Pass 2: diverse general articles across all 6 letters
        for idx in indices:
            if wiki_added >= args.max_wiki:
                break
            art = contents[idx]
            if not isinstance(art, str) or len(art) < 600:
                continue
            if WIKI_STUB_RE.search(art):
                continue
            art_norm = re.sub(r"\s+", " ", art.replace("\u045e", "ӯ").replace("\u040e", "Ӯ")).strip()
            sents = SENTENCE_SPLIT_RE.split(art_norm)
            rng.shuffle(sents)
            taken = 0
            for s in sents:
                if taken >= 2 or wiki_added >= args.max_wiki:
                    break
                if try_add(s, "tajik_wiki", "wiki"):
                    wiki_added += 1
                    taken += 1

    rng.shuffle(pool)
    test_size = args.test_size
    val_size = args.val_size
    raw_test = pool[:test_size]
    raw_val = pool[test_size : test_size + val_size]
    raw_train = pool[test_size + val_size :]

    def convert_split(items: list[tuple[str, str, str]], is_train: bool) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for text, src, kind in items:
            partial = 0.15 if (is_train and rng.random() < 0.10) else 0.0
            iy_prob = 0.10 if is_train else 0.0
            degraded = degrade_text(text, rng, partial_prob=partial, iy_as_y_prob=iy_prob)
            if degraded != text:
                out.append(make_example(degraded, text, src, kind))
        return out

    train_rows = convert_split(raw_train, is_train=True)
    val_rows = convert_split(raw_val, is_train=False)
    test_rows = convert_split(raw_test, is_train=False)

    # Russian identity guards (so mixed RU+TJ or pure RU text is NEVER corrupted)
    ru_guards = [
        "Сегодня мы обсудили новый проект и договорились встретиться завтра утром.",
        "Погода в городе отличная, солнце светит ярко и дует лёгкий ветер.",
        "Пожалуйста, проверьте документ перед отправкой и сохраните изменения.",
        "Этот алгоритм работает значительно быстрее на современной видеокарте.",
        "Вчера я прочитал интересную статью о развитии нейронных сетей и машинного обучения.",
        "На совещании присутствовали руководители всех отделов компании.",
        "Необходимо обновить зависимости и запустить все автоматические тесты.",
        "Спасибо за быстрый ответ, я обязательно передам информацию коллегам.",
        "Курс программирования начинается в понедельник ровно в девять часов утра.",
        "Настоящий договор вступает в силу с момента его подписания обеими сторонами.",
        "Каждый человек имеет право на свободный доступ к информации и образованию.",
        "После завершения обучения модель нужно проверить на отложенной тестовой выборке.",
        "Учитель объяснил новую тему очень понятно, и все ученики легко справились с заданием.",
        "В прошлом году компания запустила новый сервис для обработки больших объёмов данных.",
        "Хорошая книга помогает лучше понять историю, культуру и обычаи разных народов.",
        "По всем вопросам вы можете обратиться в службу поддержки в рабочее время.",
        "Через неделю состоится конференция, посвящённая современным веб-технологиям.",
        "Не забудьте сделать резервную копию базы данных перед обновлением системы.",
        "Работа выполнена аккуратно, точно в срок и соответствует всем требованиям.",
        "Если возникнут трудности, напишите мне, и мы быстро найдём решение.",
    ]
    for sent in ru_guards:
        for _ in range(40):
            train_rows.append(make_example(sent, sent, "ru_guard", "identity_ru"))
    # Include 10 Russian guard sentences in test as well to verify 0 false positives!
    for sent in ru_guards[:10]:
        test_rows.append(make_example(sent, sent, "ru_guard", "identity_ru"))

    rng.shuffle(train_rows)

    write_jsonl(args.data_dir / "train.jsonl", train_rows)
    write_jsonl(args.data_dir / "val.jsonl", val_rows)
    write_jsonl(args.data_dir / "test.jsonl", test_rows)

    kind_counts = Counter(kind for _, _, kind in pool)
    letter_counts = Counter(
        ch for text, _, _ in pool for ch in text.lower() if ch in TAJIK_SPECIAL
    )
    total_words = sum(len(text.split()) for text, _, _ in pool)
    unique_words = len({w.lower().strip(".,!?;:()«»\"'–—") for text, _, _ in pool for w in text.split()})
    total_chars = sum(len(text) for text, _, _ in pool)

    report = {
        "total_clean_unique": len(pool),
        "total_words": total_words,
        "unique_words": unique_words,
        "total_chars": total_chars,
        "train": len(train_rows),
        "val": len(val_rows),
        "test": len(test_rows),
        "by_kind": dict(kind_counts),
        "letters": {ch: letter_counts.get(ch, 0) for ch in TAJIK_SPECIAL},
        "rejected": dict(rejected.most_common()),
    }
    (args.data_dir / "dataset_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("=== ЧИСТЫЙ ДАТАСЕТ ГОТОВ ===")
    print(f"Сегментов: {len(pool)} | Слов: {total_words:,} (уник.: {unique_words:,}) | Симв.: {total_chars:,}")
    print(f"train={len(train_rows)} | val={len(val_rows)} | test={len(test_rows)}")
    print("По типам:", dict(kind_counts))
    print("Буквы:", " ".join(f"{ch}={letter_counts.get(ch, 0):,}" for ch in TAJIK_SPECIAL))
    print("Отфильтровано мусора:", dict(rejected.most_common()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
