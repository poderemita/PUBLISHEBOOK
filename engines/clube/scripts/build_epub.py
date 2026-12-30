#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import mimetypes
import shutil
import tempfile
import uuid
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from common import (
    all_sections,
    block_inlines,
    edition_label,
    inline_plain_text,
    item_inlines,
    iter_image_blocks,
    iter_sections_with_group,
    load_book,
    load_defaults,
    merged_settings,
    note_number_map,
    notes_by_id,
    safe_asset_path,
    slugify,
    xml_id,
)

EPUB_NS = "http://www.idpf.org/2007/ops"

SECTION_ROLE_MAP = {
    "copyright": ("copyright-page", None),
    "dedication": ("dedication", "doc-dedication"),
    "epigraph": ("epigraph", "doc-epigraph"),
    "acknowledgements": ("acknowledgments", "doc-acknowledgments"),
    "references": ("bibliography", "doc-bibliography"),
    "introduction": ("introduction", "doc-introduction"),
    "part": ("part", "doc-part"),
    "chapter": ("chapter", "doc-chapter"),
    "conclusion": ("conclusion", "doc-conclusion"),
    "appendix": ("appendix", "doc-appendix"),
}

PRE_CONTENTS_ROLES = {"copyright", "license", "edition_note", "credits", "dedication", "epigraph", "about_author"}


def contents_spine_index(cover_present: bool, records: list) -> int:
    """Place generated contents after authorized pre-contents sections."""
    pre_contents_count = sum(
        1 for group, section, *_ in records
        if group == "front_matter" and str(section.get("role") or "").lower() in PRE_CONTENTS_ROLES
    )
    return (2 if cover_present else 1) + pre_contents_count


def section_semantics(section: dict, group: str) -> tuple[str | None, str | None]:
    role = str(section.get("role") or "").strip().lower()
    if role in SECTION_ROLE_MAP:
        return SECTION_ROLE_MAP[role]
    title = str(section.get("title") or "").strip().lower()
    if title.startswith("introduction"):
        return SECTION_ROLE_MAP["introduction"]
    if title.startswith("part "):
        return SECTION_ROLE_MAP["part"]
    if title.startswith("chapter "):
        return SECTION_ROLE_MAP["chapter"]
    if title.startswith("conclusion"):
        return SECTION_ROLE_MAP["conclusion"]
    if title.startswith("appendix"):
        return SECTION_ROLE_MAP["appendix"]
    if group == "chapters":
        return SECTION_ROLE_MAP["chapter"]
    return None, None


def xtext(value) -> str:
    return html.escape(str(value or ""), quote=False)


def xattr(value) -> str:
    return html.escape(str(value or ""), quote=True)


def media_type_for(path: Path) -> str:
    ext = path.suffix.lower()
    known = {
        ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
        ".gif": "image/gif", ".svg": "image/svg+xml", ".webp": "image/webp",
        ".css": "text/css", ".xhtml": "application/xhtml+xml",
    }
    if ext in known:
        return known[ext]
    guessed, _ = mimetypes.guess_type(path.name)
    if guessed:
        return guessed
    raise ValueError(f"Unsupported asset media type: {path.name}")


