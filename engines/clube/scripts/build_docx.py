#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from common import (
    block_inlines, edition_label, inline_plain_text, item_inlines, load_book, load_defaults, merged_settings,
    notes_by_id, safe_asset_path, word_bookmark
)
from docx_notes import marker as note_marker, patch_notes


def set_image_alt(inline_shape, alt: str):
    try: inline_shape._inline.docPr.set("descr", alt or "")
    except Exception: pass


def keep_with_next(paragraph):
    ppr=paragraph._p.get_or_add_pPr(); el=OxmlElement("w:keepNext"); ppr.append(el)


def add_bookmark(paragraph, name: str, bookmark_id: int):
    start=OxmlElement("w:bookmarkStart"); start.set(qn("w:id"),str(bookmark_id)); start.set(qn("w:name"),name)
    end=OxmlElement("w:bookmarkEnd"); end.set(qn("w:id"),str(bookmark_id))
    paragraph._p.insert(0,start); paragraph._p.append(end)


def add_external_hyperlink(paragraph, text: str, url: str):
    part=paragraph.part; r_id=part.relate_to(url,"http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",is_external=True)
    hyperlink=OxmlElement("w:hyperlink"); hyperlink.set(qn("r:id"),r_id)
    run=OxmlElement("w:r"); rPr=OxmlElement("w:rPr"); color=OxmlElement("w:color"); color.set(qn("w:val"),"000000"); rPr.append(color)
    u=OxmlElement("w:u"); u.set(qn("w:val"),"single"); rPr.append(u); run.append(rPr)
    t=OxmlElement("w:t"); t.text=text; run.append(t); hyperlink.append(run); paragraph._p.append(hyperlink)


def add_internal_hyperlink(paragraph, text: str, anchor: str):
    hyperlink=OxmlElement("w:hyperlink"); hyperlink.set(qn("w:anchor"),anchor)
    run=OxmlElement("w:r"); rPr=OxmlElement("w:rPr"); u=OxmlElement("w:u"); u.set(qn("w:val"),"single"); rPr.append(u); run.append(rPr)
    t=OxmlElement("w:t"); t.text=text; run.append(t); hyperlink.append(run); paragraph._p.append(hyperlink)


