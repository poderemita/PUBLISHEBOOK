#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import os
import shutil
import subprocess
from collections import Counter
from pathlib import Path

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    ActionFlowable, BaseDocTemplate, Frame, HRFlowable, Image, KeepTogether, ListFlowable, ListItem,
    NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted
)
from reportlab.platypus.tableofcontents import TableOfContents

from common import (
    block_inlines, edition_label, inline_plain_text, item_inlines, load_book, load_defaults,
    merged_settings, note_number_map, notes_by_id, safe_asset_path, slugify, xml_id
)



def verify_embedded_fonts(path: Path) -> None:
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(str(path))
    unembedded = set()

    def used_fonts(stream, resources, seen_forms):
        used = set()
        if stream is None:
            return used
        content = ContentStream(stream, reader)
        current_font = None
        for operands, operator in content.operations:
            if operator == b"Tf":
                current_font = str(operands[0])
            elif operator in (b"Tj", b"TJ", b"'", b'"') and current_font:
                font_ref = (resources.get("/Font", {}) or {}).get(current_font)
                if font_ref is not None:
                    used.add(font_ref)
            elif operator == b"Do":
                xobjects = resources.get("/XObject", {}) or {}
                ref = xobjects.get(str(operands[0]))
                if ref is None:
                    continue
                form = ref.get_object()
                if form.get("/Subtype") != "/Form":
                    continue
                identity = (id(ref.pdf), ref.idnum, ref.generation) if hasattr(ref, "idnum") else id(form)
                if identity in seen_forms:
                    continue
                seen_forms.add(identity)
                child_resources = form.get("/Resources") or resources
                used.update(used_fonts(form, child_resources, seen_forms))
        return used

    for page in reader.pages:
        resources = page.get("/Resources") or {}
        for ref in used_fonts(page.get_contents(), resources, set()):
            font = ref.get_object()
            descendants = font.get("/DescendantFonts", [])
            candidates = [item.get_object() for item in descendants] if descendants else [font]
            for candidate in candidates:
                descriptor = candidate.get("/FontDescriptor")
                descriptor = descriptor.get_object() if descriptor else None
                embedded = descriptor and any(descriptor.get(key) for key in ("/FontFile", "/FontFile2", "/FontFile3"))
                if not embedded:
                    unembedded.add(str(candidate.get("/BaseFont", "unknown")))
    if unembedded:
        raise RuntimeError("Ghostscript unavailable and PDF has unembedded fonts: " + ", ".join(sorted(unembedded)))