def inline_html(nodes, *, current_file: str, anchor_map, note_numbers, note_usage, used_notes) -> str:
    out = []
    for node in nodes or []:
        typ = node.get("type")
        text = xtext(node.get("text", ""))
        if typ == "text":
            out.append(text)
        elif typ == "strong":
            out.append(f"<strong>{text}</strong>")
        elif typ == "emphasis":
            out.append(f"<em>{text}</em>")
        elif typ == "code":
            out.append(f"<code>{text}</code>")
        elif typ == "small_caps":
            out.append(f'<span class="small-caps">{text}</span>')
        elif typ == "superscript":
            out.append(f"<sup>{text}</sup>")
        elif typ == "subscript":
            out.append(f"<sub>{text}</sub>")
        elif typ == "line_break":
            out.append("<br/>")
        elif typ == "link":
            out.append(f'<a href="{xattr(node.get("href", ""))}">{text}</a>')
        elif typ == "xref":
            target = str(node.get("target", ""))
            if target not in anchor_map:
                raise ValueError(f"Unresolved xref target: {target}")
            target_file, anchor, label = anchor_map[target]
            href = f"#{anchor}" if target_file == current_file else f"{quote(target_file)}#{xattr(anchor)}"
            label_text = text or xtext(label)
            out.append(f'<a href="{href}">{label_text}</a>')
        elif typ == "note_ref":
            nid = str(node.get("note_id", ""))
            if nid not in note_numbers:
                raise ValueError(f"Unknown note id: {nid}")
            note_usage[nid] += 1
            used_notes.append(nid)
            ref_id = f"fnref-{xml_id(nid)}-{note_usage[nid]}"
            out.append(
                f'<a epub:type="noteref" role="doc-noteref" class="noteref" id="{ref_id}" href="#fn-{xml_id(nid)}">'
                f'<sup>{note_numbers[nid]}</sup></a>'
            )
        else:
            raise ValueError(f"Unsupported inline type: {typ}")
    return "".join(out)


def block_html(block, *, asset_map, current_file, anchor_map, note_numbers, note_usage, used_notes) -> str:
    typ = block.get("type")
    bid = f' id="{xattr(xml_id(block["id"]))}"' if block.get("id") else ""
    def rich(nodes):
        return inline_html(nodes, current_file=current_file, anchor_map=anchor_map,
                           note_numbers=note_numbers, note_usage=note_usage, used_notes=used_notes)

    if typ == "paragraph":
        return f'<p{bid}>{rich(block_inlines(block))}</p>'
    if typ == "heading2":
        return f'<h2{bid}>{rich(block_inlines(block))}</h2>'
    if typ == "heading3":
        return f'<h3{bid}>{rich(block_inlines(block))}</h3>'
    if typ == "quote":
        cite = f'<cite>{xtext(block.get("attribution"))}</cite>' if block.get("attribution") else ""
        return f'<blockquote{bid}><p>{rich(block_inlines(block))}</p>{cite}</blockquote>'
    if typ in ("bullet_list", "numbered_list"):
        tag = "ul" if typ == "bullet_list" else "ol"
        items = "".join(f'<li>{rich(item_inlines(item))}</li>' for item in block.get("items", []))
        return f'<{tag}{bid}>{items}</{tag}>'
    if typ == "image":
        src = block.get("src")
        if not src:
            return ""
        packaged = asset_map[src]
        decorative = bool(block.get("decorative"))
        alt = "" if decorative else str(block.get("alt", ""))
        role = ' role="presentation"' if decorative else ""
        width = float(block.get("width_percent", 100))
        caption = block.get("caption")
        cap_html = f'<figcaption>{xtext(caption)}</figcaption>' if caption else ""
        return f'<figure{bid}><img src="../{xattr(packaged)}" alt="{xattr(alt)}" style="max-width:{width:.0f}%"{role}/>{cap_html}</figure>'
    if typ == "table":
        caption = f'<caption>{xtext(block.get("caption"))}</caption>' if block.get("caption") else ""
        head = ""
        if block.get("header"):
            header_cells = []
            for cell in block["header"]:
                cell_nodes = item_inlines(cell)
                cell_html = rich(cell_nodes)
                cell_text = inline_plain_text(cell_nodes).strip()
                if cell_text:
                    header_cells.append(f'<th scope="col">{cell_html}</th>')
                else:
                    # An empty corner/intersection cell is not a header. Rendering
                    # it as <td> avoids an inaccessible empty <th>.
                    header_cells.append('<td aria-hidden="true"></td>')
            head = "<thead><tr>" + "".join(header_cells) + "</tr></thead>"
        rows = "".join("<tr>" + "".join(f'<td>{rich(item_inlines(c))}</td>' for c in row) + "</tr>" for row in block.get("rows", []))
        return f'<div class="table-wrap"{bid}><table>{caption}{head}<tbody>{rows}</tbody></table></div>'
    if typ == "code_block":
        lang = xattr(block.get("language", ""))
        cls = f' class="language-{lang}"' if lang else ""
        caption = f'<div class="code-caption">{xtext(block.get("caption"))}</div>' if block.get("caption") else ""
        return f'<figure class="code-figure"{bid}>{caption}<pre><code{cls}>{xtext(block.get("code", ""))}</code></pre></figure>'
    if typ == "callout":
        title_nodes = block.get("title_content")
        title = rich(title_nodes) if title_nodes else xtext(block.get("title", ""))
        heading = f'<div class="callout-title">{title}</div>' if title else ""
        return f'<aside class="callout"{bid}>{heading}<p>{rich(block_inlines(block))}</p></aside>'
    if typ == "horizontal_rule":
        return f'<hr{bid}/>'
    if typ == "page_break":
        return '<div class="section-break" role="separator" aria-hidden="true"></div>'
    raise ValueError(f"Unsupported block type: {typ}")