def apply_styles(doc: Document, settings):
    styles=doc.styles; body_font=settings.get("body_font","Georgia")
    normal=styles["Normal"]; normal.font.name=body_font; normal._element.rPr.rFonts.set(qn("w:eastAsia"),body_font); normal.font.size=Pt(float(settings.get("body_size_pt",11.0)))
    normal.font.color.rgb=RGBColor(0,0,0); normal.paragraph_format.space_after=Pt(0); normal.paragraph_format.line_spacing=1.15; normal.paragraph_format.first_line_indent=Inches(0.2)
    for idx,size in ((1,settings.get("h1_size_pt",24)),(2,settings.get("h2_size_pt",16)),(3,settings.get("h3_size_pt",13))):
        h=styles[f"Heading {idx}"]; h.font.name=settings.get("h1_font","Arial"); h._element.rPr.rFonts.set(qn("w:eastAsia"),settings.get("h1_font","Arial")); h.font.size=Pt(float(size)); h.font.bold=True; h.font.color.rgb=RGBColor(0,0,0)
        h.paragraph_format.space_before=Pt(0 if idx==1 else 14 if idx==2 else 10); h.paragraph_format.space_after=Pt(12 if idx==1 else 6 if idx==2 else 4)
    if "Quote" in styles:
        q=styles["Quote"]; q.font.name=body_font; q.font.italic=True; q.font.color.rgb=RGBColor(0,0,0); q.paragraph_format.left_indent=Inches(0.35); q.paragraph_format.right_indent=Inches(0.35); q.paragraph_format.first_line_indent=Inches(0)
    if "Caption" in styles:
        c=styles["Caption"]; c.font.size=Pt(float(settings.get("caption_size_pt",9))); c.font.italic=True; c.font.color.rgb=RGBColor(0,0,0)
    if "Code Block" not in styles:
        c=styles.add_style("Code Block",WD_STYLE_TYPE.PARAGRAPH); c.font.name=settings.get("code_font","Courier New"); c.font.size=Pt(float(settings.get("code_size_pt",9))); c.font.color.rgb=RGBColor(0,0,0); c.paragraph_format.first_line_indent=Inches(0); c.paragraph_format.left_indent=Inches(0.15); c.paragraph_format.right_indent=Inches(0.15); c.paragraph_format.space_before=Pt(4); c.paragraph_format.space_after=Pt(4)
    if "Callout" not in styles:
        c=styles.add_style("Callout",WD_STYLE_TYPE.PARAGRAPH); c.base_style=normal; c.paragraph_format.first_line_indent=Inches(0); c.paragraph_format.left_indent=Inches(0.18); c.paragraph_format.right_indent=Inches(0.18); c.paragraph_format.space_before=Pt(6); c.paragraph_format.space_after=Pt(6)
    # True note styles improve interoperability with Word/LibreOffice.
    if "Footnote Text" not in styles:
        fn=styles.add_style("Footnote Text",WD_STYLE_TYPE.PARAGRAPH); fn.base_style=normal; fn.font.size=Pt(float(settings.get("note_size_pt",9))); fn.paragraph_format.first_line_indent=Inches(0); fn.paragraph_format.space_after=Pt(0)
    if "Footnote Reference" not in styles:
        fr=styles.add_style("Footnote Reference",WD_STYLE_TYPE.CHARACTER); fr.font.superscript=True; fr.font.size=Pt(8)
    if "Endnote Text" not in styles:
        en=styles.add_style("Endnote Text",WD_STYLE_TYPE.PARAGRAPH); en.base_style=normal; en.font.size=Pt(float(settings.get("note_size_pt",9))); en.paragraph_format.first_line_indent=Inches(0); en.paragraph_format.space_after=Pt(0)
    if "Endnote Reference" not in styles:
        er=styles.add_style("Endnote Reference",WD_STYLE_TYPE.CHARACTER); er.font.superscript=True; er.font.size=Pt(8)
    if "Footnote Characters" not in styles:
        fc=styles.add_style("Footnote Characters",WD_STYLE_TYPE.CHARACTER); fc.font.superscript=True; fc.font.size=Pt(8)
    if "Endnote Characters" not in styles:
        ec=styles.add_style("Endnote Characters",WD_STYLE_TYPE.CHARACTER); ec.font.superscript=True; ec.font.size=Pt(8)


def add_inline_content(paragraph, nodes, bookmark_map, notes, *, allow_notes=True):
    for node in nodes or []:
        typ=node.get("type"); text=str(node.get("text", ""))
        if typ=="link": add_external_hyperlink(paragraph,text,str(node.get("href",""))); continue
        if typ=="xref":
            target=str(node.get("target","")); label=text or target
            if target not in bookmark_map: raise ValueError(f"Unresolved xref target: {target}")
            add_internal_hyperlink(paragraph,label,bookmark_map[target]); continue
        if typ=="note_ref":
            if allow_notes:
                nid=str(node.get("note_id","")); note=notes.get(nid)
                if not note: raise ValueError(f"Unknown note id: {nid}")
                r=paragraph.add_run(note_marker(note.get("kind") or "footnote",nid)); r.font.superscript=True
            continue
        if typ=="line_break": paragraph.add_run().add_break(); continue
        r=paragraph.add_run(text)
        if typ=="strong": r.bold=True
        elif typ=="emphasis": r.italic=True
        elif typ=="code": r.font.name="Courier New"
        elif typ=="small_caps": r.font.small_caps=True
        elif typ=="superscript": r.font.superscript=True
        elif typ=="subscript": r.font.subscript=True
        elif typ!="text": raise ValueError(f"Unsupported inline type: {typ}")


