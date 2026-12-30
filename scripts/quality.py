"""Inspect actual files. Technical success never grants editorial approval."""
import re
import subprocess
import sys
import json
import os
from pathlib import Path
import zipfile
from xml.etree import ElementTree as ET
import pymupdf as fitz
from PIL import Image
from workflow import ROOT, read, digest, locale

UNIT = 72/25.4


def pdf(path,role,p,platform,profile,errors,open_checks):
    spec = p.get("print",{})
    expected = spec.get("wrap",{}) if role=="wrap" else spec if role=="interior" else {}
    if role!="reading" and not expected:
        open_checks.append("Template dimensions")
    bleed = spec.get("bleed",0) if role=="interior" else 0
    minimum = profile.get("min_ppi",300)
    data = dict(low_ppi=[],unembedded=[],margin_flags=[],transparent_pages=[],blank_pages=[],spaces=[])
    with fitz.open(path) as doc:
        if not doc.is_pdf or doc.is_encrypted or not len(doc):
            raise ValueError("Expected an unlocked PDF")
        data["pages"] = len(doc)
        data["title"] = doc.metadata.get("title")
        if role=="wrap" and len(doc)!=1:
            errors.append("Expected one exterior wrap page")
        if role=="interior":
            if spec.get("pages") and len(doc)!=spec["pages"]:
                errors.append("Page count changed. Recalculate the spine")
            if platform=="clube":
                lo,hi = profile["page_range"]
                if not lo<=len(doc)<=hi or path.stat().st_size>profile["max_bytes"]:
                    errors.append("Clube page count or file size")
                if [spec.get("width"),spec.get("height")] not in profile["trim"]:
                    open_checks.append("Confirm nonstandard trim with publisher")
                open_checks.extend(["Specialized PDF/X validation","CMYK and output intent"])
            if spec.get("margin",0)<profile.get("safety_mm",0):
                errors.append("Declared safety margin below profile")
            if platform=="lulu" and bleed and abs(bleed-profile["bleed_mm"])>0.01:
                errors.append("Unexpected Lulu full bleed")
        fonts = {}
        for n,page in enumerate(doc,1):
            if expected:
                for label,box,extra in [("MediaBox",page.mediabox,2*bleed),
                                        ("TrimBox",page.trimbox,0),("BleedBox",page.bleedbox,2*bleed)]:
                    if role=="wrap" and label!="MediaBox":
                        continue
                    if any(abs(actual/UNIT-expected[key]-extra)>0.1 for actual,key in
                           ((box.width,"width"),(box.height,"height"))) or page.rotation:
                        errors.append(f"{label} mismatch on page {n}")
            for font in page.get_fonts():
                ref = font[0]
                if ref not in fonts:
                    fonts[ref] = bool(ref and doc.extract_font(ref)[3])
                if not fonts[ref]:
                    data["unembedded"].append([n,font[3]])
            images = page.get_image_info()
            if not images and not page.get_text().strip():
                data["blank_pages"].append(n)
            for image in images:
                a,b,c,d,_,_ = image["transform"]
                ppi = min(72*image["width"]/max(0.001,(a*a+b*b)**.5),
                          72*image["height"]/max(0.001,(c*c+d*d)**.5))
                if ppi<minimum-1:
                    data["low_ppi"].append([n,round(ppi,1)])
                if role=="wrap" and ppi>profile.get("max_ppi",float("inf"))+1:
                    errors.append("Wrap image above profile resolution")
                if image["cs-name"] not in data["spaces"]:
                    data["spaces"].append(image["cs-name"])
            if any(x[1] for x in page.get_images()) or any(x.get("fill_opacity",1) is not None
                    and x.get("fill_opacity",1)<1 for x in page.get_drawings() if x.get("fill")):
                data["transparent_pages"].append(n)
            if role=="interior":
                margin = max(profile.get("safety_mm",0),spec.get("margin",0))*UNIT
                safe = page.trimbox+(margin,margin,-margin,-margin)
                if any(not safe.contains(fitz.Rect(*block[:4])) for block in page.get_text("blocks") if block[6]==0):
                    data["margin_flags"].append(n)
        if data["unembedded"]:
            errors.append("Unembedded fonts")
        if data["low_ppi"] and role!="reading":
            errors.append("Insufficient effective PPI")
        for field in ("margin_flags","blank_pages","transparent_pages"):
            if data[field]:
                open_checks.append("Inspect "+field)
        open_checks.append("Visual inspection of all pages, fonts, layout, and color")
        return data


def image(path,role,p,platform,profile,errors,open_checks):
    with Image.open(path) as im:
        im.load()
        size = list(im.size)
        dpi = im.info.get("dpi")
        icc = bool(im.info.get("icc_profile"))
        if role=="wrap":
            spec = p["print"]["wrap"]
            if im.mode!="CMYK" or im.format!="JPEG":
                errors.append("Expected CMYK JPEG")
            if not icc:
                open_checks.append("Missing ICC profile")
            if not dpi or min(dpi)<299 or path.stat().st_size>profile["max_bytes"]:
                errors.append("Check JPEG density and file size")
            if any(abs(actual-spec[key]*300/25.4)>1.5 for actual,key in zip(size,["width","height"])):
                errors.append("Wrap pixel dimensions at 300 ppi")
        elif platform=="lulu":
            if im.mode!="RGB" or im.format not in ("JPEG","PNG"):
                errors.append("Expected RGB JPEG or PNG")
            if p.get("channel")=="retail":
                if size!=profile["retail"]:
                    errors.append("Retail dimensions")
                if dpi and max(dpi)>300:
                    errors.append("Retail resolution")
            elif any(not lo<=v<=hi for v,lo,hi in zip(size,profile["store_min"],profile["store_max"])):
                errors.append("Store dimensions")
            if path.stat().st_size>profile["max_bytes"] or (dpi and min(dpi)<72):
                errors.append("Cover file size or density")
            if not dpi:
                open_checks.append("Confirm image density")
        open_checks.append("Check thumbnail, credits, color proof, and licensed assets")
        return dict(pixels=size,mode=im.mode,icc=icc,dpi=dpi)