def normalize_pdf_fonts(path: Path) -> None:
    """Normalize final PDF with embedded/subset fonts using Ghostscript.

    ReportLab may retain Base-14 font resources even when the visible book uses
    embedded TrueType fonts. The production PDF must not ship with unembedded
    font resources, so pdfwrite is a hard finalization gate in this runtime.
    """
    gs = shutil.which("gs")
    if not gs:
        # ReportLab embeds the registered TrueType fonts directly. On Windows
        # hosts without Ghostscript, accept the PDF only when every used font
        # resource can be verified as embedded in its descriptor.
        verify_embedded_fonts(path)
        return
    tmp = path.with_suffix(".font-normalized.pdf")
    cmd = [
        gs, "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4", "-dPDFSETTINGS=/prepress",
        "-dEmbedAllFonts=true", "-dSubsetFonts=true", "-dCompressFonts=true",
        f"-sOutputFile={tmp}", str(path),
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0 or not tmp.exists() or tmp.stat().st_size == 0:
        raise RuntimeError(f"Ghostscript PDF normalization failed: {proc.stderr[-2000:]}")
    tmp.replace(path)

def esc(value) -> str:
    return html.escape(str(value or ""), quote=False)


def register_font_family(settings, base_dir: Path):
    """Register embedded TrueType fonts for deterministic PDF delivery.

    User-supplied body fonts remain supported. When none are supplied, the
    runtime's DejaVu family is used as an embedded production fallback; font
    binaries are never copied into the release package.
    """
    files = settings.get("body_font_files")
    if isinstance(files, dict) and files.get("regular"):
        names = {
            "regular": settings.get("body_font", "BookBodyCustom"),
            "bold": settings.get("body_font_bold", "BookBodyCustom-Bold"),
            "italic": settings.get("body_font_italic", "BookBodyCustom-Italic"),
            "bold_italic": settings.get("body_font_bold_italic", "BookBodyCustom-BoldItalic"),
        }
        registered = {}
        for key, rel in files.items():
            if key not in names or not rel:
                continue
            fp = safe_asset_path(base_dir, rel)
            pdfmetrics.registerFont(TTFont(names[key], str(fp)))
            registered[key] = names[key]
        if registered.get("regular"):
            family = settings.get("body_family_name", "BookBodyFamily")
            pdfmetrics.registerFontFamily(
                family,
                normal=registered["regular"],
                bold=registered.get("bold", registered["regular"]),
                italic=registered.get("italic", registered["regular"]),
                boldItalic=registered.get("bold_italic", registered.get("bold", registered["regular"])),
            )
            settings["body_font"] = family
            return

    linux_fonts = {
        "BookSerif": Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"),
        "BookSerif-Bold": Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
        "BookSerif-Italic": Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"),
        "BookSerif-BoldItalic": Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"),
        "BookSans": Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        "BookSans-Bold": Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        "BookSans-Italic": Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"),
        "BookMono": Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    }
    windows_fonts_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    windows_fonts = {
        "BookSerif": windows_fonts_dir / "georgia.ttf",
        "BookSerif-Bold": windows_fonts_dir / "georgiab.ttf",
        "BookSerif-Italic": windows_fonts_dir / "georgiai.ttf",
        "BookSerif-BoldItalic": windows_fonts_dir / "georgiaz.ttf",
        "BookSans": windows_fonts_dir / "arial.ttf",
        "BookSans-Bold": windows_fonts_dir / "arialbd.ttf",
        "BookSans-Italic": windows_fonts_dir / "ariali.ttf",
        "BookMono": windows_fonts_dir / "consola.ttf",
    }
    font_paths = linux_fonts if all(path.is_file() for path in linux_fonts.values()) else windows_fonts
    for name, path in font_paths.items():
        if not path.is_file():
            raise FileNotFoundError(f"Embedded PDF fallback font unavailable: {path}")
        pdfmetrics.registerFont(TTFont(name, str(path)))
    pdfmetrics.registerFontFamily(
        "BookSerif", normal="BookSerif", bold="BookSerif-Bold",
        italic="BookSerif-Italic", boldItalic="BookSerif-BoldItalic"
    )
    settings.update({
        "body_font": "BookSerif",
        "h1_font": "BookSans-Bold",
        "h2_font": "BookSans-Bold",
        "h3_font": "BookSans-Bold",
        "caption_font": "BookSans",
        "code_font": "BookMono",
        "sans_font": "BookSans",
        "sans_bold_font": "BookSans-Bold",
        "body_italic_font": "BookSerif-Italic",
        "mono_font": "BookMono",
    })


def pdf_anchor(value: str) -> str:
    return f"a-{xml_id(value)}"


def inline_pdf(nodes, anchor_map, note_numbers, note_refs, *, allow_notes=True) -> str:
    out = []
    for node in nodes or []:
        typ = node.get("type")
        text = esc(node.get("text", ""))
        if typ == "text": out.append(text)
        elif typ == "strong": out.append(f"<b>{text}</b>")
        elif typ == "emphasis": out.append(f"<i>{text}</i>")
        elif typ == "code": out.append(f'<font name="BookMono">{text}</font>')
        elif typ == "small_caps": out.append(text.upper())
        elif typ == "superscript": out.append(f"<super>{text}</super>")
        elif typ == "subscript": out.append(f"<sub>{text}</sub>")
        elif typ == "line_break": out.append("<br/>")
        elif typ == "link": out.append(f'<link href="{html.escape(str(node.get("href", "")), quote=True)}">{text}</link>')
        elif typ == "xref":
            target = str(node.get("target", ""))
            if target not in anchor_map: raise ValueError(f"Unresolved xref target: {target}")
            dest, label = anchor_map[target]
            out.append(f'<link href="#{dest}">{text or esc(label)}</link>')
        elif typ == "note_ref":
            if not allow_notes: continue
            nid = str(node.get("note_id", ""))
            if nid not in note_numbers: raise ValueError(f"Unknown note id: {nid}")
            note_refs[nid] += 1
            out.append(f'<super><link href="#note-{xml_id(nid)}">{note_numbers[nid]}</link></super>')
        else: raise ValueError(f"Unsupported inline type: {typ}")
    return "".join(out)


class BookDocTemplate(BaseDocTemplate):
    def __init__(self, filename, meta, settings, **kwargs):
        self.meta = meta; self.settings = settings; self.running_title = ""
        super().__init__(filename, **kwargs)

    def afterFlowable(self, flowable):
        level = getattr(flowable, "_ebook_heading_level", None)
        if level is None: return
        text = getattr(flowable, "_ebook_heading_text", "")
        key = getattr(flowable, "_ebook_bookmark", None)
        if not key: return
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(text, key, level=level, closed=False)
        # Printed/digital Contents remains book-level; subheadings stay available
        # as PDF bookmarks without inflating the visible TOC.
        if level == 0 and getattr(flowable, "_ebook_include_in_toc", True):
            self.notify("TOCEntry", (0, text, self.page, key))
            self.running_title = text


def make_heading(text_markup, display_text, style, level, key, include_in_toc=True):
    p = Paragraph(f'<a name="{key}"/>{text_markup}', style)
    p._ebook_heading_level = level; p._ebook_heading_text = str(display_text); p._ebook_bookmark = key
    p._ebook_include_in_toc = include_in_toc
    return p


def page_decor(canvas, doc):
    canvas.saveState()
    meta = getattr(doc, "meta", {})
    settings = getattr(doc, "settings", {})
    canvas.setTitle(str(meta.get("title", ""))); canvas.setAuthor(str(meta.get("author", "")))
    if doc.page > 1:
        canvas.setFont(settings.get("sans_font", "BookSans"), 8)
        canvas.drawCentredString(doc.pagesize[0] / 2, 0.34 * inch, str(doc.page))
        if settings.get("running_heads") and getattr(doc, "running_title", ""):
            canvas.setFont(settings.get("sans_font", "BookSans"), 7.5)
            canvas.drawString(doc.leftMargin, doc.pagesize[1] - 0.34 * inch, str(doc.running_title)[:80])
    canvas.restoreState()


def print_page_decor(canvas, doc):
    """Set print metadata at page start; folios are drawn at page end only on content pages."""
    canvas.saveState()
    meta = getattr(doc, "meta", {})
    canvas.setTitle(str(meta.get("title", "")))
    canvas.setAuthor(str(meta.get("author", "")))
    canvas.restoreState()


def print_page_end(canvas, doc):
    if getattr(doc, "_curPageFlowableCount", 0) <= 0:
        return
    canvas.saveState()
    meta = getattr(doc, "meta", {})
    settings = getattr(doc, "settings", {})
    # Keep folios and running heads inside Clube 20 mm safety.
    safe = 20 / 25.4 * inch + 3
    if doc.page > 1:
        canvas.setFont(settings.get("sans_font", "BookSans"), 8)
        canvas.drawCentredString(doc.pagesize[0] / 2, safe + 4, str(doc.page))
        if settings.get("running_heads") and getattr(doc, "running_title", ""):
            canvas.setFont(settings.get("sans_font", "BookSans"), 7.5)
            inner = float(settings.get("print_inner_margin_in", 25/25.4)) * inch
            outer = float(settings.get("print_outer_margin_in", 20/25.4)) * inch
            left = inner if doc.page % 2 == 1 else outer
            canvas.drawString(left, doc.pagesize[1] - safe - 4, str(doc.running_title)[:80])
    canvas.restoreState()


class EnsureRecto(ActionFlowable):
    """After a page break, leave an even verso blank when needed for a right-hand start."""
    def __init__(self):
        super().__init__(())

    def apply(self, doc):
        if doc.page and doc.page % 2 == 0:
            doc.handle_pageBreak()


def fit_image(path: Path, max_w: float, max_h: float, width_percent: float = 100.0):
    with PILImage.open(path) as im: w, h = im.size
    target_w = max_w * min(max(float(width_percent), 10.0), 100.0) / 100.0
    ratio = min(target_w / w, max_h / h)
    return Image(str(path), width=w * ratio, height=h * ratio)


def build_styles(settings, language: str):
    styles = getSampleStyleSheet(); lang = str(language or "en").split("-")[0]
    body = ParagraphStyle("BookBody", parent=styles["BodyText"],
        fontName=settings.get("body_font", "Times-Roman"), fontSize=float(settings.get("body_font_size_pt", 10.8)),
        leading=float(settings.get("body_leading_pt", 14.0)), spaceAfter=5, firstLineIndent=14,
        alignment=TA_LEFT, allowWidows=0, allowOrphans=0, hyphenationLang=lang)
    first = ParagraphStyle("BookBodyFirst", parent=body, firstLineIndent=0)
    h1 = ParagraphStyle("BookH1", parent=styles["Heading1"], fontName=settings.get("h1_font", "Helvetica-Bold"),
        fontSize=float(settings.get("h1_size_pt", 24)), leading=float(settings.get("h1_leading_pt", 28)), spaceBefore=10, spaceAfter=16, keepWithNext=True)
    h2 = ParagraphStyle("BookH2", parent=styles["Heading2"], fontName=settings.get("h2_font", "Helvetica-Bold"),
        fontSize=float(settings.get("h2_size_pt", 16)), leading=float(settings.get("h2_leading_pt", 20)), spaceBefore=14, spaceAfter=7, keepWithNext=True)
    h3 = ParagraphStyle("BookH3", parent=styles["Heading3"], fontName=settings.get("h3_font", "Helvetica-Bold"),
        fontSize=float(settings.get("h3_size_pt", 12.5)), leading=float(settings.get("h3_leading_pt", 16)), spaceBefore=10, spaceAfter=5, keepWithNext=True)
    quote = ParagraphStyle("BookQuote", parent=body, leftIndent=24, rightIndent=24, firstLineIndent=0, fontName=settings.get("body_italic_font", "BookSerif-Italic"), spaceBefore=8, spaceAfter=8)
    caption_size = float(settings.get("caption_size_pt", 9.0))
    caption = ParagraphStyle("BookCaption", parent=body, fontName=settings.get("caption_font", "Helvetica"), fontSize=caption_size, leading=caption_size * 1.25, firstLineIndent=0, alignment=TA_CENTER)
    title = ParagraphStyle("BookTitle", parent=h1, fontSize=float(settings.get("title_size_pt", 30)), leading=float(settings.get("title_leading_pt", 34)), alignment=TA_CENTER, spaceAfter=14)
    subtitle = ParagraphStyle("BookSubtitle", parent=body, fontName=settings.get("sans_font", "BookSans"), fontSize=float(settings.get("subtitle_size_pt", 14)), leading=float(settings.get("subtitle_leading_pt", 18)), alignment=TA_CENTER, firstLineIndent=0, spaceAfter=24, hyphenationLang=None)
    author = ParagraphStyle("BookAuthor", parent=body, fontName=settings.get("sans_font", "BookSans"), fontSize=11, alignment=TA_CENTER, firstLineIndent=0)
    toc_title = ParagraphStyle("TOCTitle", parent=h1, fontSize=float(settings.get("toc_title_size_pt", 22)), alignment=TA_LEFT)
    toc_l0_size = float(settings.get("toc_body_size_pt", 10.5))
    toc_l1_size = float(settings.get("toc_level1_size_pt", 9.5))
    toc_l2_size = float(settings.get("toc_level2_size_pt", 9.0))
    toc_space = float(settings.get("toc_entry_space_before_pt", 1.0))
    toc_l0 = ParagraphStyle("TOC0", fontName=settings.get("body_font", "BookSerif"), fontSize=toc_l0_size, leading=toc_l0_size * 1.2, leftIndent=0, firstLineIndent=0, spaceBefore=toc_space)
    toc_l1 = ParagraphStyle("TOC1", fontName=settings.get("body_font", "BookSerif"), fontSize=toc_l1_size, leading=toc_l1_size * 1.2, leftIndent=12, firstLineIndent=0, spaceBefore=toc_space)
    toc_l2 = ParagraphStyle("TOC2", fontName=settings.get("body_font", "BookSerif"), fontSize=toc_l2_size, leading=toc_l2_size * 1.2, leftIndent=24, firstLineIndent=0, spaceBefore=toc_space)
    note_size = float(settings.get("note_size_pt", 9.0))
    note = ParagraphStyle("BookNote", parent=body, fontSize=note_size, leading=note_size * 1.22, firstLineIndent=0, leftIndent=10)
    notes_heading = ParagraphStyle("BookNotesHeading", parent=h2, fontSize=12, leading=15, spaceBefore=14, spaceAfter=5)
    code = ParagraphStyle("BookCode", parent=body, fontName=settings.get("code_font", "Courier"), fontSize=float(settings.get("code_size_pt", 8.3)), leading=float(settings.get("code_leading_pt", 10.5)), firstLineIndent=0, leftIndent=6, rightIndent=6, spaceBefore=6, spaceAfter=6)
    callout = ParagraphStyle("BookCallout", parent=body, firstLineIndent=0, leftIndent=6, rightIndent=6, borderWidth=0.5, borderColor=colors.grey, borderPadding=7, spaceBefore=8, spaceAfter=8)
    table_size = float(settings.get("table_size_pt", 9.0))
    table_cell = ParagraphStyle("TableCell", parent=body, fontSize=table_size, leading=table_size * 1.2, firstLineIndent=0, spaceAfter=0)
    return locals()


def add_blocks(story, blocks, base_dir, st, max_w, max_h, section_key, anchor_map, notes, note_numbers, counters):
    first_body = True; sub_counter = 0; note_refs = Counter()
    for block in blocks:
        typ = block.get("type"); anchor_tag = ""
        if block.get("id"):
            anchor_tag = f'<a name="{pdf_anchor(block["id"])}"/>'
        rich = lambda nodes, allow_notes=True: inline_pdf(nodes, anchor_map, note_numbers, note_refs, allow_notes=allow_notes)
        if typ == "paragraph":
            inlines = block_inlines(block)
            style = st["first"] if first_body else st["body"]
            if inline_plain_text(inlines).strip().endswith(":"):
                style = ParagraphStyle(f"{style.name}KeepNext", parent=style, keepWithNext=True)
            story.append(Paragraph(anchor_tag + rich(inlines), style)); first_body = False
        elif typ == "heading2":
            sub_counter += 1; key = pdf_anchor(block.get("id")) if block.get("id") else f"{section_key}-h2-{sub_counter}"
            markup = rich(block_inlines(block)); display = inline_plain_text(block_inlines(block))
            story.append(make_heading(markup, display, st["h2"], 1, key)); first_body = True
        elif typ == "heading3":
            sub_counter += 1; key = pdf_anchor(block.get("id")) if block.get("id") else f"{section_key}-h3-{sub_counter}"
            markup = rich(block_inlines(block)); display = inline_plain_text(block_inlines(block))
            story.append(make_heading(markup, display, st["h3"], 2, key)); first_body = True
        elif typ == "quote":
            text = anchor_tag + rich(block_inlines(block))
            if block.get("attribution"): text += f'<br/><font name="BookSans">- {esc(block["attribution"])}</font>'
            story.append(Paragraph(text, st["quote"])); first_body = False
        elif typ in ("bullet_list", "numbered_list"):
            items = []
            for i, item in enumerate(block.get("items", [])):
                prefix = anchor_tag if i == 0 else ""
                items.append(ListItem(Paragraph(prefix + rich(item_inlines(item)), st["body"]), leftIndent=12))
            story.append(ListFlowable(items, bulletType="bullet" if typ == "bullet_list" else "1", leftIndent=22, bulletFontName=st["body"].fontName, bulletFontSize=8)); story.append(Spacer(1, 5)); first_body = False
        elif typ == "image":
            img_path = safe_asset_path(base_dir, block["src"]); img = fit_image(img_path, max_w, max_h * 0.62, block.get("width_percent", 100))
            flows = []
            if anchor_tag: flows.append(Paragraph(anchor_tag, st["caption"]))
            flows.append(img)
            caption = block.get("caption")
            if caption:
                if block.get("numbered"):
                    counters["figure"] += 1
                    label = "Figura" if st["lang"] == "pt" else "Figure"
                    caption = f"{label} {counters['figure']}. {caption}"
                flows += [Spacer(1, 4), Paragraph(esc(caption), st["caption"])]
            story.append(KeepTogether(flows)); story.append(Spacer(1, 8)); first_body = False
        elif typ == "table":
            rows = []
            if block.get("header"):
                rows.append([Paragraph(rich(item_inlines(c)), st["table_cell"]) for c in block["header"]])
            rows.extend([[Paragraph(rich(item_inlines(c)), st["table_cell"]) for c in row] for row in block.get("rows", [])])
            ncols = max((len(r) for r in rows), default=1); col_widths = [max_w / ncols] * ncols
            tbl = Table(rows, colWidths=col_widths, repeatRows=1 if block.get("header") else 0, hAlign="LEFT")
            ts = [("GRID", (0,0), (-1,-1), 0.35, colors.grey), ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4), ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]
            if block.get("header"): ts += [("FONTNAME", (0,0), (-1,0), st["h2"].fontName)]
            tbl.setStyle(TableStyle(ts))
            if anchor_tag: story.append(Paragraph(anchor_tag, st["caption"]))
            caption = block.get("caption")
            if caption:
                if block.get("numbered"): counters["table"] += 1; caption = f"Table {counters['table']}. {caption}"
                if block.get("numbered") and st["lang"] == "pt": caption = caption.replace("Table ", "Tabela ", 1)
                story.append(Paragraph(esc(caption), st["caption"])); story.append(Spacer(1, 4))
            story.append(tbl); story.append(Spacer(1, 8)); first_body = False
        elif typ == "code_block":
            if anchor_tag: story.append(Paragraph(anchor_tag, st["caption"]))
            if block.get("caption"): story.append(Paragraph(esc(block["caption"]), st["caption"]))
            max_chars = max(40, int(max_w / (float(st["code"].fontSize) * 0.62)))
            story.append(Preformatted(str(block.get("code", "")), st["code"], maxLineLength=max_chars, splitChars=" /._-")); first_body = False
        elif typ == "callout":
            title = block.get("title") or inline_plain_text(block.get("title_content", []))
            content = rich(block_inlines(block)); markup = anchor_tag + (f"<b>{esc(title)}</b><br/>" if title else "") + content
            story.append(Paragraph(markup, st["callout"])); first_body = False
        elif typ == "horizontal_rule":
            if anchor_tag: story.append(Paragraph(anchor_tag, st["caption"]))
            story.append(HRFlowable(width="28%", thickness=0.6, spaceBefore=8, spaceAfter=8, hAlign="CENTER")); first_body = False
        elif typ == "page_break": story.append(PageBreak()); first_body = True
        else: raise ValueError(f"Unsupported block type: {typ}")

    used = [nid for nid in notes if note_refs.get(nid)]
    if used:
        notes_label = "Notas" if st["lang"] == "pt" else "Notes"
        headings = [inline_plain_text(block_inlines(block)).strip().casefold()
                    for block in blocks if block.get("type") in {"heading2", "heading3"}]
        source_notes_heading = any(
            "notas de fontes" in title or "source notes" in title for title in headings
        )
        if not source_notes_heading:
            story.append(Paragraph(notes_label, st["notes_heading"]))
        for nid in used:
            note = notes[nid]; num = note_numbers[nid]
            note_markup = inline_pdf(note.get("content", []), anchor_map, note_numbers, Counter(), allow_notes=False)
            story.append(Paragraph(f'<a name="note-{xml_id(nid)}"/><b>{num}.</b> {note_markup}', st["note"]))
    return note_refs


