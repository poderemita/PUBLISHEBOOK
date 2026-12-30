from __future__ import annotations

import re
import zipfile
from pathlib import Path
from lxml import etree

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKGREL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
NS = {"w": W_NS, "r": R_NS, "rel": PKGREL_NS, "ct": CT_NS}
REL_TYPES = {
    "footnote": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes",
    "endnote": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes",
}
CONTENT_TYPES = {
    "footnote": "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
    "endnote": "application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml",
}


def marker(kind: str, note_id: str) -> str:
    prefix = "FN" if kind == "footnote" else "EN"
    return f"[[EBOOK_{prefix}_{note_id}]]"


def _xml(root):
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")


def _read(z, name):
    return etree.fromstring(z.read(name))


def _empty_part(kind: str):
    root = etree.Element(f"{{{W_NS}}}{kind}s", nsmap={"w": W_NS, "r": R_NS})
    # OOXML special-note IDs are -1 (separator) and 0 (continuation separator).
    # Real authored notes then begin at ID 1, matching their global ordinal.
    for note_id, note_type, sep in (("-1", "separator", "separator"), ("0", "continuationSeparator", "continuationSeparator")):
        note = etree.SubElement(root, f"{{{W_NS}}}{kind}")
        note.set(f"{{{W_NS}}}id", note_id); note.set(f"{{{W_NS}}}type", note_type)
        p = etree.SubElement(note, f"{{{W_NS}}}p"); r = etree.SubElement(p, f"{{{W_NS}}}r"); etree.SubElement(r, f"{{{W_NS}}}{sep}")
    return root


def _next_note_id(root, kind):
    vals=[]
    for n in root.findall(f"{{{W_NS}}}{kind}"):
        try: v=int(n.get(f"{{{W_NS}}}id"))
        except Exception: continue
        if v>=1: vals.append(v)
    return max(vals, default=0)+1


def _append_note(root, kind, note_id: int, text: str):
    note = etree.SubElement(root, f"{{{W_NS}}}{kind}"); note.set(f"{{{W_NS}}}id", str(note_id))
    p = etree.SubElement(note, f"{{{W_NS}}}p")
    ppr = etree.SubElement(p, f"{{{W_NS}}}pPr")
    pstyle = etree.SubElement(ppr, f"{{{W_NS}}}pStyle"); pstyle.set(f"{{{W_NS}}}val", "FootnoteText" if kind == "footnote" else "EndnoteText")
    r1 = etree.SubElement(p, f"{{{W_NS}}}r"); rpr = etree.SubElement(r1, f"{{{W_NS}}}rPr")
    rstyle = etree.SubElement(rpr, f"{{{W_NS}}}rStyle"); rstyle.set(f"{{{W_NS}}}val", "FootnoteCharacters" if kind == "footnote" else "EndnoteCharacters")
    etree.SubElement(r1, f"{{{W_NS}}}{'footnoteRef' if kind=='footnote' else 'endnoteRef'}")
    r2 = etree.SubElement(p, f"{{{W_NS}}}r"); etree.SubElement(r2, f"{{{W_NS}}}tab"); t = etree.SubElement(r2, f"{{{W_NS}}}t")
    t.text = text


def _replace_marker(doc_root, token: str, kind: str, note_id: int) -> bool:
    ref_tag = "footnoteReference" if kind == "footnote" else "endnoteReference"
    for t in doc_root.xpath(".//w:t", namespaces=NS):
        if t.text and token in t.text:
            before, after = t.text.split(token, 1)
            t.text = before
            run = t.getparent()
            while run is not None and run.tag != f"{{{W_NS}}}r": run = run.getparent()
            if run is None: continue
            parent = run.getparent(); idx = parent.index(run)
            ref_run = etree.Element(f"{{{W_NS}}}r")
            rpr = etree.SubElement(ref_run, f"{{{W_NS}}}rPr")
            rstyle = etree.SubElement(rpr, f"{{{W_NS}}}rStyle")
            rstyle.set(f"{{{W_NS}}}val", "FootnoteReference" if kind == "footnote" else "EndnoteReference")
            ref = etree.SubElement(ref_run, f"{{{W_NS}}}{ref_tag}"); ref.set(f"{{{W_NS}}}id", str(note_id))
            parent.insert(idx+1, ref_run)
            if after:
                after_run = etree.Element(f"{{{W_NS}}}r"); at = etree.SubElement(after_run, f"{{{W_NS}}}t"); at.text=after
                parent.insert(idx+2, after_run)
            return True
    return False


