from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence
from urllib.parse import urlparse


def skill_root() -> Path:
    return Path(PROFILE_SCRIPT).resolve().parents[1]


def load_book(path: str | Path, *, validate_schema: bool = True) -> tuple[Dict[str, Any], Path]:
    p = Path(path).resolve()
    with p.open("r", encoding="utf-8") as f:
        book = json.load(f)
    if validate_schema:
        validate_book_schema(book)
    else:
        validate_minimal_book(book)
    return book, p.parent


def validate_book_schema(book: Dict[str, Any]) -> None:
    validate_minimal_book(book)
    schema_path = skill_root() / "schemas" / "book.schema.json"
    try:
        import jsonschema
    except ImportError as exc:
        raise RuntimeError(
            "jsonschema is required for strict book.json validation. Install requirements.txt."
        ) from exc
    with schema_path.open("r", encoding="utf-8") as f:
        schema = json.load(f)
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(book), key=lambda e: list(e.absolute_path))
    if errors:
        lines = []
        for err in errors[:30]:
            loc = ".".join(str(x) for x in err.absolute_path) or "<root>"
            lines.append(f"{loc}: {err.message}")
        extra = f"\n... and {len(errors)-30} more" if len(errors) > 30 else ""
        raise ValueError("book.json schema validation failed:\n" + "\n".join(lines) + extra)


def validate_minimal_book(book: Dict[str, Any]) -> None:
    if not isinstance(book, dict):
        raise ValueError("book.json root must be an object")
    meta = book.get("metadata")
    if not isinstance(meta, dict):
        raise ValueError("metadata object is required")
    for key in ("title", "author", "language"):
        if not str(meta.get(key, "")).strip():
            raise ValueError(f"metadata.{key} is required")
    chapters = book.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        raise ValueError("chapters must contain at least one section")
    for section in all_sections(book):
        if not str(section.get("title", "")).strip():
            raise ValueError("Every section requires a title")
        if not isinstance(section.get("blocks", []), list):
            raise ValueError(f"Section {section.get('title')!r} blocks must be an array")


def edition_label(metadata: Dict[str, Any]) -> str:
    """Return the explicit localized edition label, defaulting only for English."""
    supplied = str(metadata.get("edition") or "").strip()
    if supplied:
        return supplied
    language = str(metadata.get("language") or "").strip().lower().replace("_", "-")
    if language == "en" or language.startswith("en-"):
        return "1st Edition"
    if language:
        raise ValueError(
            f"metadata.edition is required for non-English language {language!r}; "
            "do not insert an English edition label into localized books."
        )
    raise ValueError("metadata.language is required to resolve metadata.edition safely")


def all_sections(book: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for group in ("front_matter", "chapters", "back_matter"):
        for section in book.get(group, []) or []:
            yield section


def iter_sections_with_group(book: Dict[str, Any]):
    for group in ("front_matter", "chapters", "back_matter"):
        for section in book.get(group, []) or []:
            yield group, section


def slugify(value: str, fallback: str = "book") -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or fallback


def xml_id(value: str, fallback: str = "id") -> str:
    out = slugify(value, fallback)
    if not re.match(r"^[A-Za-z_]", out):
        out = f"id-{out}"
    return out


def word_bookmark(value: str, fallback: str = "bm") -> str:
    base = re.sub(r"[^A-Za-z0-9_]", "_", str(value or ""))
    if not base:
        base = fallback
    if not re.match(r"^[A-Za-z_]", base):
        base = f"bm_{base}"
    return base[:38]


def load_defaults(root: Path | None = None) -> Dict[str, Any]:
    root = root or skill_root()
    p = root / "config" / "editorial_defaults.json"
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def merged_settings(book: Dict[str, Any], defaults: Dict[str, Any], key: str) -> Dict[str, Any]:
    out = dict(defaults.get(key, {}))
    design = book.get("design") or {}
    overrides = design.get(key) if isinstance(design, dict) else None
    if isinstance(overrides, dict):
        out.update(overrides)
    return out


def safe_asset_path(base_dir: Path, src: str) -> Path:
    p = (base_dir / src).resolve()
    if Path(src).is_absolute():
        p = Path(src).resolve()
    if not p.exists() or not p.is_file():
        raise FileNotFoundError(f"Asset not found: {src}")
    return p


def iter_image_blocks(book: Dict[str, Any]):
    for section in all_sections(book):
        for block in section.get("blocks", []):
            if block.get("type") == "image" and block.get("src"):
                yield block


def inline_nodes(value: Any, fallback_text: str | None = None) -> List[Dict[str, Any]]:
    """Normalize rich inline content to a list of typed nodes."""
    if isinstance(value, list):
        return value
    if isinstance(value, dict) and isinstance(value.get("content"), list):
        return value["content"]
    if isinstance(value, str):
        return [{"type": "text", "text": value}]
    if fallback_text is not None:
        return [{"type": "text", "text": str(fallback_text)}]
    return []


def block_inlines(block: Dict[str, Any], key: str = "content", fallback_key: str = "text") -> List[Dict[str, Any]]:
    if isinstance(block.get(key), list):
        return block[key]
    return inline_nodes(block.get(fallback_key, ""))


def inline_plain_text(nodes: Sequence[Dict[str, Any]] | None) -> str:
    parts: List[str] = []
    for node in nodes or []:
        typ = node.get("type")
        if typ == "line_break":
            parts.append("\n")
        elif typ == "note_ref":
            continue
        else:
            parts.append(str(node.get("text", "")))
    return "".join(parts)


def item_inlines(item: Any) -> List[Dict[str, Any]]:
    if isinstance(item, str):
        return inline_nodes(item)
    if isinstance(item, dict):
        if isinstance(item.get("content"), list):
            return item["content"]
        if "text" in item:
            return inline_nodes(str(item.get("text", "")))
    return inline_nodes(str(item))


def notes_by_id(book: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {str(n["id"]): n for n in book.get("notes", []) or [] if n.get("id")}


def note_number_map(book: Dict[str, Any]) -> Dict[str, int]:
    return {str(n["id"]): i for i, n in enumerate(book.get("notes", []) or [], start=1)}


def iter_inline_nodes(book: Dict[str, Any]):
    for section in all_sections(book):
        for block in section.get("blocks", []):
            typ = block.get("type")
            if typ in ("paragraph", "heading2", "heading3", "quote", "callout"):
                for node in block_inlines(block):
                    yield section, block, node
                if typ == "callout" and isinstance(block.get("title_content"), list):
                    for node in block["title_content"]:
                        yield section, block, node
            elif typ in ("bullet_list", "numbered_list"):
                for item in block.get("items", []):
                    for node in item_inlines(item):
                        yield section, block, node
            elif typ == "table":
                for row in ([block.get("header", [])] if block.get("header") else []) + list(block.get("rows", [])):
                    for cell in row:
                        for node in item_inlines(cell):
                            yield section, block, node


def is_external_href(href: str) -> bool:
    parsed = urlparse(str(href or ""))
    return parsed.scheme in {"http", "https", "mailto", "tel"}


def collect_anchor_ids(book: Dict[str, Any]) -> set[str]:
    ids: set[str] = set()
    for section in all_sections(book):
        if section.get("id"):
            ids.add(str(section["id"]))
        for block in section.get("blocks", []):
            if block.get("id"):
                ids.add(str(block["id"]))
    return ids