def external(path,script,extra):
    runner = ROOT/"engines/lulu/scripts"/script
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["JAVA_TOOL_OPTIONS"] = "-Duser.language=en -Duser.country=US"
    venv = Path(sys.prefix)
    jars = sorted((venv/"epubcheck").glob("*/epubcheck.jar"))
    if jars:
        env.setdefault("EPUBCHECK_JAR",str(jars[-1]))
    try:
        from jdk4py import JAVA
        env.setdefault("EPUBCHECK_JAVA", str(Path(JAVA).with_suffix(".exe") if os.name=="nt" else JAVA))
    except ImportError:
        pass
    tools = venv/"ace/node_modules/.bin"
    if tools.is_dir():
        env["PATH"] = str(tools)+os.pathsep+env.get("PATH","")
        chrome = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
        if chrome.exists():
            env.setdefault("PUPPETEER_EXECUTABLE_PATH",str(chrome))
    run = subprocess.run([sys.executable,str(runner),str(path),*extra],
                         capture_output=True,timeout=240,env=env)
    try:
        result = json.loads(run.stdout.decode("utf8"))
    except (ValueError,UnicodeError):
        return {"status":"UNVERIFIED","reason":run.stderr.decode(errors="replace")[-500:]}
    if run.returncode and result.get("status")=="PASS":
        return {"status":"UNVERIFIED"}
    return result


def document(path,role,p,plan,errors,open_checks,qa):
    details = {}
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>700_000_000 or z.testzip():
            raise ValueError("Archive size or CRC failure")
        if role=="epub":
            if z.read("mimetype")!=b"application/epub+zip" or z.namelist()[0]!="mimetype":
                errors.append("Invalid EPUB mimetype")
            package = ET.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
            xml = ET.fromstring(z.read(package))
            lang = xml.findtext(".//{*}language")
            assets = xml.findall(".//{*}item")
            if not xml.findall(".//{*}itemref") or not any("nav" in x.get("properties","").split() for x in assets):
                errors.append("Missing spine or navigation")
            if not any("cover-image" in x.get("properties","").split() for x in assets):
                open_checks.append("Internal cover")
            if not any(node.get("property")=="schema:accessibilitySummary" and node.text for node in xml.findall(".//{*}meta")):
                open_checks.append("Provide an accurate localized accessibility summary")
            isbn = p.get("isbn",{}).get("epub")
            if isbn and not any(isbn in (x.text or "") for x in xml.findall(".//{*}identifier")):
                errors.append("EPUB ISBN mismatch")
        else:
            xml = ET.fromstring(z.read("docProps/core.xml"))
            style = ET.fromstring(z.read("word/styles.xml"))
            lang = style.find(".//{*}docDefaults//{*}lang").get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val")
            ET.fromstring(z.read("word/document.xml"))
            open_checks.append("Render and inspect DOCX and list numbering")
        details.update(language=lang,title=xml.findtext(".//{*}title"),author=xml.findtext(".//{*}creator"))
        if locale(lang or "")!=plan["language"]:
            errors.append("Document language mismatch")
        for key in ("title","author"):
            if p.get(key) and details[key]!=p[key]:
                errors.append("Metadata mismatch: "+key)
    if role=="epub":
        open_checks.append("Manual accessibility, reflow, notes and reading order")
        for name,script,args in [("EPUBCheck","run_epubcheck.py",[]),
                                ("Ace","run_ace.py",["--report-dir",str(qa/"ace") if qa else ""])]:
            result = external(path,script,args) if qa else {"status":"REQUIRED"}
            details[name] = result
            if result.get("status")=="FAIL":
                errors.append(name)
            elif result.get("status")!="PASS":
                open_checks.append(name)
    return details


def inspect(path,role,p,plan,qa=None):
    before = digest(path)
    errors,checks = [],[]
    platform = plan["platform"]
    profile = read(ROOT/"platforms"/(platform+".json")) if platform!="local" else {}
    if role in ("docx","epub"):
        info = document(path,role,p,plan,errors,checks,qa)
    elif role=="front" or (role=="wrap" and platform=="clube"):
        info = image(path,role,p,platform,profile,errors,checks)
    else:
        info = pdf(path,role,p,platform,profile,errors,checks)
    if role=="wrap":
        checks.append("Compare panels, spine, folds, barcode and final pagination against template")
    if before!=digest(path):
        raise ValueError("Artifact changed during inspection")
    return dict(file=path.name,sha256=before,bytes=path.stat().st_size,
                mechanical="FAIL" if errors else "PASS",errors=errors,required=checks,details=info)


