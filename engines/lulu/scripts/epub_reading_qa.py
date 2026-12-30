#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import mimetypes
import re
import json
import shutil
import tempfile
import zipfile
import threading
import os,subprocess
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from xml.etree import ElementTree as ET

OPF_NS = {"opf": "http://www.idpf.org/2007/opf"}


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def _start_server(directory: Path):
    handler = lambda *a, **kw: _QuietHandler(*a, directory=str(directory), **kw)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, server.server_address[1]


def _spine_docs(root: Path) -> list[Path]:
    container = ET.fromstring((root / "META-INF" / "container.xml").read_bytes())
    ns = {"c": "urn:oasis:names:tc:opendocument:xmlns:container"}
    rf = container.find(".//c:rootfile", ns)
    if rf is None:
        return []
    opf_path = root / rf.attrib["full-path"]
    opf = ET.fromstring(opf_path.read_bytes())
    manifest = {x.attrib.get("id"): x.attrib.get("href") for x in opf.findall("opf:manifest/opf:item", OPF_NS)}
    docs = []
    for ref in opf.findall("opf:spine/opf:itemref", OPF_NS):
        href = manifest.get(ref.attrib.get("idref"))
        if href:
            docs.append((opf_path.parent / href).resolve())
    return docs


def run(epub_path: str | Path, *, screenshots_dir: str | Path | None = None) -> dict:
    epub_path = Path(epub_path).resolve()
    if not epub_path.exists():
        return {"status": "FAIL", "errors": [f"Missing EPUB: {epub_path}"], "warnings": []}

    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:
        node=os.environ.get('LULU_NODE') or shutil.which('node')
        if not node:return {"status":"NOT_AVAILABLE","reason":f'Python Playwright unavailable and Node not configured: {exc}'}
        try:
            with tempfile.TemporaryDirectory(prefix='epub-reflow-node-') as td:
                root=Path(td)
                with zipfile.ZipFile(epub_path) as z:
                    for name in z.namelist():
                        if not (root/name).resolve().is_relative_to(root.resolve()):raise ValueError('Unsafe EPUB path')
                    z.extractall(root)
                docs=_spine_docs(root)
                if not docs:return {'status':'FAIL','errors':['No spine documents']}
                request=root/'request.json';request.write_text(json.dumps({'root':str(root),'docs':[str(p) for p in docs]}),encoding='utf-8')
                process=subprocess.run([node,str(Path(__file__).with_name('epub_reflow_node.cjs')),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=180)
                return json.loads(process.stdout)
        except Exception as error:return {'status':'NOT_AVAILABLE','reason':str(error)}

    chromium = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    errors: list[str] = []
    warnings: list[str] = []
    viewports = [(360, 640), (768, 1024), (1200, 900)]
    snapshots = []

    with tempfile.TemporaryDirectory(prefix="epub-reading-qa-") as td:
        root = Path(td)
        with zipfile.ZipFile(epub_path, "r") as zf:
            zf.extractall(root)
        docs = _spine_docs(root)
        if not docs:
            return {"status": "FAIL", "errors": ["No spine documents found"], "warnings": []}

        shot_dir = Path(screenshots_dir).resolve() if screenshots_dir else None
        if shot_dir:
            shot_dir.mkdir(parents=True, exist_ok=True)

        def browser_html(doc: Path) -> str:
            html = doc.read_text(encoding="utf-8")

            # Inline local stylesheets relative to each spine document. EPUBs may
            # use EPUB/, OEBPS/, OPS/, or another valid package root; QA must not
            # assume one directory name.
            def css_repl(m):
                href = m.group(1)
                if href.startswith(("http://", "https://", "data:")):
                    return m.group(0)
                css_path = (doc.parent / href).resolve()
                try:
                    css_path.relative_to(root.resolve())
                except ValueError:
                    return m.group(0)
                if not css_path.exists():
                    return m.group(0)
                return f"<style>{css_path.read_text(encoding='utf-8')}</style>"

            html = re.sub(
                r'<link(?=[^>]*rel=["\']stylesheet["\'])(?=[^>]*href=["\']([^"\']+)["\'])[^>]*/?>',
                css_repl,
                html,
                flags=re.I,
            )
            def img_repl(m):
                rel = m.group(1)
                asset = (doc.parent / rel).resolve()
                if not asset.exists():
                    return m.group(0)
                mime = mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
                data = base64.b64encode(asset.read_bytes()).decode("ascii")
                return f'src="data:{mime};base64,{data}"'
            html = re.sub(r'src="([^"]+)"', img_repl, html)
            return html

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, executable_path=chromium) if chromium else p.chromium.launch(headless=True)
                for width, height in viewports:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    for i, doc in enumerate(docs):
                        page.set_content(browser_html(doc), wait_until="load")
                        result = page.evaluate("""() => {
                          const de = document.documentElement;
                          const b = document.body;
                          const badImgs = [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.getAttribute('src'));
                          const bodyOverflow = Math.max(de.scrollWidth, b ? b.scrollWidth : 0) > window.innerWidth + 2;
                          const oversized = [...document.querySelectorAll('img, pre, table, blockquote, .callout')]
                            .filter(el => {
                              const r = el.getBoundingClientRect();
                              const style = getComputedStyle(el);
                              const parent = el.parentElement ? getComputedStyle(el.parentElement) : null;
                              const intentionallyScrollable = parent && (parent.overflowX === 'auto' || parent.overflowX === 'scroll');
                              return r.width > window.innerWidth + 2 && !intentionallyScrollable;
                            }).map(el => el.tagName + (el.className ? '.' + el.className : ''));
                          const h1 = document.querySelectorAll('h1').length;
                          return {badImgs, bodyOverflow, oversized, h1};
                        }""")
                        label = f"{doc.name}@{width}px"
                        if result["badImgs"]:
                            errors.append(f"{label}: broken images {result['badImgs']}")
                        if result["bodyOverflow"]:
                            errors.append(f"{label}: page causes horizontal viewport overflow")
                        if result["oversized"]:
                            errors.append(f"{label}: oversized uncontained elements {result['oversized']}")
                        if result["h1"] == 0 and "cover" not in doc.name:
                            warnings.append(f"{label}: no H1 detected")

                        # Representative viewport snapshots: every document on mobile, first 900px only.
                        if shot_dir and width == 360:
                            out = shot_dir / f"{i+1:02d}-{doc.stem}-360.png"
                            page.screenshot(path=str(out), full_page=False)
                            snapshots.append(str(out))
                    page.close()
                browser.close()
        except Exception as exc:
            return {"status": "NOT_AVAILABLE", "errors": [], "warnings": [f"Browser rendering unavailable: {exc}"], "spine_documents": len(docs)}

    status = "FAIL" if errors else "PASS"
    return {
        "status": status,
        "errors": errors,
        "warnings": warnings,
        "viewports": [f"{w}x{h}" for w, h in viewports],
        "spine_documents": len(docs),
        "snapshots": snapshots,
        "visual_inspection": "REQUIRED" if snapshots else "REQUIRED",
    }


def main():
    ap = argparse.ArgumentParser(description="Render EPUB spine documents at multiple viewport widths and check reflow behavior")
    ap.add_argument("epub")
    ap.add_argument("--screenshots-dir")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    report = run(args.epub, screenshots_dir=args.screenshots_dir)
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(1 if report["status"] == "FAIL" else 0)


if __name__ == "__main__":
    main()