def split_front_matter(front):
    """Return sections before and after generated contents in author order.

    An about_author section is pre-contents only when the project places it in
    front_matter. The same role in back_matter remains post-text.
    """
    pre_contents_roles = {"copyright", "license", "edition_note", "credits", "dedication", "epigraph", "about_author"}
    before_contents, after_contents = [], []
    for section in front:
        role = str(section.get("role") or "").lower()
        (before_contents if role in pre_contents_roles else after_contents).append(section)
    return before_contents, after_contents


def front_matter_requires_recto(section, index):
    """Keep approved recto starts without inserting a blank before reader notes."""
    role = str(section.get("role") or "").lower()
    return index == 0 and role != "note_to_reader"


def build(book_path: str | Path, output_path: str | Path, *, print_mode: bool = False) -> Path:
    book, base_dir = load_book(book_path); skill_root = Path(__file__).resolve().parents[1]
    defaults = load_defaults(skill_root); settings = merged_settings(book, defaults, "pdf"); meta = book["metadata"]
    register_font_family(settings, base_dir)
    out = Path(output_path).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    if print_mode:
        from platform_profile import resolve_print
        profile = resolve_print(book)
        page_w, page_h = (v / 25.4 * inch for v in profile['trim_mm'])
        marker_allowance = 5.0
        top = bottom = outer = 20 / 25.4 * inch + marker_allowance
        inner = 25 / 25.4 * inch + marker_allowance
        settings['print_inner_margin_in'] = inner / inch
        settings['print_outer_margin_in'] = outer / inch
    else:
        page_w, page_h = float(settings.get("page_width_in", 6.0))*inch, float(settings.get("page_height_in", 9.0))*inch
        top, bottom = float(settings.get("margin_top_in", 0.65))*inch, float(settings.get("margin_bottom_in", 0.7))*inch
        inner, outer = float(settings.get("margin_inner_in", 0.75))*inch, float(settings.get("margin_outer_in", 0.65))*inch
    max_w, max_h = page_w-inner-outer, page_h-top-bottom
    doc = BookDocTemplate(str(out), meta, settings, pagesize=(page_w,page_h), leftMargin=inner,rightMargin=outer,topMargin=top,bottomMargin=bottom, title=str(meta.get("title","")), author=str(meta.get("author","")))
    if print_mode:
        trim_box = (0, 0, page_w, page_h)
        bleed_box = (0, 0, page_w, page_h)
        odd = PageTemplate(id="print-odd", frames=[Frame(inner,bottom,max_w,max_h,id="normal-odd")], onPage=print_page_decor, onPageEnd=print_page_end, pagesize=(page_w,page_h), trimBox=trim_box, bleedBox=bleed_box)
        even = PageTemplate(id="print-even", frames=[Frame(outer,bottom,max_w,max_h,id="normal-even")], onPage=print_page_decor, onPageEnd=print_page_end, pagesize=(page_w,page_h), trimBox=trim_box, bleedBox=bleed_box)
        doc.addPageTemplates([odd, even])
    else:
        doc.addPageTemplates(PageTemplate(id="book", frames=[Frame(inner,bottom,max_w,max_h,id="normal")], onPage=page_decor))
    st = build_styles(settings, meta.get("language", "en")); story = []
    if print_mode:
        # Alternate using ReportLab's explicit cycle so manual and recto blank
        # page breaks cannot desynchronize the physical left/right page parity.
        story.append(NextPageTemplate(["print-even", "print-odd"]))

    # Cross-reference destinations.
    anchor_map = {}
    for section in [s for g in ("front_matter","chapters","back_matter") for s in book.get(g,[]) or []]:
        if section.get("id"): anchor_map[str(section["id"])] = (pdf_anchor(section["id"]), section["title"])
        for block in section.get("blocks", []):
            if block.get("id"):
                label = inline_plain_text(block_inlines(block)) if block.get("type") in {"heading2","heading3"} else str(block.get("caption") or block.get("title") or block["id"])
                anchor_map[str(block["id"])] = (pdf_anchor(block["id"]), label or str(block["id"]))

    cover_src = meta.get("cover_image")
    if cover_src and not print_mode:
        story.extend([Spacer(1,4), fit_image(safe_asset_path(base_dir, cover_src), max_w, max_h), PageBreak()])
    series_volume = ""
    if meta.get("series") and meta.get("volume"):
        series_volume = f"{meta.get('series')} — Volume {meta.get('volume')}"
    elif meta.get("volume"):
        series_volume = f"Volume {meta.get('volume')}"
    elif meta.get("series"):
        series_volume = str(meta.get("series"))
    story += [Spacer(1,max_h*0.18), Paragraph(esc(meta.get("title")),st["title"])]
    if meta.get("subtitle"): story.append(Paragraph(esc(meta.get("subtitle")),st["subtitle"]))
    if series_volume: story.append(Paragraph(esc(series_volume), st["author"]))
    story.append(Paragraph(esc(edition_label(meta)), st["author"]))
    story.append(Paragraph(esc(meta.get("author")),st["author"]))
    story.append(PageBreak())
    contents_label = "Sumário" if st["lang"] == "pt" else "Contents"
    toc = TableOfContents(); toc.levelStyles=[st["toc_l0"],st["toc_l1"],st["toc_l2"]]
    notes, note_numbers = notes_by_id(book), note_number_map(book); counters = {"figure":0,"table":0}; section_index=0

    def add_section_to_story(section, *, start_new=True, recto=False):
        nonlocal section_index
        section_index += 1
        if start_new and story and not isinstance(story[-1], PageBreak):
            story.append(PageBreak())
        if print_mode and recto:
            story.append(EnsureRecto())
        key = pdf_anchor(section["id"]) if section.get("id") else f"section-{section_index}-{slugify(section['title'])}"
        role = str(section.get("role") or "").lower()
        include_in_toc = role not in {"copyright", "license", "edition_note", "credits"}
        story.append(make_heading(esc(section["title"]), section["title"], st["h1"], 0, key, include_in_toc=include_in_toc))
        add_blocks(story, section.get("blocks",[]), base_dir, st, max_w, max_h, key, anchor_map, notes, note_numbers, counters)

    if print_mode:
        front = list(book.get("front_matter",[]) or [])
        # Explicitly front-matter author biographies precede contents; reader-facing
        # notes, prefaces and introductions retain their order after contents.
        before_contents, after_contents = split_front_matter(front)
        for i, section in enumerate(before_contents):
            add_section_to_story(section, start_new=i>0)
        story.append(PageBreak())
        story.append(Paragraph(contents_label, st["toc_title"]))
        story.append(toc)
        story.append(PageBreak())
        for i, section in enumerate(after_contents):
            # Reader notes follow the contents on the next page. Forcing
            # them to recto can insert an unrequested blank page and change
            # the approved print page count when front matter is reordered.
            add_section_to_story(section, start_new=i>0, recto=front_matter_requires_recto(section, i))
        for section in book.get("chapters",[]) or []:
            add_section_to_story(section, recto=True)
        for section in book.get("back_matter",[]) or []:
            add_section_to_story(section, recto=True)
    else:
        front = list(book.get("front_matter",[]) or [])
        before_contents, after_contents = split_front_matter(front)
        for i, section in enumerate(before_contents):
            add_section_to_story(section, start_new=i>0)
        story.append(Paragraph(contents_label, st["toc_title"]))
        story.append(toc)
        story.append(PageBreak())
        for i, section in enumerate(after_contents):
            add_section_to_story(section, start_new=i>0)
        for section in book.get("chapters",[]) or []:
            add_section_to_story(section)
        for section in book.get("back_matter",[]) or []:
            add_section_to_story(section)

    doc.multiBuild(story)
    normalize_pdf_fonts(out)
    return out


def main():
    ap=argparse.ArgumentParser(description="Build a digital PDF or Clube print candidate from book.json"); ap.add_argument("book_json"); ap.add_argument("output_pdf"); ap.add_argument("--print-interior",action="store_true",help="Build separate Clube interior from the selected product profile with mirrored margins and no cover page"); args=ap.parse_args(); print(build(args.book_json,args.output_pdf,print_mode=args.print_interior))


if __name__ == "__main__": main()
