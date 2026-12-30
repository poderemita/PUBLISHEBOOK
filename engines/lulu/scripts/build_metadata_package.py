#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from common import edition_label, load_book
from platform_release_qa import load_profiles, normalize_isbn


def build_metadata(book_json: str | Path) -> dict:
    book, base_dir = load_book(book_json, validate_schema=True)
    profiles = load_profiles()
    dist = dict(book.get("distribution") or {})
    chosen = "lulu"
    if dist.get("distributor") not in (None, "lulu"):
        raise ValueError("lulu-ebooks v1.7.1 supports Lulu only")
    profile = profiles["profiles"]["lulu"]
    meta = book["metadata"]
    publication_format = dist.get("publication_format") or "epub"
    format_isbns = dict(meta.get("format_isbns") or {})
    identifier_source = dist.get("identifier_source_file")
    identifier_source_path = None
    if identifier_source:
        raw = Path(identifier_source)
        identifier_source_path = raw.resolve() if raw.is_absolute() else (base_dir / raw).resolve()
    identifier_activated = bool(identifier_source_path and identifier_source_path.exists())
    active_isbn = normalize_isbn(format_isbns.get(publication_format) or meta.get("isbn")) if identifier_activated else None
    barcode_required = publication_format in {"paperback", "hardcover"} and (dist.get("channel") or profile.get("default_channel")) == "global_distribution"
    return {
        "distributor": chosen,
        "channel": dist.get("channel") or profile.get("default_channel"),
        "release_stage": dist.get("release_stage") or "draft",
        "publication_format": publication_format,
        "title": meta.get("title"),
        "subtitle": meta.get("subtitle"),
        "author": meta.get("author"),
        "language": meta.get("language"),
        "edition": edition_label(meta),
        "series": meta.get("series"),
        "volume": meta.get("volume"),
        "publication_year": meta.get("publication_year"),
        "publication_date": meta.get("publication_date"),
        "isbn": active_isbn,
        "format_isbns": {k: normalize_isbn(v) or None for k, v in format_isbns.items()},
        "isbn_strategy": dist.get("isbn_strategy") or profile.get("default_isbn_strategy"),
        "publisher": meta.get("publisher"),
        "publisher_imprint": meta.get("publisher_imprint"),
        "publisher_country": dist.get("publisher_country"),
        "rights": meta.get("rights"),
        "description": meta.get("description"),
        "author_bio_short": meta.get("author_bio_short"),
        "bisac": meta.get("bisac") or [],
        "thema": meta.get("thema") or [],
        "keywords": meta.get("keywords") or [],
        "accessibility_claim": dist.get("accessibility_claim") or "unspecified",
        "cover_master_image": dist.get("cover_master_image"),
        "retail_cover_image": dist.get("retail_cover_image"),
        "global_distribution_cover_image": dist.get("global_distribution_cover_image"),
        "bookstore_cover_image": dist.get("bookstore_cover_image"),
        "internal_epub_cover": meta.get("cover_image"),
        "barcode_required": barcode_required,
        "identifier_source_file": dist.get("identifier_source_file"),
        "identifier_integration_activated": identifier_activated,
        "barcode_asset": dist.get("barcode_asset"),
        "ace_report_file": dist.get("ace_report_file"),
        "print_cover_template": dist.get("print_cover_template"),
        "lulu_bookstore_cover_template": dist.get("lulu_bookstore_cover_template"),
        "distribution_cover_template": dist.get("distribution_cover_template"),
        "lulu_bookstore_cover_pdf": dist.get("lulu_bookstore_cover_pdf"),
        "distribution_cover_pdf": dist.get("distribution_cover_pdf"),
        "platform_sources": profile.get("sources", []),
    }


def to_markdown(data: dict) -> str:
    lines = ["# Lulu Distribution Metadata", ""]
    ordered = [
        "channel", "release_stage", "publication_format", "title", "subtitle", "author", "language", "edition", "series", "volume",
        "publication_year", "publication_date", "isbn", "format_isbns", "isbn_strategy", "publisher", "publisher_imprint", "publisher_country", "rights",
        "description", "author_bio_short", "bisac", "thema", "keywords", "accessibility_claim", "cover_master_image", "retail_cover_image", "global_distribution_cover_image", "bookstore_cover_image", "internal_epub_cover", "barcode_required", "identifier_source_file", "identifier_integration_activated", "barcode_asset", "ace_report_file", "print_cover_template", "lulu_bookstore_cover_template", "distribution_cover_template", "lulu_bookstore_cover_pdf", "distribution_cover_pdf",
    ]
    for key in ordered:
        value = data.get(key)
        if isinstance(value, list):
            value = ", ".join(str(x) for x in value)
        elif isinstance(value, dict):
            value = json.dumps(value, ensure_ascii=False, sort_keys=True)
        lines.append(f"- **{key}:** {value if value not in (None, '') else '[TO COMPLETE]'}")
    lines += ["", "## Platform source references", ""]
    lines += [f"- {u}" for u in data.get("platform_sources", [])]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Build the Lulu metadata handoff package from book.json")
    ap.add_argument("book_json")
    ap.add_argument("--json-out")
    ap.add_argument("--md-out")
    args = ap.parse_args()
    data = build_metadata(args.book_json)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.md_out:
        Path(args.md_out).write_text(to_markdown(data), encoding="utf-8")
    print(json.dumps(data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