def add_block(doc: Document, block, base_dir: Path, bookmark_map, notes, state):
    typ=block.get("type"); p_for_anchor=None
    if typ=="paragraph":
        p=doc.add_paragraph(style="Normal"); add_inline_content(p,block_inlines(block),bookmark_map,notes); p_for_anchor=p
    elif typ=="heading2":
        p=doc.add_paragraph(style="Heading 2"); add_inline_content(p,block_inlines(block),bookmark_map,notes); keep_with_next(p); p_for_anchor=p
    elif typ=="heading3":
        p=doc.add_paragraph(style="Heading 3"); add_inline_content(p,block_inlines(block),bookmark_map,notes); keep_with_next(p); p_for_anchor=p
    elif typ=="quote":
        p=doc.add_paragraph(style="Quote"); add_inline_content(p,block_inlines(block),bookmark_map,notes)
        if block.get("attribution"): rr=p.add_run(f" - {block['attribution']}"); rr.italic=False
        p_for_anchor=p
    elif typ in ("bullet_list","numbered_list"):
        for i,item in enumerate(block.get("items",[])):
            p=doc.add_paragraph(style="List Bullet" if typ=="bullet_list" else "List Number"); add_inline_content(p,item_inlines(item),bookmark_map,notes)
            if i==0: p_for_anchor=p
    elif typ=="image":
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; run=p.add_run(); width=float(block.get("width_percent",100)); shape=run.add_picture(str(safe_asset_path(base_dir,block["src"])),width=Inches(4.35*width/100.0)); set_image_alt(shape,"" if block.get("decorative") else str(block.get("alt",""))); p_for_anchor=p
        if block.get("caption"):
            state["figure"]+=1 if block.get("numbered") else 0; text=(f"Figure {state['figure']}. " if block.get("numbered") else "")+str(block["caption"]); cp=doc.add_paragraph(text,style="Caption"); cp.alignment=WD_ALIGN_PARAGRAPH.CENTER
    elif typ=="table":
        if block.get("caption"):
            state["table"]+=1 if block.get("numbered") else 0; text=(f"Table {state['table']}. " if block.get("numbered") else "")+str(block["caption"]); cp=doc.add_paragraph(text,style="Caption"); p_for_anchor=cp
        else:
            p_for_anchor=doc.add_paragraph()
        data=[]
        if block.get("header"): data.append(block["header"])
        data+=block.get("rows",[]); cols=max((len(r) for r in data),default=1); tbl=doc.add_table(rows=len(data),cols=cols); tbl.style="Table Grid"
        for r_i,row in enumerate(data):
            for c_i,cell in enumerate(row):
                c=tbl.cell(r_i,c_i); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP; c.text=""; p=c.paragraphs[0]; add_inline_content(p,item_inlines(cell),bookmark_map,notes)
                if block.get("header") and r_i==0:
                    for rr in p.runs: rr.bold=True
        if block.get("header") and tbl.rows:
            trPr=tbl.rows[0]._tr.get_or_add_trPr(); hdr=OxmlElement("w:tblHeader"); hdr.set(qn("w:val"),"true"); trPr.append(hdr)
    elif typ=="code_block":
        if block.get("caption"): cp=doc.add_paragraph(str(block["caption"]),style="Caption"); p_for_anchor=cp
        p=doc.add_paragraph(style="Code Block"); p.add_run(str(block.get("code",""))); p_for_anchor=p_for_anchor or p
    elif typ=="callout":
        p=doc.add_paragraph(style="Callout"); title=block.get("title") or inline_plain_text(block.get("title_content",[]))
        if title: rr=p.add_run(str(title)+"\n"); rr.bold=True
        add_inline_content(p,block_inlines(block),bookmark_map,notes); p_for_anchor=p
    elif typ=="horizontal_rule":
        p=doc.add_paragraph("* * *"); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p_for_anchor=p
    elif typ=="page_break": doc.add_page_break(); return None
    else: raise ValueError(f"Unsupported block type: {typ}")
    if block.get("id") and p_for_anchor is not None:
        add_bookmark(p_for_anchor,bookmark_map[str(block["id"])],state["bookmark_id"]); state["bookmark_id"]+=1
    return p_for_anchor


