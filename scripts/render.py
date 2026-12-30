"""Local Markdown conversion. Project metadata never controls process options."""
import html
import json
import shutil
import subprocess
import tempfile
import zipfile
from lxml import etree
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image
from pypandoc import get_pandoc_path
from workflow import ROOT, read, local, digest

EXT = dict(epub=".epub",docx=".docx",reading=".pdf",interior=".pdf")


def accessibility(path, p, plan):
    """Describe generated features without asserting conformance."""
    summary = p.get("accessibility_summary")
    with zipfile.ZipFile(path) as z:
        opf = etree.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
        package = etree.fromstring(z.read(opf))
        meta = package.find("{*}metadata")
        illustrated = any(k.startswith("image/") for k in
                          (x.get("media-type","") for x in package.findall(".//{*}item")))
        if not illustrated and plan["language"].split("-")[0]=="en" and not summary:
            summary = "This reflowable text edition includes a linked table of contents. Screen reader compatibility has not been independently verified."
        if illustrated:
            # Never infer universal image alternatives from a successful conversion.
            for node in list(meta):
                if node.text=="alternativeText" and node.get("property")=="schema:accessibilityFeature":
                    meta.remove(node)
        if summary:
            node = etree.SubElement(meta,"{http://www.idpf.org/2007/opf}meta",
                                    property="schema:accessibilitySummary")
            node.text = summary
        with tempfile.TemporaryDirectory(dir=path.parent) as d:
            revised = Path(d)/path.name
            with zipfile.ZipFile(revised,"w") as out:
                for info in z.infolist():
                    out.writestr(info,etree.tostring(package,encoding="utf-8",xml_declaration=True)
                                 if info.filename==opf else z.read(info))
            z.close()
            revised.replace(path)


def filename(role, platform, inputs):
    if role == "front":
        return role + inputs["cover"].suffix.lower()
    if role == "wrap":
        return "wrap.jpg" if platform == "clube" else "wrap.pdf"
    return role + EXT[role]


def pandoc(args, content, cwd):
    run = subprocess.run([get_pandoc_path(), *args], cwd=cwd, input=content.encode(),
                         capture_output=True, timeout=180)
    if run.returncode:
        raise ValueError(run.stderr.decode(errors="replace")[-1000:])
    return run.stdout.decode("utf8")


def manuscript(body, base, plan):
    raw = pandoc(["-f","markdown-raw_html-raw_tex-yaml_metadata_block-pandoc_title_block",
                  "-t","json","--sandbox"], body, base)
    ast = json.loads(raw)
    ast["meta"] = {}
    def walk(node):
        if isinstance(node,list):
            for child in node:
                walk(child)
        if isinstance(node,dict):
            kind = node.get("t")
            if kind in ("RawBlock","RawInline"):
                raise ValueError("Raw content is unsupported")
            if kind == "Image":
                name = node["c"][2][0]
                path = local(base,name)
                if path.suffix.lower() not in (".jpg",".jpeg",".png"):
                    raise ValueError("Use local PNG/JPEG images")
                with Image.open(path) as im:
                    im.verify()
                plan["inputs"]["image/"+name] = digest(path)
            if kind == "Link" and urlsplit(node["c"][2][0]).scheme.lower() not in ("","http","https","mailto"):
                raise ValueError("Unsupported hyperlink scheme")
            for v in node.values():
                walk(v)
    walk(ast)
    return json.dumps(ast,ensure_ascii=False)


