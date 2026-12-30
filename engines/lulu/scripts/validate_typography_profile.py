#!/usr/bin/env python3
"""Check generated EPUB/DOCX typography against the skill house profile.

This is a structural/style check. It does not replace rendered-page or device
viewport inspection.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from docx import Document



def heading_ratios(body: float, headings: dict[str, float]) -> dict[str, float]:
    return {key: round(size / body, 3) for key, size in headings.items() if body}


def validate(docx_path: Path, epub_path: Path, config_path: Path) -> dict[str, Any]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    contract = config["house_style_contract"]
    errors: list[str] = []
    doc = Document(docx_path)
    normal = doc.styles["Normal"]
    docx_body = normal.font.size.pt if normal.font.size else None
    if docx_body is None:
        errors.append("DOCX Normal style has no explicit body size.")
    else:
        lo, hi = contract["docx"]["body_size_pt_range"]
        if not lo <= docx_body <= hi:
            errors.append(f"DOCX body size {docx_body} pt outside house range {lo}–{hi}.")

    docx_headings: dict[str, float] = {}
    for level in (1, 2, 3):
        style = doc.styles[f"Heading {level}"]
        if style.type != 1:
            errors.append(f"DOCX Heading {level} is not a paragraph style.")
        if style.font.size:
            docx_headings[f"h{level}"] = style.font.size.pt
        else:
            errors.append(f"DOCX Heading {level} has no explicit size.")
    if docx_body:
        ratios = heading_ratios(docx_body, docx_headings)
        for key, value in ratios.items():
            low, high = contract["docx"]["heading_body_ratio_ranges"][key]
            if not low <= value <= high:
                errors.append(f"DOCX {key.upper()} / body ratio {value} outside {low}–{high}.")
    for style_name, expected_key in (("Caption", "caption_size_pt"), ("Code Block", "code_size_pt"), ("Footnote Text", "note_size_pt"), ("Endnote Text", "note_size_pt")):
        if style_name in doc.styles and doc.styles[style_name].font.size:
            actual = doc.styles[style_name].font.size.pt
            expected = float(config["docx"].get(expected_key, 9.0))
            if abs(actual - expected) > 0.1:
                errors.append(f"DOCX {style_name} size {actual} pt does not match configured {expected} pt.")

    with zipfile.ZipFile(epub_path) as archive:
        styles = [name for name in archive.namelist() if name.lower().endswith(".css")]
        if not styles:
            errors.append("EPUB has no CSS stylesheet to validate.")
            css = ""
        else:
            css = "\n".join(archive.read(name).decode("utf-8", "replace") for name in styles)
    if re.search(r"(?:html|body)[^{]*\{[^}]*font-size\s*:\s*\d+(?:\.\d+)?(?:pt|px)", css, re.I | re.S):
        errors.append("EPUB fixes html/body font size in physical units.")
    if re.search(r"font-size\s*:[^;}]+!important", css, re.I):
        errors.append("EPUB uses !important font-size rules that can defeat reader settings.")
    body_match = re.search(r"body\s*\{[^}]*line-height\s*:\s*([0-9.]+)", css, re.I | re.S)
    if not body_match:
        errors.append("EPUB body line-height is not explicitly set in its stylesheet.")
        epub_line_height = None
    else:
        epub_line_height = float(body_match.group(1))
        low, high = contract["epub"]["body_line_height_range"]
        if not low <= epub_line_height <= high:
            errors.append(f"EPUB body line-height {epub_line_height} outside house range {low}–{high}.")
    for selector, low, high in (("h1", 2.0, 2.3), ("h2", 1.35, 1.6), ("h3", 1.1, 1.25)):
        match = re.search(rf"(?:^|\}})\s*{selector}\s*\{{[^}}]*font-size\s*:\s*([0-9.]+)em", css, re.I | re.S)
        if not match:
            errors.append(f"EPUB {selector.upper()} needs relative em sizing.")
        elif not low <= float(match.group(1)) <= high:
            errors.append(f"EPUB {selector.upper()} size ratio {match.group(1)}em outside {low}–{high}em.")
    table_sizes = [float(value) for value in re.findall(r"table\s*\{[^}]*font-size\s*:\s*([0-9.]+)em", css, re.I | re.S)]
    if table_sizes and min(table_sizes) < 1.0:
        errors.append(f"EPUB table text is reduced below body size ({min(table_sizes)}em); use responsive wrapping instead.")
    elif not table_sizes:
        errors.append("EPUB table font size is not explicitly tied to body text size.")

    return {
        "status": "FAIL" if errors else "PASS",
        "observed": {
            "docx_body_pt": docx_body,
            "docx_heading_pt": docx_headings,
            "docx_heading_body_ratios": heading_ratios(docx_body or 0, docx_headings),
            "epub_body_line_height": epub_line_height,
            "epub_css_files": styles,
        },
        "errors": errors,
        "visual_review": "REQUIRED",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("docx", type=Path)
    parser.add_argument("epub", type=Path)
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "config" / "editorial_defaults.json")
    args = parser.parse_args()
    result = validate(args.docx, args.epub, args.config)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
