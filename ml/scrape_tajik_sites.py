#!/usr/bin/env python3
"""
Polite scraper for clean Unicode Tajik articles, essays, and poetry from:
- donish.su (via WordPress post sitemaps)
- khovar.tj (via frontpage + WordPress REST API if enabled)

Saves deduplicated clean Tajik segments to ml/data/web_scraped.jsonl.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

TAJIK_SPECIAL = ("ғ", "ӣ", "қ", "ӯ", "ҳ", "ҷ")
TAJIK_SPECIAL_RE = re.compile(r"[ғӣқӯҳҷҒӢҚӮҲҶ]")
STRAY_BAD_RE = re.compile(r"[њЊљЉќЌѓЃїЇўЎіІѕЅєЄџЏјЈћЋђЂ\[\]{}^~`_|\\<>@#*¬¦¤§]")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])\s+(?=[А-ЯЁҒӢҚӮҲҶ«\"„(])")

HEADERS = {"User-Agent": "TojmonCorpusBuilder/1.0 (educational Tajik NLP)"}


def normalize_line(s: str) -> str:
    s = s.replace("\u00a0", " ").replace("\xad", "").replace("\u045e", "ӯ").replace("\u040e", "Ӯ")
    s = re.sub(r"[\u200b-\u200f\ufeff]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def is_clean_tajik_sentence(s: str) -> bool:
    if not (25 <= len(s) <= 450):
        return False
    if not TAJIK_SPECIAL_RE.search(s):
        return False
    if STRAY_BAD_RE.search(s):
        return False
    if "http://" in s or "https://" in s or "www." in s:
        return False
    latin = sum(1 for c in s if "a" <= c.lower() <= "z")
    if latin > len(s) * 0.08:
        return False
    if sum(c.isdigit() for c in s) > len(s) * 0.2:
        return False
    if len(s.split()) < 4:
        return False
    return True


def extract_donish_urls(client: httpx.Client, max_urls: int) -> list[str]:
    urls: list[str] = []
    try:
        r = client.get("https://donish.su/sitemap_index.xml", timeout=15)
        r.raise_for_status()
        root = ET.fromstring(r.text)
    except Exception as exc:
        print(f"[donish] sitemap_index error: {exc}")
        return urls

    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    sub_maps = [loc.text for loc in root.findall(".//s:loc", ns) if loc.text and "post-sitemap" in loc.text]
    for sm in sub_maps:
        if len(urls) >= max_urls:
            break
        try:
            r = client.get(sm, timeout=15)
            if r.status_code != 200:
                continue
            sub_root = ET.fromstring(r.text)
            for loc in sub_root.findall(".//s:loc", ns):
                if loc.text and loc.text not in urls:
                    urls.append(loc.text)
                    if len(urls) >= max_urls:
                        break
        except Exception:
            continue
    return urls


def extract_khovar_posts(client: httpx.Client, max_posts: int) -> list[tuple[str, str]]:
    """Use WordPress REST API on khovar.tj (clean official Tajik literary news)."""
    results: list[tuple[str, str]] = []
    page = 1
    while len(results) < max_posts and page <= 20:
        url = f"https://khovar.tj/wp-json/wp/v2/posts?per_page=25&page={page}&_fields=link,content"
        try:
            r = client.get(url, timeout=15)
            if r.status_code != 200:
                break
            data = r.json()
            if not isinstance(data, list) or not data:
                break
            for item in data:
                html = (item.get("content") or {}).get("rendered") or ""
                link = item.get("link") or "khovar.tj"
                if html:
                    results.append((link, html))
            page += 1
            time.sleep(0.25)
        except Exception:
            break
    return results


def parse_html_to_segments(html: str, is_donish: bool = False) -> list[tuple[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "aside", "form", "header", "noscript"]):
        tag.decompose()

    container = soup.find("article") or soup.find("div", class_=re.compile(r"entry-content|post-content|article")) or soup
    segs: list[tuple[str, str]] = []

    for p in container.find_all(["p", "blockquote"]):
        raw = p.get_text("\n")
        # Detect short poetic lines separated by <br>
        lines = [normalize_line(ln) for ln in raw.split("\n") if normalize_line(ln)]
        if is_donish and 2 <= len(lines) <= 8 and all(12 <= len(ln) <= 75 for ln in lines):
            joined = "\n".join(lines[:4])
            if TAJIK_SPECIAL_RE.search(joined) and not STRAY_BAD_RE.search(joined):
                segs.append(("poetry", joined))
            continue

        text = normalize_line(" ".join(lines))
        for sent in SENTENCE_SPLIT_RE.split(text):
            s = sent.strip()
            if is_clean_tajik_sentence(s):
                segs.append(("web", s))
    return segs


def main() -> int:
    parser = argparse.ArgumentParser(description="Скрапер чистых таджикских текстов и стихов")
    parser.add_argument("--donish-pages", type=int, default=80, help="Сколько страниц donish.su скачать")
    parser.add_argument("--khovar-posts", type=int, default=120, help="Сколько новостей khovar.tj скачать")
    parser.add_argument("--output", type=Path, default=Path("ml/data/web_scraped.jsonl"))
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    rows: list[dict[str, str]] = []
    letters: Counter[str] = Counter()

    def add_seg(src: str, kind: str, text: str) -> None:
        key = hashlib.blake2b(text.lower().encode("utf-8"), digest_size=12).hexdigest()
        if key in seen:
            return
        seen.add(key)
        rows.append({"text": text, "source": src, "kind": kind})
        for ch in text.lower():
            if ch in TAJIK_SPECIAL:
                letters[ch] += 1

    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        # 1. donish.su
        donish_urls = extract_donish_urls(client, args.donish_pages)
        print(f"[donish] Найдено URL: {len(donish_urls)}")
        for i, url in enumerate(donish_urls, 1):
            try:
                r = client.get(url, timeout=12)
                if r.status_code != 200:
                    continue
                for kind, seg in parse_html_to_segments(r.text, is_donish=True):
                    add_seg("donish.su", kind, seg)
            except Exception:
                continue
            if i % 20 == 0:
                print(f"[donish] {i}/{len(donish_urls)} обработано (всего сегментов: {len(rows)})")
            time.sleep(0.15)

        # 2. khovar.tj
        khovar_posts = extract_khovar_posts(client, args.khovar_posts)
        print(f"[khovar] Загружено постов: {len(khovar_posts)}")
        for _link, html in khovar_posts:
            for kind, seg in parse_html_to_segments(html, is_donish=False):
                add_seg("khovar.tj", kind, seg)

    with args.output.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"\n=== ИТОГО {args.output}: {len(rows)} сегментов ===")
    print("Буквы:", " ".join(f"{ch}={letters.get(ch, 0)}" for ch in TAJIK_SPECIAL))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