def xhtml_document(title: str, body: str, language: str, body_type: str = "bodymatter") -> str:
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="{EPUB_NS}" xml:lang="{xattr(language)}" lang="{xattr(language)}">
<head>
  <meta charset="utf-8" />
  <title>{xtext(title)}</title>
  <link rel="stylesheet" type="text/css" href="../styles/book.css" />
</head>
<body epub:type="{xattr(body_type)}">
{body}
</body>
</html>
'''


def build(book_path: str | Path, output_path: str | Path) -> Path:
    book, base_dir = load_book(book_path)
    skill_root = Path(__file__).resolve().parents[1]
    defaults = load_defaults(skill_root)
    settings = merged_settings(book, defaults, "epub")
    meta = book["metadata"]
    lang = meta.get("language", "en")
    format_isbns = dict(meta.get("format_isbns") or {})
    dist = dict(book.get("distribution") or {})
    identifier_source = dist.get("identifier_source_file")
    identifier_activated = False
    if identifier_source:
        try:
            identifier_activated = safe_asset_path(base_dir, identifier_source).exists()
        except Exception:
            identifier_activated = False
    # ISBN incorporation is an explicit final-validation step. Metadata values alone
    # never activate it; the user-supplied edition identifier source file must exist.
    epub_isbn = (format_isbns.get("epub") or meta.get("isbn")) if identifier_activated else None
    # Once activated, the real EPUB ISBN becomes canonical and overrides any legacy
    # pre-ISBN UUID/identifier. Before activation, preserve the pre-ISBN identifier.
    identifier = (f"urn:isbn:{epub_isbn}" if epub_isbn else (meta.get("identifier") or f"urn:uuid:{uuid.uuid4()}"))
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = Path(output_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    # Pre-compute section files and all xref anchors.
    records = []
    counters = {"front_matter": 0, "chapters": 0, "back_matter": 0}
    prefixes = {"front_matter": "front", "chapters": "chapter", "back_matter": "back"}
    body_types = {"front_matter": "frontmatter", "chapters": "bodymatter", "back_matter": "backmatter"}
    anchor_map = {}
    for group, section in iter_sections_with_group(book):
        counters[group] += 1
        raw_sid = section.get("id") or f"{prefixes[group]}-{counters[group]:02d}-{slugify(section['title'])}"
        sid = xml_id(raw_sid, f"{prefixes[group]}-{counters[group]:02d}")
        fname = f"{sid}.xhtml"
        records.append((group, section, sid, fname, body_types[group]))
        if section.get("id"):
            anchor_map[str(section["id"])] = (fname, sid, section["title"])
        for block in section.get("blocks", []):
            if block.get("id"):
                label = inline_plain_text(block_inlines(block)) if block.get("type") in {"heading2", "heading3"} else str(block.get("caption") or block.get("title") or block["id"])
                anchor_map[str(block["id"])] = (fname, xml_id(block["id"]), label or str(block["id"]))

    notes = notes_by_id(book)
    note_numbers = note_number_map(book)

    with tempfile.TemporaryDirectory(prefix="ebook-edition-epub-") as td:
        root = Path(td)
        meta_inf = root / "META-INF"
        epub = root / "EPUB"
        text_dir = epub / "text"
        styles_dir = epub / "styles"
        images_dir = epub / "images"
        for d in (meta_inf, text_dir, styles_dir, images_dir):
            d.mkdir(parents=True, exist_ok=True)

        (root / "mimetype").write_text("application/epub+zip", encoding="ascii", newline="")
        (meta_inf / "container.xml").write_text('''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
