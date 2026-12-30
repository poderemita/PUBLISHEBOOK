#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from PIL import Image as PILImage

from common import (
    all_sections,
    block_inlines,
    collect_anchor_ids,
    inline_plain_text,
    iter_inline_nodes,
    item_inlines,
    load_book,
    notes_by_id,
    safe_asset_path,
)

CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _normalize_isbn(value: str | None) -> str:
    return re.sub(r"[^0-9Xx]", "", str(value or ""))


def _valid_isbn13(value: str | None) -> bool:
    s = _normalize_isbn(value)
    if len(s) != 13 or not s.isdigit():
        return False
    total = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(s[:12]))
    check = (10 - (total % 10)) % 10
    return check == int(s[-1])


def add(report, severity: str, code: str, message: str, location: str = ""):
    report[severity].append({"code": code, "message": message, "location": location})


def preflight(book_path: str | Path) -> Dict[str, Any]:
    book, base_dir = load_book(book_path, validate_schema=True)
    report: Dict[str, Any] = {"errors": [], "warnings": [], "info": []}

    # IDs / anchors
    ids = []
    for si, section in enumerate(all_sections(book), start=1):
        sid = section.get("id")
        if sid:
            ids.append(str(sid))
        if not section.get("blocks") and str(section.get("role") or "").lower() != "part":
            add(report, "warnings", "EMPTY_SECTION", f"Section {section['title']!r} has no blocks", f"section[{si}]")
        seen_h2 = False
        for bi, block in enumerate(section.get("blocks", []), start=1):
            if block.get("id"):
                ids.append(str(block["id"]))
            typ = block.get("type")
            if typ == "heading2":
                seen_h2 = True
            elif typ == "heading3" and not seen_h2:
                add(report, "warnings", "HEADING_HIERARCHY", "Heading 3 appears before any Heading 2 in this section", f"{section['title']} block {bi}")
            elif typ == "image":
                src = block.get("src")
                try:
                    p = safe_asset_path(base_dir, src)
                    try:
                        with PILImage.open(p) as im:
                            w, h = im.size
                        if min(w, h) < 600:
                            add(report, "warnings", "LOW_RES_IMAGE", f"Image {src!r} is only {w}x{h}px; verify placement quality", f"{section['title']} block {bi}")
                    except Exception as exc:
                        add(report, "warnings", "IMAGE_INSPECT", f"Could not inspect image dimensions for {src!r}: {exc}", f"{section['title']} block {bi}")
                except FileNotFoundError as exc:
                    add(report, "errors", "MISSING_ASSET", str(exc), f"{section['title']} block {bi}")
                if not block.get("decorative") and not str(block.get("alt", "")).strip():
                    add(report, "warnings", "MISSING_ALT", "Informative image has no alt text", f"{section['title']} block {bi}")
            elif typ == "table":
                header = block.get("header") or []
                rows = block.get("rows") or []
                widths = [len(header)] if header else []
                widths += [len(r) for r in rows]
                widths = [w for w in widths if w]
                if widths and len(set(widths)) > 1:
                    add(report, "errors", "TABLE_WIDTH_MISMATCH", f"Table rows have inconsistent cell counts: {widths}", f"{section['title']} block {bi}")
                if widths and max(widths) > 6:
                    add(report, "warnings", "WIDE_TABLE", f"Table has {max(widths)} columns; EPUB/phone readability may require simplification", f"{section['title']} block {bi}")
            elif typ == "code_block" and not str(block.get("code", "")).strip():
                add(report, "warnings", "EMPTY_CODE", "Code block is empty", f"{section['title']} block {bi}")

            # Control characters in scalar text/code.
            for key in ("text", "title", "caption", "code", "attribution"):
                value = block.get(key)
                if isinstance(value, str) and CONTROL_RE.search(value):
                    add(report, "errors", "CONTROL_CHARACTER", f"Unsupported control character found in {key}", f"{section['title']} block {bi}")

    duplicates = [k for k, c in Counter(ids).items() if c > 1]
    for dup in duplicates:
        add(report, "errors", "DUPLICATE_ID", f"Duplicate section/block id: {dup}")

    anchors = collect_anchor_ids(book)
    notes = notes_by_id(book)
    note_counts = Counter()

    for section, block, node in iter_inline_nodes(book):
        typ = node.get("type")
        loc = f"{section['title']} / {block.get('type')}"
        if typ == "xref":
            target = str(node.get("target", ""))
            if target not in anchors:
                add(report, "errors", "BROKEN_XREF", f"Cross-reference target does not exist: {target}", loc)
        elif typ == "note_ref":
            nid = str(node.get("note_id", ""))
            note_counts[nid] += 1
            if nid not in notes:
                add(report, "errors", "BROKEN_NOTE_REF", f"Note reference does not exist: {nid}", loc)
        elif typ == "link":
            href = str(node.get("href", ""))
            parsed = urlparse(href)
            if parsed.scheme and parsed.scheme not in {"http", "https", "mailto", "tel"}:
                add(report, "warnings", "UNUSUAL_LINK_SCHEME", f"Link uses unusual scheme: {href}", loc)
            if not parsed.scheme and href.startswith("#"):
                target = href[1:]
                if target not in anchors:
                    add(report, "errors", "BROKEN_INTERNAL_LINK", f"Internal link target does not exist: {target}", loc)

    for nid in notes:
        count = note_counts.get(nid, 0)
        if count == 0:
            add(report, "warnings", "UNREFERENCED_NOTE", f"Note {nid!r} is never referenced")
        elif count > 1:
            add(report, "warnings", "MULTIREF_NOTE", f"Note {nid!r} is referenced {count} times; verify note/backlink behavior")

    # ISBN integrity is format-aware. Missing ISBN is allowed pre-RTP, but any supplied
    # value must be valid and must not be reused across bibliographic formats.
    meta = book.get("metadata", {})
    dist = dict(book.get("distribution") or {})
    identifier_source = dist.get("identifier_source_file")
    identifier_activated = False
    if identifier_source:
        try:
            identifier_activated = safe_asset_path(base_dir, identifier_source).exists()
        except Exception:
            identifier_activated = False
    isbn_severity = "errors" if identifier_activated else "warnings"
    format_isbns = {k: _normalize_isbn(v) for k, v in dict(meta.get("format_isbns") or {}).items() if _normalize_isbn(v)}
    reverse = {}
    for key, value in format_isbns.items():
        if not _valid_isbn13(value):
            code = "INVALID_FORMAT_ISBN13" if identifier_activated else "INACTIVE_INVALID_FORMAT_ISBN13"
            add(report, isbn_severity, code, f"{key} ISBN {value!r} fails ISBN-13 checksum/length validation", f"metadata.format_isbns.{key}")
        reverse.setdefault(value, []).append(key)
    for value, keys in reverse.items():
        if len(keys) > 1:
            code = "DUPLICATE_FORMAT_ISBN" if identifier_activated else "INACTIVE_DUPLICATE_FORMAT_ISBN"
            add(report, isbn_severity, code, f"ISBN {value} is reused across formats: {', '.join(sorted(keys))}", "metadata.format_isbns")
    legacy_isbn = _normalize_isbn(meta.get("isbn"))
    if legacy_isbn and not _valid_isbn13(legacy_isbn):
        code = "INVALID_ISBN13" if identifier_activated else "INACTIVE_INVALID_ISBN13"
        add(report, isbn_severity, code, f"Legacy active ISBN {legacy_isbn!r} fails ISBN-13 checksum/length validation", "metadata.isbn")

    # Cover and metadata-level accessibility consistency.
    if meta.get("cover_image") and not str(meta.get("cover_alt", "")).strip():
        add(report, "warnings", "MISSING_COVER_ALT", "Cover image is present but metadata.cover_alt is missing; provide concise descriptive cover alt text")
    a11y = meta.get("accessibility") or {}
    if not a11y:
        add(report, "warnings", "A11Y_METADATA_MISSING", "EPUB accessibility metadata is not declared; add truthful access modes, sufficient modes, features, hazards and summary where determinable")
    else:
        if not a11y.get("summary"):
            add(report, "warnings", "A11Y_SUMMARY_MISSING", "Accessibility metadata is present but accessibility summary is missing")
        if not a11y.get("access_modes"):
            add(report, "warnings", "A11Y_ACCESS_MODE_MISSING", "Accessibility access_modes is missing")
        if not a11y.get("access_mode_sufficient"):
            add(report, "warnings", "A11Y_SUFFICIENT_MODE_MISSING", "Accessibility access_mode_sufficient is missing")
        if not a11y.get("hazards"):
            add(report, "warnings", "A11Y_HAZARDS_MISSING", "Accessibility hazards declaration is missing")

    # Metadata-level accessibility consistency.
    informative = [b for s in all_sections(book) for b in s.get("blocks", []) if b.get("type") == "image" and not b.get("decorative")]
    if informative and all(str(b.get("alt", "")).strip() for b in informative):
        add(report, "info", "ALT_COMPLETE", "All informative images have alt text")

    report["summary"] = {
        "errors": len(report["errors"]),
        "warnings": len(report["warnings"]),
        "info": len(report["info"]),
        "status": "FAIL" if report["errors"] else "PASS"
    }
    return report


def main():
    ap = argparse.ArgumentParser(description="Validate book.json schema and run semantic/editorial preflight")
    ap.add_argument("book_json")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    report = preflight(args.book_json)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for group in ("errors", "warnings", "info"):
        for item in report[group]:
            loc = f" [{item['location']}]" if item.get("location") else ""
            print(f"{group[:-1].upper()}: {item['code']}{loc}: {item['message']}")
    print(json.dumps(report["summary"], ensure_ascii=False))
    raise SystemExit(1 if report["errors"] else 0)


if __name__ == "__main__":
    main()
