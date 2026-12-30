#!/usr/bin/env python3
from __future__ import annotations

import argparse
import posixpath
import sys
import zipfile
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree as ET

CONTAINER_NS="urn:oasis:names:tc:opendocument:xmlns:container"; OPF_NS="http://www.idpf.org/2007/opf"; XHTML_NS="http://www.w3.org/1999/xhtml"; EPUB_NS="http://www.idpf.org/2007/ops"

# Narrow allowlist for roles emitted by this renderer, checked against the
# WAI-ARIA 1.2 and DPUB-ARIA 1.1 role registries. This is not a full ARIA validator.
ARIA_ROLE_ALLOWLIST={
    "doc-acknowledgments", "doc-appendix", "doc-bibliography", "doc-chapter",
    "doc-conclusion", "doc-dedication", "doc-epigraph", "doc-footnote",
    "doc-endnotes", "doc-introduction", "doc-noteref", "doc-part", "doc-toc",
    "presentation", "separator",
}


def split_href(base: str, href: str):
    parsed=urlparse(href)
    if parsed.scheme or parsed.netloc: return "", parsed.fragment
    clean=unquote(parsed.path)
    target=posixpath.normpath(posixpath.join(posixpath.dirname(base),clean)) if clean else base
    return target, unquote(parsed.fragment or "")


def validate(path: str) -> tuple[list[str],list[str]]:
    errors=[]; warnings=[]
    try: zf=zipfile.ZipFile(path,"r")
    except Exception as e: return [f"Not a readable EPUB/ZIP: {e}"],warnings
    with zf:
        names=zf.namelist()
        if not names: return ["Archive is empty"],warnings
        first=zf.infolist()[0]
        if first.filename!="mimetype": errors.append("First ZIP entry must be mimetype")
        else:
            if first.compress_type!=zipfile.ZIP_STORED: errors.append("mimetype must be stored uncompressed")
            if zf.read("mimetype")!=b"application/epub+zip": errors.append("mimetype content must be exactly application/epub+zip")
        if "META-INF/container.xml" not in names: return errors+["META-INF/container.xml missing"],warnings
        try:
            container=ET.fromstring(zf.read("META-INF/container.xml")); rootfile=container.find(f".//{{{CONTAINER_NS}}}rootfile"); opf_path=rootfile.get("full-path") if rootfile is not None else None
        except Exception as e: return errors+[f"container.xml is invalid XML: {e}"],warnings
        if not opf_path: return errors+["container.xml has no rootfile full-path"],warnings
        if opf_path not in names: return errors+[f"Package document missing: {opf_path}"],warnings
        try: opf=ET.fromstring(zf.read(opf_path))
        except Exception as e: return errors+[f"Package document is invalid XML: {e}"],warnings
        if opf.get("version")!="3.0": warnings.append(f"Package version is {opf.get('version')!r}; expected EPUB 3 package version '3.0'")

        manifest={}; nav_items=[]
        for item in opf.findall(f".//{{{OPF_NS}}}manifest/{{{OPF_NS}}}item"):
            iid,href=item.get("id"),item.get("href")
            if not iid or not href: errors.append("Manifest item missing id or href"); continue
            full,_=split_href(opf_path,href); manifest[iid]=(full,item.get("media-type"),item.get("properties", ""))
            if full and full not in names: errors.append(f"Manifest resource missing: {full}")
            if "nav" in item.get("properties","").split(): nav_items.append(full)
        if not nav_items: errors.append("No manifest item with properties='nav'")
        if len(nav_items)>1: warnings.append("More than one navigation document declared")
        for itemref in opf.findall(f".//{{{OPF_NS}}}spine/{{{OPF_NS}}}itemref"):
            ref=itemref.get("idref")
            if ref not in manifest: errors.append(f"Spine idref not found in manifest: {ref}")

        xhtml_files=[full for full,media,_ in manifest.values() if media=="application/xhtml+xml" and full in names]
        parsed_docs={}
        id_maps={}
        for xf in xhtml_files:
            try: root=ET.fromstring(zf.read(xf)); parsed_docs[xf]=root
            except Exception as e: errors.append(f"Invalid XHTML XML in {xf}: {e}"); continue
            ids=set()
            for el in root.iter():
                eid=el.get("id")
                if eid:
                    if eid in ids: errors.append(f"Duplicate XHTML id in {xf}: {eid}")
                    ids.add(eid)
                role_value=el.get("role","")
                for role in role_value.split():
                    if role not in ARIA_ROLE_ALLOWLIST:
                        errors.append(f"Unapproved or invalid ARIA role in {xf}: {role}")
                    if role == "doc-endnotes":
                        local_name=el.tag.rsplit("}",1)[-1]
                        if local_name in {"ol","ul"}:
                            errors.append(f"doc-endnotes must wrap a list, not be applied to the list itself in {xf}")
                        descendants=list(el.iter())[1:]
                        if not any(child.tag.rsplit("}",1)[-1] in {"ol","ul"} or "list" in child.get("role","").split() for child in descendants):
                            errors.append(f"doc-endnotes must contain a descendant list in {xf}")
                        if any("doc-footnote" in child.get("role","").split() for child in descendants):
                            errors.append(f"doc-footnote must not be used inside doc-endnotes in {xf}")
            id_maps[xf]=ids
            for img in root.findall(f".//{{{XHTML_NS}}}img"):
                src=img.get("src")
                if not src: errors.append(f"Image with no src in {xf}"); continue
                local,_=split_href(xf,src)
                if local and local not in names: errors.append(f"Broken image reference in {xf}: {src} -> {local}")
                if img.get("alt") is None: warnings.append(f"Image missing alt attribute in {xf}: {src}")

        # Link and fragment integrity after all IDs are indexed.
        for xf,root in parsed_docs.items():
            for a in root.findall(f".//{{{XHTML_NS}}}a"):
                href=a.get("href")
                if not href: continue
                local,fragment=split_href(xf,href)
                if local and local not in names: errors.append(f"Broken local hyperlink in {xf}: {href} -> {local}"); continue
                if fragment and local in id_maps and fragment not in id_maps[local]: errors.append(f"Broken fragment in {xf}: {href} (#{fragment} not found in {local})")

        for nav in nav_items:
            if nav not in names: continue
            try:
                root=ET.fromstring(zf.read(nav))
                tocs=[n for n in root.findall(f".//{{{XHTML_NS}}}nav") if n.get(f"{{{EPUB_NS}}}type")=="toc"]
                if not tocs: errors.append("Navigation document has no epub:type='toc' nav")
            except Exception as e: errors.append(f"Navigation document invalid XML: {e}")
    return errors,warnings


def main():
    ap=argparse.ArgumentParser(description="Structural EPUB validator (not a substitute for official EPUBCheck)"); ap.add_argument("epub"); args=ap.parse_args(); errors,warnings=validate(args.epub)
    for w in warnings: print(f"WARNING: {w}")
    for e in errors: print(f"ERROR: {e}")
    if errors: print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)"); sys.exit(1)
    print(f"PASS: structural checks completed with {len(warnings)} warning(s). Official EPUBCheck was not implied.")


if __name__=="__main__": main()