''', encoding="utf-8")

        body_stack = settings.get("body_font_stack", "Georgia, 'Times New Roman', serif")
        heading_stack = settings.get("heading_font_stack", "Arial, Helvetica, sans-serif")
        line_height = float(settings.get("body_line_height", 1.5))
        indent = float(settings.get("paragraph_text_indent_em", 1.2))
        h1_ratio = float(settings.get("h1_ratio", 2.2))
        h2_ratio = float(settings.get("h2_ratio", 1.45))
        h3_ratio = float(settings.get("h3_ratio", 1.18))
        supporting_ratio = float(settings.get("supporting_text_ratio", 0.9))
        table_ratio = float(settings.get("table_text_ratio", 1.0))
        css = f'''html {{ -webkit-text-size-adjust: 100%; }}
body {{ font-family: {body_stack}; line-height: {line_height}; margin: 0 5%; }}
h1, h2, h3 {{ font-family: {heading_stack}; line-height: 1.2; break-after: avoid; }}
h1 {{ font-size: {h1_ratio}em; margin: 1.5em 0 1em; }}
h2 {{ font-size: {h2_ratio}em; margin: 1.4em 0 0.6em; }}
h3 {{ font-size: {h3_ratio}em; margin: 1.2em 0 0.5em; }}
p {{ margin: 0; text-indent: {indent}em; overflow-wrap: break-word; }}
h1 + p, h2 + p, h3 + p, blockquote p, figcaption, .callout p, .footnote p {{ text-indent: 0; }}
blockquote {{ margin: 1.2em 8%; font-style: italic; }}
blockquote cite {{ display: block; margin-top: 0.5em; text-align: right; font-style: normal; }}
figure {{ margin: 1.3em 0; text-align: center; }}
img {{ max-width: 100%; height: auto; }}
figcaption, .code-caption {{ font-size: {supporting_ratio}em; margin-top: 0.45em; }}
ul, ol {{ margin: 0.8em 0 0.8em 1.2em; }}
li {{ margin: 0.25em 0; }}
.section-break {{ margin: 1.5em 0; border-top: 1px solid currentColor; width: 25%; opacity: 0.45; }}
.title-page {{ text-align: center; margin-top: 20%; }}
.title-page .subtitle {{ font-size: 1.15em; }}
.title-page .author {{ margin-top: 2.5em; }}
.cover {{ text-align: center; margin: 0; padding: 0; }}
.cover img {{ max-height: 98vh; max-width: 100%; }}
nav ol {{ list-style: none; padding-left: 1em; }}
nav li {{ margin: 0.45em 0; }}
a {{ color: inherit; }}
.small-caps {{ font-variant: small-caps; }}
code {{ font-family: monospace; }}
pre {{ font-family: monospace; white-space: pre-wrap; overflow-wrap: anywhere; margin: 0.8em 0; }}
.callout {{ border-left: 0.25em solid currentColor; padding: 0.65em 0.9em; margin: 1em 0; }}
.callout-title {{ font-weight: bold; margin-bottom: 0.3em; }}
.table-wrap {{ overflow-x: auto; margin: 1em 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: {table_ratio}em; }}
th, td {{ border: 1px solid currentColor; padding: 0.35em; vertical-align: top; overflow-wrap: break-word; }}
th {{ font-weight: bold; }}
caption {{ font-size: {supporting_ratio}em; margin-bottom: 0.4em; }}
.footnotes {{ border-top: 1px solid currentColor; margin-top: 2em; padding-top: 0.8em; font-size: {supporting_ratio}em; }}
.footnote {{ margin: 0.5em 0; }}
.noteref {{ text-decoration: none; }}
.edition, .series-volume {{ text-align: center; text-indent: 0; margin: 0.45em 0; }}
@media (max-width: 480px) {{ body {{ margin: 0 4%; }} .table-wrap {{ max-width: 100%; }} th, td {{ padding: 0.28em; }} }}
'''
        (styles_dir / "book.css").write_text(css, encoding="utf-8")

        asset_map = {}
        used_names = set()
        def package_asset(src: str) -> str:
            if src in asset_map:
                return asset_map[src]
            original = safe_asset_path(base_dir, src)
            stem, ext = slugify(original.stem, "asset"), original.suffix.lower()
            candidate, n = f"{stem}{ext}", 2
            while candidate in used_names:
                candidate, n = f"{stem}-{n}{ext}", n + 1
            used_names.add(candidate)
            shutil.copy2(original, images_dir / candidate)
            rel = f"images/{candidate}"
            asset_map[src] = rel
            return rel

        cover_src = meta.get("cover_image")
        cover_rel = package_asset(cover_src) if cover_src else None
        for block in iter_image_blocks(book):
            package_asset(block["src"])

        docs, spine, toc_entries = [], [], []
        if cover_rel:
            cover_alt = meta.get("cover_alt") or f"Book cover for {meta.get('title', 'this publication')} by {meta.get('author', '')}".strip()
            cover_body = f'<section class="cover" epub:type="cover"><img src="../{xattr(cover_rel)}" alt="{xattr(cover_alt)}" /></section>'
            (text_dir / "cover.xhtml").write_text(xhtml_document("Cover", cover_body, lang, "cover"), encoding="utf-8")
            docs.append(("cover", "text/cover.xhtml", "Cover", "", "cover")); spine.append("cover")

        edition = edition_label(meta)
        series_volume = ""
        if meta.get("series") and meta.get("volume"):
            series_volume = f"{meta.get('series')} — Volume {meta.get('volume')}"
        elif meta.get("volume"):
            series_volume = f"Volume {meta.get('volume')}"
        elif meta.get("series"):
            series_volume = str(meta.get("series"))
        title_body = f'''<section class="title-page" epub:type="titlepage">
