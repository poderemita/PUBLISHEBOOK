"""Compare significant paragraph text, in reading order, with each candidate."""
import json
import posixpath
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET
import pymupdf as fitz


def normalize(s):
    return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())


def paragraphs(ast):
    def text(x):
        if isinstance(x,list):
            return "".join(text(i) for i in x)
        if not isinstance(x,dict):
            return ""
        k = x.get("t")
        if k=="Str":
            return x["c"]
        if k in ("Image","Note","Math","Code","Cite"):
            return ""
        return text(x.get("c"))
    for b in json.loads(ast)["blocks"]:
        if b["t"] in ("Para","Header","Plain"):
            s = normalize(text(b["c"]))
            if len(s)>=6:
                yield s


def rendered(path):
    if path.suffix==".pdf":
        with fitz.open(path) as doc:
            return "".join(page.get_text() for page in doc)
    with zipfile.ZipFile(path) as z:
        if path.suffix==".docx":
            doc = ET.fromstring(z.read("word/document.xml"))
            return "".join(e.text or "" for e in doc.iterfind(".//{*}t"))
        opf = ET.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
        doc = ET.fromstring(z.read(opf))
        items = {i.get("id"):i.get("href") for i in doc.findall(".//{*}item")}
        chapters = []
        for ref in doc.findall(".//{*}itemref"):
            key = posixpath.normpath(posixpath.join(posixpath.dirname(opf),items[ref.get("idref")]))
            chapters.append("".join(ET.fromstring(z.read(key)).itertext()))
        return "".join(chapters)


def compare(ast,path):
    source = list(paragraphs(ast))
    output = normalize(rendered(path))
    offset = 0
    review = []
    for index,block in enumerate(source,1):
        start = output.find(block,offset)
        if start<0:
            review.append(index)
        else:
            offset = start+len(block)
    return dict(compared=len(source),unmatched_or_out_of_order=review,
                status="UNVERIFIED" if not source or review else "PASS")