def add_section(doc, section, base_dir, bookmark_map, notes, state, new_page=True):
    if new_page: doc.add_page_break()
    h=doc.add_paragraph(section["title"],style="Heading 1"); keep_with_next(h)
    if section.get("id"): add_bookmark(h,bookmark_map[str(section["id"])],state["bookmark_id"]); state["bookmark_id"]+=1
    first_body=True
    for block in section.get("blocks",[]):
        before=len(doc.paragraphs); p=add_block(doc,block,base_dir,bookmark_map,notes,state)
        if first_body and block.get("type")=="paragraph" and len(doc.paragraphs)>before:
            doc.paragraphs[-1].paragraph_format.first_line_indent=Inches(0); first_body=False
        elif block.get("type")!="page_break": first_body=False


def build(book_path: str | Path, output_path: str | Path) -> Path:
    book,base_dir=load_book(book_path); root=Path(__file__).resolve().parents[1]; settings=merged_settings(book,load_defaults(root),"docx"); meta=book["metadata"]
    out=Path(output_path).resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    doc=Document(); sec=doc.sections[0]; sec.page_width=Inches(float(settings.get("page_width_in",6.0))); sec.page_height=Inches(float(settings.get("page_height_in",9.0))); margin=Inches(float(settings.get("margin_in",0.75))); sec.top_margin=sec.bottom_margin=sec.left_margin=sec.right_margin=margin
    apply_styles(doc,settings); props=doc.core_properties; props.title=str(meta.get("title","")); props.author=str(meta.get("author","")); props.subject=str(meta.get("subtitle","")); props.comments="Editable reflowable source generated by clube-ebooks"

    # Deterministic bookmark map for semantic cross-references.
    bookmark_map={}; used=set()
    for group in ("front_matter","chapters","back_matter"):
        for section in book.get(group,[]) or []:
            if section.get("id"):
                name=word_bookmark(section["id"]); n=2; base=name
                while name in used: name=f"{base[:34]}_{n}"; n+=1
                used.add(name); bookmark_map[str(section["id"])]=name
            for block in section.get("blocks",[]):
                if block.get("id"):
                    name=word_bookmark(block["id"]); n=2; base=name
                    while name in used: name=f"{base[:34]}_{n}"; n+=1
                    used.add(name); bookmark_map[str(block["id"])]=name

    title=doc.add_paragraph(); title.alignment=WD_ALIGN_PARAGRAPH.CENTER; title.paragraph_format.space_before=Pt(72); r=title.add_run(str(meta.get("title",""))); r.bold=True; r.font.name=settings.get("h1_font","Arial"); r.font.size=Pt(float(settings.get("h1_size_pt",24))+float(settings.get("title_extra_size_pt",4)))
    if meta.get("subtitle"):
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; rr=p.add_run(str(meta["subtitle"])); rr.italic=True; rr.font.size=Pt(float(settings.get("subtitle_size_pt",13)))
    series_volume = ""
    if meta.get("series") and meta.get("volume"):
        series_volume = f"{meta.get('series')} — Volume {meta.get('volume')}"
    elif meta.get("volume"):
        series_volume = f"Volume {meta.get('volume')}"
    elif meta.get("series"):
        series_volume = str(meta.get("series"))
    if series_volume:
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run(series_volume)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.add_run(edition_label(meta))
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(24); p.add_run(str(meta.get("author","")))

    notes=notes_by_id(book); state={"bookmark_id":1,"figure":0,"table":0}
    for group in ("front_matter","chapters","back_matter"):
        for section in book.get(group,[]) or []: add_section(doc,section,base_dir,bookmark_map,notes,state,new_page=True)
    doc.save(out)
    note_texts={nid:inline_plain_text(note.get("content",[])) for nid,note in notes.items()}; patch_notes(out,notes,note_texts)
    return out


def main():
    ap=argparse.ArgumentParser(description="Build Kindle Create-ready DOCX from book.json"); ap.add_argument("book_json"); ap.add_argument("output_docx"); args=ap.parse_args(); print(build(args.book_json,args.output_docx))


if __name__=="__main__": main()