<h1>{xtext(meta.get("title"))}</h1>
{f'<p class="subtitle">{xtext(meta.get("subtitle"))}</p>' if meta.get("subtitle") else ''}
{f'<p class="series-volume">{xtext(series_volume)}</p>' if series_volume else ''}
<p class="edition">{xtext(edition)}</p>
<p class="author">{xtext(meta.get("author"))}</p></section>'''
        (text_dir / "title.xhtml").write_text(xhtml_document(meta.get("title"), title_body, lang, "frontmatter"), encoding="utf-8")
        docs.append(("title", "text/title.xhtml", "Title Page", "", "titlepage")); spine.append("title")

        section_records = []
        for group, section, sid, fname, body_type in records:
            used_notes, note_usage = [], Counter()
            semantic_type, semantic_role = section_semantics(section, group)
            semantic_attrs = ""
            if semantic_type:
                semantic_attrs += f' epub:type="{xattr(semantic_type)}"'
            if semantic_role:
                semantic_attrs += f' role="{xattr(semantic_role)}"'
            body = f'<section id="{xattr(sid)}"{semantic_attrs}><h1>{xtext(section["title"])}</h1>'
            for block in section.get("blocks", []):
                body += block_html(block, asset_map=asset_map, current_file=fname, anchor_map=anchor_map,
                                   note_numbers=note_numbers, note_usage=note_usage, used_notes=used_notes)
            unique_notes = list(dict.fromkeys(used_notes))
            if unique_notes:
                body += '<section class="footnotes" epub:type="footnotes"><h2>Notes</h2>'
                for nid in unique_notes:
                    note = notes[nid]
                    note_html = inline_html(note.get("content", []), current_file=fname, anchor_map=anchor_map,
                                            note_numbers=note_numbers, note_usage=Counter(), used_notes=[])
                    ref_count = max(1, int(note_usage.get(nid, 1)))
                    backlinks = " ".join(
                        f'<a href="#fnref-{xml_id(nid)}-{i}" aria-label="Back to reference {i}">â†©{i}</a>'
                        for i in range(1, ref_count + 1)
                    )
                    body += (f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{xml_id(nid)}">'
                             f'<p><span class="note-number">{note_numbers[nid]}.</span> {note_html} <span class="note-backlinks">{backlinks}</span></p></aside>')
                body += "</section>"
            body += "</section>"
            (text_dir / fname).write_text(xhtml_document(section["title"], body, lang, body_type), encoding="utf-8")
            item_id = f"doc-{sid}"
            docs.append((item_id, f"text/{fname}", section["title"], "", body_type)); spine.append(item_id)
            section_records.append((group, item_id, f"text/{fname}", section["title"]))
            if str(section.get("role") or "").lower() not in {"copyright", "license", "edition_note", "credits"}:
                toc_entries.append((section["title"], fname))

        toc_li = "".join(f'<li><a href="{quote(fname)}">{xtext(title)}</a></li>' for title, fname in toc_entries)
        contents_body = f'<section class="contents"><h1>Contents</h1><nav epub:type="toc" role="doc-toc" aria-label="Table of contents"><ol>{toc_li}</ol></nav></section>'
        (text_dir / "contents.xhtml").write_text(xhtml_document("Contents", contents_body, lang, "frontmatter"), encoding="utf-8")
        docs.append(("contents", "text/contents.xhtml", "Contents", "", "toc"))
        spine.insert(contents_spine_index(bool(cover_rel), records), "contents")

        nav_li = "".join(f'<li><a href="text/{quote(fname)}">{xtext(title)}</a></li>' for title, fname in toc_entries)
        landmark_items = ['<li><a epub:type="toc" href="text/contents.xhtml">Contents</a></li>']
        if cover_rel: landmark_items.insert(0, '<li><a epub:type="cover" href="text/cover.xhtml">Cover</a></li>')
        landmark_items.append('<li><a epub:type="titlepage" href="text/title.xhtml">Title Page</a></li>')
        first_ch = next((r for r in section_records if r[0] == "chapters"), section_records[0] if section_records else None)
        if first_ch: landmark_items.append(f'<li><a epub:type="bodymatter" href="{xattr(first_ch[2])}">Start Reading</a></li>')
        nav = f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="{EPUB_NS}" xml:lang="{xattr(lang)}" lang="{xattr(lang)}">
<head><meta charset="utf-8"/><title>Navigation</title></head><body>
<nav epub:type="toc" role="doc-toc" id="toc" title="Table of contents"><h1>Contents</h1><ol>{nav_li}</ol></nav>
<nav epub:type="landmarks" title="Landmarks"><h2>Landmarks</h2><ol>{''.join(landmark_items)}</ol></nav>
</body></html>'''
        (epub / "nav.xhtml").write_text(nav, encoding="utf-8")

        # Legacy NCX navigation is retained for distributor compatibility.
        # EPUB 3 uses nav.xhtml as the normative navigation document, but
        # Lulu Global Distribution currently requires a complete NCX file.
        ncx_points = []
        for idx, (title, fname) in enumerate(toc_entries, start=1):
            ncx_points.append(
                f'<navPoint id="navPoint-{idx}" playOrder="{idx}">'
                f'<navLabel><text>{xtext(title)}</text></navLabel>'
                f'<content src="text/{xattr(quote(fname))}"/>'
                f'</navPoint>'
            )
        ncx = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" "http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1" xml:lang="{xattr(lang)}">