def pdf(text, p, plan, role, target, cwd):
    import pymupdf as fitz
    from playwright.sync_api import sync_playwright
    interior = role == "interior"
    spec = p["print"] if interior else dict(width=160,height=240,margin=18)
    w,h,m = [spec[k] for k in ("width","height","margin")]
    b,g = spec.get("bleed",0),spec.get("gutter",0)
    if w <= 2*m+g or h <= 2*m:
        raise ValueError("Margins leave no usable area")
    width,height = w+2*b,h+2*b
    m += 0.4  # Reserve room for browser unit rounding.
    left,right = (m+b+g,m+b) if p["direction"]=="ltr" else (m+b,m+b+g)
    content = pandoc(["-f","json","-t","html5","--embed-resources","--standalone",
                      "-M","pagetitle="+p["title"],"-M","lang="+plan["language"],
                      "-M","dir="+p["direction"],"--toc","--section-divs"],text,cwd)
    style = f"""<style>
    @page {{size:{width}mm {height}mm;margin:{m+b}mm;margin-bottom:{m+b+12}mm;
        @bottom-center {{content:counter(page);font:9pt Georgia;vertical-align:top;padding-top:4mm}}}}
    @page :right {{margin-left:{left}mm;margin-right:{right}mm}}
    @page :left {{margin-left:{right}mm;margin-right:{left}mm}}
    @page :first {{@bottom-center {{content:none}}}}
    body {{font:11pt/1.48 Georgia,serif;max-width:none;margin:0;padding:0;color:#191919}}
    .titlepage {{padding-top:24%;text-align:center;break-after:page}}
    section.level1 {{break-before:page}}
    h1,h2,h3 {{break-after:avoid;line-height:1.18}}
    h1 {{font-size:23pt}} h2 {{font-size:15pt}}
    p {{widows:3;orphans:3;hyphens:auto}}
    img,table {{max-width:100%;break-inside:avoid}}
    pre {{white-space:pre-wrap}}
    </style>"""
    title = '<div class="titlepage"><h1>'+html.escape(p["title"])+'</h1>'+html.escape(p["author"])+'</div>'
    content = content.replace("</head>",style+"</head>").replace("<body>","<body>"+title,1)
    with sync_playwright() as pw:
        import os
        browser = pw.chromium.launch(headless=True,channel=os.environ.get("PUBLISHEBOOK_BROWSER","chrome"))
        try:
            page = browser.new_page(java_script_enabled=False, offline=True)
            page.set_content(content,wait_until="load")
            result = page.pdf(prefer_css_page_size=True,print_background=True,tagged=True,outline=True)
        finally:
            browser.close()
    with fitz.open(stream=result,filetype="pdf") as doc:
        # Chromium rounds CSS dimensions to device units. Correct only the outer paper edge.
        unit = 72/25.4
        for page in doc:
            if abs(page.rect.width/unit-width)>1 or abs(page.rect.height/unit-height)>1:
                raise ValueError("Browser ignored page geometry")
            page.set_mediabox(fitz.Rect(0,0,width*unit,height*unit))
            page.set_trimbox(page.mediabox + (b*unit,b*unit,-b*unit,-b*unit))
            page.set_bleedbox(page.mediabox)
        doc.set_metadata({**doc.metadata,"title":p["title"],"author":p["author"]})
        doc.save(target,deflate=True)


def check_template(p,inputs):
    import pymupdf as fitz
    spec = p["print"]["wrap"]
    w,h = spec["width"],spec["height"]
    if abs(spec["back"]+spec["front"]+spec["spine"]-w)>0.01:
        raise ValueError("Panel widths including allowances do not match template")
    template = inputs["template"]
    if template in (inputs.get("source"),inputs.get("wrap_art")):
        raise ValueError("Template must be independent of artwork and manuscript")
    if template.suffix.lower()==".pdf":
        with fitz.open(template) as doc:
            if not doc.is_pdf or not doc.page_count or doc.is_encrypted:
                raise ValueError("Invalid template PDF")
            rect = doc[0].rect
            if max(abs(rect.width*25.4/72-w),abs(rect.height*25.4/72-h))>0.1:
                raise ValueError("PDF template dimensions do not match wrap")
    elif template.suffix.lower() in (".jpg",".jpeg",".png"):
        with Image.open(template) as im:
            if max(abs(im.width-w*300/25.4),abs(im.height-h*300/25.4))>1.5:
                raise ValueError("Expected a full-size 300 ppi template")
            im.verify()
    else:
        raise ValueError("Expected PDF, JPEG, or PNG template")


def wrap(p,plan,inputs,target):
    import pymupdf as fitz
    spec = p["print"]["wrap"]
    w,h = spec["width"],spec["height"]
    src = inputs["wrap_art"]
    with Image.open(src) as im:
        if abs(im.width-im.height*w/h)>1.5:
            raise ValueError("Artwork does not fit the wrap without distortion")
        if plan["platform"]=="clube":
            if im.mode!="CMYK" or im.format!="JPEG":
                raise ValueError("Provide an approved CMYK JPEG")
            shutil.copyfile(src,target)
        else:
            if im.format not in ("PNG","JPEG") or "A" in im.getbands() or "transparency" in im.info:
                raise ValueError("Use opaque PNG or JPEG artwork")
            with fitz.open() as doc:
                pg = doc.new_page(width=w*72/25.4,height=h*72/25.4)
                pg.insert_image(pg.rect,filename=str(src))
                doc.save(target)


def build(role,p,plan,inputs,ast,target):
    if role=="wrap":
        wrap(p,plan,inputs,target)
    elif role=="front":
        if target.suffix not in (".jpg",".jpeg",".png"):
            raise ValueError("Expected JPEG or PNG")
        shutil.copyfile(inputs["cover"],target)
    else:
        if not ast or not p.get("title") or not p.get("author"):
            raise ValueError("Missing manuscript, title, or author")
        base = inputs["project"].parent
        if role in ("reading","interior"):
            pdf(ast,p,plan,role,target,base)
        else:
            args = ["-f","json","-t","epub3" if role=="epub" else "docx","--toc",
                    "--fail-if-warnings","-M","title="+p["title"],"-M","author="+p["author"],
                    "-M","lang="+plan["language"],"-M","dir="+p["direction"],"-o",str(target)]
            if role=="epub" and "cover" in inputs:
                args.append("--epub-cover-image="+str(inputs["cover"]))
            if role=="epub" and p.get("isbn",{}).get("epub"):
                args+=["-M","identifier=urn:isbn:"+p["isbn"]["epub"]]
            pandoc(args,ast,base)
            if role=="epub":
                accessibility(target,p,plan)



