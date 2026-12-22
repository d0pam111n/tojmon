#!/usr/bin/env python3
"""
Format-preserving document converter for Tojmon.

- .docx: preserves formatting, styles, fonts, colors, tables, headers/footers, and images
- .pptx: preserves slides, layouts, shapes, tables, colors, and images
- .pdf : preserves pages, images, vector graphics, and layout (re-renders only changed lines
         using LiberationSans with full Tajik Unicode glyph support: ғ, ӣ, қ, ӯ, ҳ, ҷ)
- .txt : converts UTF-8 / Windows-1251 plain text
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Callable

import pymupdf
from docx import Document
from pptx import Presentation

CANDIDATE_RE = re.compile(r"[гикухчГИКУХЧ]")
CYRILLIC_RE = re.compile(r"[а-яёғӣқӯҳҷА-ЯЁҒӢҚӮҲҶ]")

LIBERATION_REGULAR = "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"
LIBERATION_BOLD = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"
FREESANS_REGULAR = "/usr/share/fonts/gnu-free/FreeSans.otf"
FREESANS_BOLD = "/usr/share/fonts/gnu-free/FreeSansBold.otf"


def _pick_font(bold: bool = False) -> str:
    if bold and Path(LIBERATION_BOLD).exists():
        return LIBERATION_BOLD
    if Path(LIBERATION_REGULAR).exists():
        return LIBERATION_REGULAR
    if bold and Path(FREESANS_BOLD).exists():
        return FREESANS_BOLD
    return FREESANS_REGULAR


def _needs_conversion(text: str) -> bool:
    s = text.strip()
    if len(s) < 2:
        return False
    return bool(CYRILLIC_RE.search(s) and CANDIDATE_RE.search(s))


def _make_cached_converter(convert_fn: Callable[[str], str]) -> Callable[[str], str]:
    cache: dict[str, str] = {}

    def run(text: str) -> str:
        if not _needs_conversion(text):
            return text
        lead = text[: len(text) - len(text.lstrip())]
        trail = text[len(text.rstrip()) :]
        core = text.strip()
        if core in cache:
            return f"{lead}{cache[core]}{trail}"
        converted = convert_fn(core)
        cache[core] = converted
        return f"{lead}{converted}{trail}"

    return run


def _replace_paragraph_preserving_runs(paragraph, cached_convert: Callable[[str], str]) -> None:
    """
    Replace text across runs while keeping formatting intact.
    When text length matches (standard 1-to-1 letter substitution), update each run
    character-slice by slice so bold/italic/colors inside the same paragraph stay EXACT!
    """
    runs = paragraph.runs
    if not runs:
        return
    full_text = "".join(r.text for r in runs)
    if not _needs_conversion(full_text):
        return
    new_text = cached_convert(full_text)
    if new_text == full_text:
        return

    if len(new_text) == len(full_text):
        pos = 0
        for r in runs:
            n = len(r.text)
            if n > 0:
                r.text = new_text[pos : pos + n]
                pos += n
    else:
        # Rare length change: keep first run's style, clear rest
        runs[0].text = new_text
        for r in runs[1:]:
            r.text = ""


def _process_docx_tables(tables, cached_convert: Callable[[str], str]) -> None:
    for table in tables:
        seen_cells: set[int] = set()
        for row in table.rows:
            for cell in row.cells:
                cid = id(cell._tc)
                if cid in seen_cells:
                    continue
                seen_cells.add(cid)
                for p in cell.paragraphs:
                    _replace_paragraph_preserving_runs(p, cached_convert)
                if cell.tables:
                    _process_docx_tables(cell.tables, cached_convert)


def convert_docx_bytes(data: bytes, convert_fn: Callable[[str], str]) -> bytes:
    cached_convert = _make_cached_converter(convert_fn)
    doc = Document(io.BytesIO(data))

    for p in doc.paragraphs:
        _replace_paragraph_preserving_runs(p, cached_convert)
    _process_docx_tables(doc.tables, cached_convert)

    for section in doc.sections:
        for container in (
            section.header,
            section.footer,
            section.first_page_header,
            section.first_page_footer,
        ):
            if container is None:
                continue
            for p in container.paragraphs:
                _replace_paragraph_preserving_runs(p, cached_convert)
            _process_docx_tables(container.tables, cached_convert)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def _process_pptx_shapes(shapes, cached_convert: Callable[[str], str]) -> None:
    for shape in shapes:
        if getattr(shape, "shape_type", None) == 6 and hasattr(shape, "shapes"):
            # Grouped shape
            _process_pptx_shapes(shape.shapes, cached_convert)
            continue
        if shape.has_text_frame:
            for p in shape.text_frame.paragraphs:
                _replace_paragraph_preserving_runs(p, cached_convert)
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    for p in cell.text_frame.paragraphs:
                        _replace_paragraph_preserving_runs(p, cached_convert)


def convert_pptx_bytes(data: bytes, convert_fn: Callable[[str], str]) -> bytes:
    cached_convert = _make_cached_converter(convert_fn)
    prs = Presentation(io.BytesIO(data))
    for slide in prs.slides:
        _process_pptx_shapes(slide.shapes, cached_convert)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            for p in slide.notes_slide.notes_text_frame.paragraphs:
                _replace_paragraph_preserving_runs(p, cached_convert)

    out = io.BytesIO()
    prs.save(out)
    return out.getvalue()


def _int_color_to_rgb(color_int: int) -> tuple[float, float, float]:
    r = ((color_int >> 16) & 255) / 255.0
    g = ((color_int >> 8) & 255) / 255.0
    b = (color_int & 255) / 255.0
    return (r, g, b)


def convert_pdf_bytes(data: bytes, convert_fn: Callable[[str], str]) -> bytes:
    """
    Redacts and replaces ONLY changed text lines inside the PDF using a full-Unicode
    Tajik-capable font while preserving all images, graphics, tables, and page geometry.
    """
    cached_convert = _make_cached_converter(convert_fn)
    doc = pymupdf.open(stream=data, filetype="pdf")
    regular_font = _pick_font(bold=False)
    bold_font = _pick_font(bold=True)

    for page in doc:
        text_dict = page.get_text("dict")
        replacements: list[tuple[pymupdf.Rect, str, float, tuple[float, float, float], bool, tuple[float, float]]] = []

        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:  # skip images & non-text blocks
                continue
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                line_text = "".join(sp.get("text", "") for sp in spans)
                if not _needs_conversion(line_text):
                    continue
                new_text = cached_convert(line_text)
                if new_text == line_text:
                    continue

                rect = pymupdf.Rect(line["bbox"])
                first = spans[0]
                fontsize = float(first.get("size", 11.0))
                color = _int_color_to_rgb(int(first.get("color", 0)))
                flags = int(first.get("flags", 0))
                is_bold = bool(flags & 16) or "bold" in str(first.get("font", "")).lower()
                origin = tuple(first.get("origin", (rect.x0, rect.y1 - 2)))
                replacements.append((rect, new_text, fontsize, color, is_bold, origin))

        if not replacements:
            continue

        # Redact only changed lines (preserves images/vectors underneath where possible)
        for rect, *_ in replacements:
            page.add_redact_annot(rect, fill=(1, 1, 1))
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)

        # Insert converted Tajik Unicode text at the exact baseline origin
        for _rect, new_text, fontsize, color, is_bold, origin in replacements:
            fontfile = bold_font if is_bold else regular_font
            fontname = "tojmon_b" if is_bold else "tojmon_r"
            page.insert_text(
                pymupdf.Point(origin[0], origin[1]),
                new_text,
                fontsize=fontsize,
                fontname=fontname,
                fontfile=fontfile,
                color=color,
            )

    out_bytes = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return out_bytes


def convert_txt_bytes(data: bytes, convert_fn: Callable[[str], str]) -> bytes:
    text = None
    for enc in ("utf-8-sig", "utf-8", "cp1251"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = data.decode("utf-8", errors="replace")

    cached_convert = _make_cached_converter(convert_fn)
    lines = [cached_convert(ln) if ln.strip() else ln for ln in text.splitlines()]
    return ("\n".join(lines) + ("\n" if text.endswith("\n") else "")).encode("utf-8")