def _next_rid(rels_root):
    mx=0
    for rel in rels_root.findall(f"{{{PKGREL_NS}}}Relationship"):
        m=re.match(r"rId(\d+)$", rel.get("Id") or "")
        if m: mx=max(mx,int(m.group(1)))
    return f"rId{mx+1}"


def _ensure_rel(rels_root, kind):
    typ=REL_TYPES[kind]
    for rel in rels_root.findall(f"{{{PKGREL_NS}}}Relationship"):
        if rel.get("Type")==typ: return
    rel=etree.SubElement(rels_root,f"{{{PKGREL_NS}}}Relationship"); rel.set("Id",_next_rid(rels_root)); rel.set("Type",typ); rel.set("Target",f"{kind}s.xml")


def _ensure_ct(ct_root, kind):
    part=f"/word/{kind}s.xml"; ct=CONTENT_TYPES[kind]
    for ov in ct_root.findall(f"{{{CT_NS}}}Override"):
        if ov.get("PartName")==part: ov.set("ContentType",ct); return
    ov=etree.SubElement(ct_root,f"{{{CT_NS}}}Override"); ov.set("PartName",part); ov.set("ContentType",ct)


def _ensure_note_properties(settings_root, doc_root, used_kinds):
    for kind in used_kinds:
        pr_name = "footnotePr" if kind == "footnote" else "endnotePr"
        pr = settings_root.find(f"{{{W_NS}}}{pr_name}")
        if pr is None:
            pr = etree.SubElement(settings_root, f"{{{W_NS}}}{pr_name}")
        if pr.find(f"{{{W_NS}}}numFmt") is None:
            nf = etree.SubElement(pr, f"{{{W_NS}}}numFmt"); nf.set(f"{{{W_NS}}}val", "decimal")
        existing = {x.get(f"{{{W_NS}}}id") for x in pr.findall(f"{{{W_NS}}}{kind}")}
        for special_id in ("-1", "0"):
            if special_id not in existing:
                el = etree.SubElement(pr, f"{{{W_NS}}}{kind}"); el.set(f"{{{W_NS}}}id", special_id)
        sect = doc_root.find(f".//{{{W_NS}}}sectPr")
        if sect is not None and sect.find(f"{{{W_NS}}}{pr_name}") is None:
            spr = etree.SubElement(sect, f"{{{W_NS}}}{pr_name}")
            nf = etree.SubElement(spr, f"{{{W_NS}}}numFmt"); nf.set(f"{{{W_NS}}}val", "decimal")


def patch_notes(docx_path: str | Path, notes: dict[str, dict], note_texts: dict[str, str]) -> None:
    docx_path=Path(docx_path)
    if not notes: return
    tmp=docx_path.with_suffix(".notes.tmp.docx")
    with zipfile.ZipFile(docx_path,"r") as zin:
        names={i.filename for i in zin.infolist()}; doc_root=_read(zin,"word/document.xml"); rels=_read(zin,"word/_rels/document.xml.rels"); ct=_read(zin,"[Content_Types].xml"); settings_root=_read(zin,"word/settings.xml")
        parts={}
        for kind in ("footnote","endnote"):
            part=f"word/{kind}s.xml"; parts[kind]=_read(zin,part) if part in names else _empty_part(kind)
        used_kinds=set()
        for nid,note in notes.items():
            kind=note.get("kind") or "footnote"; tok=marker(kind,nid)
            while True:
                note_id=_next_note_id(parts[kind],kind)
                if not _replace_marker(doc_root,tok,kind,note_id): break
                _append_note(parts[kind],kind,note_id,note_texts.get(nid,"")); used_kinds.add(kind)
        _ensure_note_properties(settings_root, doc_root, used_kinds)
        overrides={"word/document.xml":_xml(doc_root), "word/settings.xml":_xml(settings_root)}
        for kind in used_kinds:
            _ensure_rel(rels,kind); _ensure_ct(ct,kind); overrides[f"word/{kind}s.xml"]=_xml(parts[kind])
        overrides["word/_rels/document.xml.rels"]=_xml(rels); overrides["[Content_Types].xml"]=_xml(ct)
        with zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                if info.filename in overrides: zout.writestr(info,overrides.pop(info.filename))
                else: zout.writestr(info,zin.read(info.filename))
            for name,data in overrides.items(): zout.writestr(name,data)
    tmp.replace(docx_path)