<head>
  <meta name="dtb:uid" content="{xattr(identifier)}"/>
  <meta name="dtb:depth" content="1"/>
  <meta name="dtb:totalPageCount" content="0"/>
  <meta name="dtb:maxPageNumber" content="0"/>
</head>
<docTitle><text>{xtext(meta.get("title"))}</text></docTitle>
<docAuthor><text>{xtext(meta.get("author"))}</text></docAuthor>
<navMap>{''.join(ncx_points)}</navMap>
</ncx>'''
        (epub / "toc.ncx").write_text(ncx, encoding="utf-8")

        manifest_lines = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>', '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>', '<item id="css" href="styles/book.css" media-type="text/css"/>']
        for item_id, href, _title, props, _typ in docs:
            prop_attr = f' properties="{props}"' if props else ""
            manifest_lines.append(f'<item id="{xattr(item_id)}" href="{xattr(href)}" media-type="application/xhtml+xml"{prop_attr}/>')
        for src, rel in asset_map.items():
            p = epub / rel
            aid = f"img-{slugify(Path(rel).stem)}"
            props = ' properties="cover-image"' if cover_src and src == cover_src else ""
            manifest_lines.append(f'<item id="{xattr(aid)}" href="{xattr(rel)}" media-type="{xattr(media_type_for(p))}"{props}/>')

        subtitle_xml = ""
        if meta.get("subtitle"):
            subtitle_xml = f'<dc:title id="subtitle">{xtext(meta["subtitle"])}</dc:title><meta refines="#subtitle" property="title-type">subtitle</meta>'
        description = f'<dc:description>{xtext(meta.get("description"))}</dc:description>' if meta.get("description") else ""
        publisher = f'<dc:publisher>{xtext(meta.get("publisher"))}</dc:publisher>' if meta.get("publisher") else ""
        rights = f'<dc:rights>{xtext(meta.get("rights"))}</dc:rights>' if meta.get("rights") else ""

        a11y = meta.get("accessibility") or {}
        access_modes = list(a11y.get("access_modes") or ["textual"])
        if any(not b.get("decorative") for b in iter_image_blocks(book)) and "visual" not in access_modes:
            access_modes.append("visual")
        features = set(a11y.get("features") or []) | {"tableOfContents", "readingOrder", "structuralNavigation"}
        informative = [b for b in iter_image_blocks(book) if not b.get("decorative")]
        if informative and all(str(b.get("alt", "")).strip() for b in informative):
            features.add("alternativeText")
        a11y_meta = []
        for val in access_modes: a11y_meta.append(f'<meta property="schema:accessMode">{xtext(val)}</meta>')
        for val in a11y.get("access_mode_sufficient", []) or []: a11y_meta.append(f'<meta property="schema:accessModeSufficient">{xtext(val)}</meta>')
        for val in sorted(features): a11y_meta.append(f'<meta property="schema:accessibilityFeature">{xtext(val)}</meta>')
        for val in a11y.get("hazards", []) or []: a11y_meta.append(f'<meta property="schema:accessibilityHazard">{xtext(val)}</meta>')
        if a11y.get("summary"): a11y_meta.append(f'<meta property="schema:accessibilitySummary">{xtext(a11y["summary"])}</meta>')

        opf = f'''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="{xattr(lang)}" prefix="schema: http://schema.org/">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="pub-id">{xtext(identifier)}</dc:identifier>
  <dc:title id="main-title">{xtext(meta.get("title"))}</dc:title><meta refines="#main-title" property="title-type">main</meta>
  {subtitle_xml}<dc:creator>{xtext(meta.get("author"))}</dc:creator><dc:language>{xtext(lang)}</dc:language>
  {publisher}{description}{rights}<meta property="dcterms:modified">{modified}</meta>{''.join(a11y_meta)}
</metadata><manifest>{''.join(manifest_lines)}</manifest><spine toc="ncx">{''.join(f'<itemref idref="{xattr(i)}"/>' for i in spine)}</spine></package>'''
        (epub / "content.opf").write_text(opf, encoding="utf-8")

        if out.exists(): out.unlink()
        with zipfile.ZipFile(out, "w") as zf:
            zf.write(root / "mimetype", "mimetype", compress_type=zipfile.ZIP_STORED)
            for path in sorted(root.rglob("*")):
                if path.is_file() and path.name != "mimetype":
                    zf.write(path, path.relative_to(root).as_posix(), compress_type=zipfile.ZIP_DEFLATED)
    return out


def main():
    ap = argparse.ArgumentParser(description="Build a reflowable EPUB 3.3 publication from book.json")
    ap.add_argument("book_json"); ap.add_argument("output_epub")
    args = ap.parse_args(); print(build(args.book_json, args.output_epub))


if __name__ == "__main__": main()
