#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from common import all_sections, block_inlines, inline_plain_text, item_inlines, load_book

DUP_WORD_RE = re.compile(r"\b([A-Za-z][A-Za-z'-]{1,})[ \t]+\1\b", re.I)
DOUBLE_SPACE_RE = re.compile(r"(?<!\n) {2,}")
SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+[,.!?;:](?=\s|$)")
REPEATED_PUNCT_RE = re.compile(r"([!?;,])\1+")

# Conservative US-English checks. These are not a dictionary and are intentionally small.
US_VARIANTS = {
    "colour": "color", "colours": "colors", "favour": "favor", "favours": "favors",
    "behaviour": "behavior", "behaviours": "behaviors", "labour": "labor",
    "organisation": "organization", "organisations": "organizations",
    "organise": "organize", "organised": "organized", "organising": "organizing",
    "realise": "realize", "realised": "realized", "realising": "realizing",
    "analyse": "analyze", "analysed": "analyzed", "analysing": "analyzing",
    "centre": "center", "centres": "centers", "defence": "defense",
    "licence": "license", "programme": "program", "programmes": "programs",
}

# Terms whose competing forms create editorial inconsistency in business/technical books.
TERM_GROUPS = [
    ("email", ["e-mail"]),
    ("lifecycle", ["life cycle"]),
    ("marketplace", ["market place"]),
    ("first-party", ["first party"]),
    ("multi-location", ["multilocation"]),
    ("pre-order", ["preorder"]),
    ("re-scope", ["rescope"]),
    ("follow-up", ["follow up"]),
    ("copywriting", ["copy writing"]),
]


def _block_text(block: dict[str, Any]) -> str:
    typ = block.get("type")
    if typ in {"paragraph", "heading2", "heading3", "quote", "callout"}:
        if block.get("content"):
            return inline_plain_text(block.get("content") or [])
        return str(block.get("text") or "")
    if typ in {"bullet_list", "numbered_list"}:
        return "\n".join(inline_plain_text(item_inlines(x)) for x in block.get("items", []) or [])
    if typ == "table":
        cells = []
        for x in block.get("header", []) or []:
            cells.append(inline_plain_text(item_inlines(x)))
        for row in block.get("rows", []) or []:
            for x in row:
                cells.append(inline_plain_text(item_inlines(x)))
        return "\n".join(cells)
    if typ == "code_block":
        return ""  # prose QA intentionally excludes code
    return ""


def book_text(book: dict[str, Any]) -> str:
    chunks = []
    meta = book.get("metadata", {})
    for key in ("title", "subtitle", "author", "description", "rights"):
        if meta.get(key):
            chunks.append(str(meta[key]))
    for section in all_sections(book):
        chunks.append(str(section.get("title", "")))
        for block in section.get("blocks", []) or []:
            t = _block_text(block)
            if t:
                chunks.append(t)
    return "\n".join(chunks)


def run(book_json: str | Path, *, locale: str = "en-US", attested: bool = False) -> dict[str, Any]:
    book, _ = load_book(book_json, validate_schema=True)
    text = book_text(book)
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    info: list[dict[str, str]] = []

    def issue(group, code, message, excerpt=""):
        group.append({"code": code, "message": message, "excerpt": excerpt[:180]})

    for m in DUP_WORD_RE.finditer(text):
        # Duplicate words can occasionally be grammatical (e.g. "that that"). Keep as a warning.
        issue(warnings, "DUPLICATE_WORD", f"Review adjacent duplicate word: {m.group(0)!r}", m.group(0))
    for m in DOUBLE_SPACE_RE.finditer(text):
        issue(errors, "DOUBLE_SPACE", "Multiple consecutive spaces found in prose", m.group(0))
    for m in SPACE_BEFORE_PUNCT_RE.finditer(text):
        issue(errors, "SPACE_BEFORE_PUNCT", "Whitespace appears before punctuation", m.group(0))
    for m in REPEATED_PUNCT_RE.finditer(text):
        issue(warnings, "REPEATED_PUNCT", "Repeated punctuation should be reviewed", m.group(0))

    if locale.lower() == "en-us":
        low = text.lower()
        for uk, us in US_VARIANTS.items():
            if re.search(rf"\b{re.escape(uk)}\b", low):
                issue(warnings, "US_ENGLISH_VARIANT", f"US-English target uses {us!r}; found {uk!r}", uk)

    low = text.lower()
    for preferred, alternates in TERM_GROUPS:
        preferred_count = len(re.findall(rf"\b{re.escape(preferred)}\b", low))
        found_alts = [(a, len(re.findall(rf"\b{re.escape(a)}\b", low))) for a in alternates]
        found_alts = [(a, c) for a, c in found_alts if c]
        if preferred_count and found_alts:
            issue(warnings, "TERM_INCONSISTENCY", f"Preferred form {preferred!r} coexists with {found_alts}")

    # Mechanical checks cannot establish semantic grammar/style quality. Explicit attestation is required.
    editorial_review = "PASS" if attested else "REQUIRED"
    if attested:
        info.append({
            "code": "COPYEDIT_ATTESTED",
            "message": "Executing editor attested that spelling, grammar, style consistency, and terminology consistency were reviewed in context."
        })
    else:
        warnings.append({
            "code": "EDITORIAL_REVIEW_REQUIRED",
            "message": "Contextual copyediting has not been attested. Review spelling, grammar, style, and terminology before preflight/build."
        })

    status = "FAIL" if errors else ("PASS" if attested else "REQUIRED")
    return {
        "status": status,
        "locale": locale,
        "editorial_review": editorial_review,
        "errors": errors,
        "warnings": warnings,
        "info": info,
        "summary": {"errors": len(errors), "warnings": len(warnings), "info": len(info)},
    }


def main():
    ap = argparse.ArgumentParser(description="Pre-preflight editorial language QA gate for book.json")
    ap.add_argument("book_json")
    ap.add_argument("--locale", default="en-US")
    ap.add_argument("--attest-reviewed", action="store_true", help="Use only after an editor has actually reviewed spelling, grammar, style and terminology in context.")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    report = run(args.book_json, locale=args.locale, attested=args.attest_reviewed)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(1 if report["status"] == "FAIL" else (2 if report["status"] == "REQUIRED" else 0))


if __name__ == "__main__":
    main()
