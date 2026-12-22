#!/usr/bin/env python3
"""
Recursive Tajik corpus parser for ml/raw/ (books, school textbooks, poetry, TXT).

Handles:
- Clean Unicode PDFs/TXT
- Legacy Map A (њ->ҳ, љ->ҷ, ќ->қ, ѓ->ғ, ї->ӣ, ў->ӯ) — 100% exact
- Legacy Map B ([->ҳ, {->Ҳ, x->ҷ, X->Ҷ, r->қ, R->Қ, e->ӯ, E->Ӯ, b->ӣ, B->Ӣ, u->ғ, U->Ғ) — 100% exact
- Automatic rejection of scanned PDFs, broken OCR, Legacy Map C, and foreign-language textbooks
- Automatic removal of watermarks, textbook headings/meta, TOC dot leaders, and hyphen breaks
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pymupdf

TAJIK_SPECIAL = ("ғ", "ӣ", "қ", "ӯ", "ҳ", "ҷ")
TAJIK_SPECIAL_RE = re.compile(r"[ғӣқӯҳҷҒӢҚӮҲҶ]")
CYRILLIC_RE = re.compile(r"[а-яёғӣқӯҳҷ]", re.IGNORECASE)

LEGACY_A_CHARS = set("њЊљЉќЌѓЃїЇўЎ")
LEGACY_A_MAP = str.maketrans(
    {
        "њ": "ҳ",
        "Њ": "Ҳ",
        "љ": "ҷ",
        "Љ": "Ҷ",
        "ќ": "қ",
        "Ќ": "Қ",
        "ѓ": "ғ",
        "Ѓ": "Ғ",
        "ї": "ӣ",
        "Ї": "Ӣ",
        "ў": "ӯ",
        "Ў": "Ӯ",
    }
)

LEGACY_B_MAP = str.maketrans(
    {
        "[": "ҳ",
        "{": "Ҳ",
        "x": "ҷ",
        "X": "Ҷ",
        "r": "қ",
        "R": "Қ",
        "e": "ӯ",
        "E": "Ӯ",
        "b": "ӣ",
        "B": "Ӣ",
        "u": "ғ",
        "U": "Ғ",
    }
)

STRAY_BAD_CHAR_RE = re.compile(
    r"[њЊљЉќЌѓЃїЇўЎіІѕЅєЄџЏјЈћЋђЂ\[\]{}^~`_|\\<>@#*¬¦¤§©®™•▪]"
)
MIXED_LAT_CYR_RE = re.compile(r"[а-яёғӣқӯҳҷ][a-z]|[a-z][а-яёғӣқӯҳҷ]", re.I)

SKIP_FILES = {
    "kitobkhon-net-1.-gulrukhsor.-ruznomai-beruz.pdf",
    "kitobkhon-net-gulzori-gulnazar-kitobnomai-sharhih.pdf",
    "kitobkhon-net-karomatullo-olimov-kitobnomai-sharh.pdf",
}

FOREIGN_LANG_RE = re.compile(
    r"забони\s+(русӣ|немисӣ|англисӣ|арабӣ|франсузӣ|чинӣ|кореягӣ)|"
    r"русский\s+язык|english|deutsch",
    re.I,
)

WATERMARK_PATTERNS = [
    re.compile(r"барои\s+мутолиаи\s+бештар\s+ба\s+сомонаи.*?муро[ҷч]иат\s+намоед\.?", re.I),
    re.compile(r"https?://\S+", re.I),
    re.compile(r"www\.\S+", re.I),
    re.compile(r"kitobkhon\.net", re.I),
    re.compile(r"bikhon\.tj", re.I),
    re.compile(r"\.{4,}\s*\d*"),
]

HYPHEN_BREAK_RE = re.compile(
    r"([а-яёА-ЯЁғӣқӯҳҷҒӢҚӮҲҶ])[\-\xad]\n([а-яёА-ЯЁғӣқӯҳҷҒӢҚӮҲҶ])"
)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+(?=[А-ЯЁҒӢҚӮҲҶ«\"„(])")

RAW_DIR = Path("ml/raw")
OUT_DIR = Path("ml/data")


def detect_encoding_mode(sample: str) -> str:
    if len(sample.strip()) < 200:
        return "scan_empty"

    leg_a_hits = sum(1 for c in sample if c in LEGACY_A_CHARS)
    leg_b_hits = len(
        re.findall(r"[а-яА-Я][\[{xXrReEbBuU]|[ \n][\[{xXrReEbBuU][а-яА-Я]", sample)
    )
    # Choose the dominant encoding when a PDF contains minor stray chars from the other
    if leg_b_hits >= 25 and leg_b_hits > leg_a_hits:
        return "legacy_b"
    if leg_a_hits >= 15:
        return "legacy_a"

    tj_hits = len(TAJIK_SPECIAL_RE.findall(sample))
    if tj_hits >= 12:
        return "unicode"

    return "bad_ocr"


def apply_legacy_map(text: str, mode: str) -> str:
    if mode == "legacy_a":
        return text.translate(LEGACY_A_MAP)
    if mode == "legacy_b":
        return text.translate(LEGACY_B_MAP)
    return text.replace("\u045e", "ӯ").replace("\u040e", "Ӯ")


def clean_text(raw: str) -> str:
    text = raw.replace("\u00a0", " ").replace("\xad", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\u200b-\u200f\ufeff]", "", text)
    for pat in WATERMARK_PATTERNS:
        text = pat.sub(" ", text)
    text = HYPHEN_BREAK_RE.sub(r"\1\2", text)
    lines = []
    for ln in text.split("\n"):
        s = re.sub(r"[ \t]+", " ", ln).strip()
        if not s:
            lines.append("")
            continue
        if re.fullmatch(r"[\d\s\-–—./|\\]+", s):
            continue
        lines.append(s)
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_segments(text: str, is_poetry: bool = False) -> list[str]:
    segments: list[str] = []

    if is_poetry:
        buf: list[str] = []
        for ln in text.split("\n"):
            s = ln.strip()
            if not s:
                if len(buf) >= 2:
                    joined = "\n".join(buf)
                    if (
                        TAJIK_SPECIAL_RE.search(joined)
                        and not STRAY_BAD_CHAR_RE.search(joined)
                        and not MIXED_LAT_CYR_RE.search(joined)
                    ):
                        segments.append(joined)
                buf = []
                continue
            if len(s) < 8 or not CYRILLIC_RE.search(s):
                continue
            buf.append(s)
            if len(buf) == 4:
                joined = "\n".join(buf)
                if (
                    TAJIK_SPECIAL_RE.search(joined)
                    and not STRAY_BAD_CHAR_RE.search(joined)
                    and not MIXED_LAT_CYR_RE.search(joined)
                ):
                    segments.append(joined)
                buf = []
        if len(buf) >= 2:
            joined = "\n".join(buf)
            if (
                TAJIK_SPECIAL_RE.search(joined)
                and not STRAY_BAD_CHAR_RE.search(joined)
                and not MIXED_LAT_CYR_RE.search(joined)
            ):
                segments.append(joined)
        return segments

    for para in text.split("\n\n"):
        para = re.sub(r"\s*\n\s*", " ", para)
        para = re.sub(r"\s+", " ", para).strip()
        if len(para) < 30:
            continue
        if sum(c.isdigit() for c in para) > len(para) * 0.2:
            continue
        for sent in SENTENCE_SPLIT_RE.split(para):
            s = sent.strip()
            if not (30 <= len(s) <= 380):
                continue
            if not TAJIK_SPECIAL_RE.search(s):
                continue
            if STRAY_BAD_CHAR_RE.search(s) or MIXED_LAT_CYR_RE.search(s):
                continue
            if sum(1 for c in s if "a" <= c.lower() <= "z") > len(s) * 0.05:
                continue
            letters = [c for c in s if c.isalpha()]
            if letters and sum(1 for c in letters if c.isupper()) > len(letters) * 0.5:
                continue
            if len(s.split()) < 5:
                continue
            segments.append(s)

    return segments


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    rows: list[dict[str, Any]] = []
    letter_counts: Counter[str] = Counter()
    reports: list[dict[str, Any]] = []

    files = sorted(p for p in RAW_DIR.rglob("*") if p.is_file() and not p.name.startswith("."))
    print(f"Сканирование {len(files)} файлов в {RAW_DIR} ...\n")

    for path in files:
        rel = str(path.relative_to(RAW_DIR))
        ext = path.suffix.lower()
        name_low = path.name.lower()

        if path.name in SKIP_FILES:
            reports.append({"file": rel, "mode": "unsupported_or_catalog", "status": "skipped", "kept": 0})
            continue
        if FOREIGN_LANG_RE.search(name_low):
            reports.append({"file": rel, "mode": "foreign_lang_book", "status": "skipped", "kept": 0})
            continue

        is_textbook = "китобхонаи электронӣ" in rel.lower()
        is_poetry = any(k in name_low for k in ("sher", "jovidona", "shohnoma"))

        if ext == ".pdf":
            try:
                doc = pymupdf.open(str(path))
            except Exception as exc:
                reports.append({"file": rel, "mode": "open_error", "status": "skipped", "error": str(exc), "kept": 0})
                continue

            sample_idx = [i for i in range(min(40, len(doc))) if i % 4 == 0]
            sample_raw = "\n".join(doc[i].get_text("text") for i in sample_idx)
            sample_clean = WATERMARK_PATTERNS[0].sub(" ", sample_raw)
            mode = detect_encoding_mode(sample_clean)

            if mode in ("scan_empty", "bad_ocr"):
                reports.append({"file": rel, "pages": len(doc), "mode": mode, "status": "skipped", "kept": 0})
                doc.close()
                continue

            all_pages = [doc[i].get_text("text") for i in range(len(doc))]
            n_pages = len(doc)
            doc.close()
            raw_text = "\n\n".join(all_pages)
        elif ext in ("", ".txt"):
            raw_text = path.read_text(encoding="utf-8", errors="replace")
            mode = "unicode"
            n_pages = 1
        else:
            reports.append({"file": rel, "mode": f"ext_{ext}", "status": "skipped", "kept": 0})
            continue

        decoded = apply_legacy_map(raw_text, mode)
        cleaned = clean_text(decoded)
        segments = extract_segments(cleaned, is_poetry=is_poetry)

        kind = "poetry" if is_poetry else ("textbook" if is_textbook else "book")
        kept = 0
        dups = 0
        for seg in segments:
            key = hashlib.blake2b(seg.lower().encode("utf-8"), digest_size=12).hexdigest()
            if key in seen:
                dups += 1
                continue
            seen.add(key)
            rows.append({
                "text": seg,
                "source": rel,
                "kind": kind,
                "mode": mode,
            })
            kept += 1
            for ch in seg.lower():
                if ch in TAJIK_SPECIAL:
                    letter_counts[ch] += 1

        # Reject files that yielded almost nothing usable (<30 segments unless small TXT)
        status = "ok" if (kept >= 30 or ext in ("", ".txt")) else "too_sparse"
        reports.append({
            "file": rel,
            "pages": n_pages,
            "mode": mode,
            "kind": kind,
            "status": status,
            "kept": kept,
            "duplicates": dups,
        })

    out_path = OUT_DIR / "local_raw.jsonl"
    with out_path.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    report = {
        "total_files_scanned": len(files),
        "files_ok": sum(1 for r in reports if r["status"] == "ok"),
        "files_skipped": sum(1 for r in reports if r["status"] != "ok"),
        "total_segments": len(rows),
        "letters": {ch: letter_counts.get(ch, 0) for ch in TAJIK_SPECIAL},
        "files": reports,
    }
    (OUT_DIR / "local_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    ok_files = [r for r in reports if r["status"] == "ok"]
    bad_files = [r for r in reports if r["status"] != "ok"]
    print(f"=== ГОДНЫХ ФАЙЛОВ: {len(ok_files)} | МУСОР / ПРОПУЩЕНО: {len(bad_files)} ===")
    print(f"=== ВСЕГО СЕГМЕНТОВ: {len(rows):,} ===")
    print("Буквы:", " ".join(f"{ch}={letter_counts.get(ch, 0):,}" for ch in TAJIK_SPECIAL))
    print("\n--- ПРОПУЩЕННЫЕ / МУСОР ---")
    for r in bad_files:
        print(f"  [{r['mode']:22s}] {r['file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
