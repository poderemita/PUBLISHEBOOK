"""Project boundaries, conditional routing, and source identity."""
import hashlib
import json
import re
from pathlib import Path
import jsonschema
import langcodes
import yaml

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"),
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))


CFG = read(ROOT / "config/workflow.json")
SCHEMA = read(ROOT / "schemas/project.json")


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def local(base, name):
    p = Path(name)
    if p.anchor or ".." in p.parts or ":" in name:
        raise ValueError("Expected a relative project path")
    result = (base / p).resolve(strict=True)
    if not result.is_relative_to(base.resolve()) or not result.is_file():
        raise ValueError("Expected a file inside the project")
    return result


def header(text):
    m = re.match(r"\A---[ \t]*\n(.*?)\n(?:---|\.\.\.)[ \t]*(?:\n|$)", text, re.S)
    if text.startswith("---\n") and not m:
        raise ValueError("Unclosed metadata")
    meta = yaml.safe_load(m[1]) if m else {}
    if not isinstance(meta, dict):
        raise ValueError("Expected a metadata mapping")
    return meta, text[m.end():] if m else text


def locale(value):
    if not isinstance(value, str) or "_" in value or not langcodes.tag_is_valid(value):
        raise ValueError(f"Invalid language tag: {value}")
    return langcodes.standardize_tag(value)


def route(p, meta=None):
    jsonschema.validate(p, SCHEMA)
    meta = meta or {}
    task = p["task"]
    platform = p.get("platform", "local")
    channel = p.get("channel", "store")
    products = p.get("products", [])
    lang = locale(p.get("language") or meta.get("lang") or CFG["language"])
    if meta.get("lang") and locale(meta["lang"]) != lang:
        raise ValueError("Conflicting manuscript language")
    for key in ("title", "author", "direction"):
        original = meta.get("dir" if key == "direction" else key)
        if original and key in p and p[key] != original:
            raise ValueError("Conflicting " + key)
    digital = bool(set(products) & {"reading","epub","front"})
    physical = bool(set(products) & {"interior","wrap"})
    medium = p.get("medium") or ("both" if digital and physical else
              "print" if physical else "digital" if digital else None)
    if (physical and medium == "digital") or (digital and medium == "print"):
        raise ValueError("Products conflict with medium")
    experts = CFG["tasks"][task].copy()
    questions, pending = [], {}
    if task in ("cover","produce","full","write") and not medium:
        questions.append("Will this book be digital, print, or both?")
    if task in ("produce","full","cover","audit"):
        if platform != "local":
            experts.append("platform")
        if digital or medium in ("both","digital") or "docx" in products:
            experts.append("digital")
        if physical or medium in ("both","print"):
            experts.append("print")
        if task == "audit" and set(products) & {"front","wrap"}:
            experts.append("designer")
        if "wrap" in products:
            spec = p.get("print",{})
            missing = sorted({"wrap","template","paper","binding","pages"} - spec.keys())
            if missing:
                pending["wrap"] = ["Missing " + x for x in missing]
        if "interior" in products and not p.get("print"):
            pending["interior"] = ["Missing trim and margins"]
        if channel == "retail" and platform == "lulu" and digital:
            if lang.split("-")[0] != "en":
                pending["retail_ebook"] = ["English required for Lulu retail ebooks"]
            if not p.get("isbn",{}).get("epub"):
                pending.setdefault("retail_ebook",[]).append("Assigned EPUB ISBN required")
    stages = {"Q01","Q12"}
    for expert, keys in {"research":["Q02"],"development":["Q03","Q04"],
          "linguistics":["Q05"],"copyeditor":["Q04","Q05"],"proofreader":["Q04","Q05"],
          "creative":["Q06"],"designer":["Q06"],"platform":["Q09"],
          "digital":["Q07","Q08","Q11"],"print":["Q07","Q11"]}.items():
        if expert in experts:
            stages.update(keys)
    if len(products)>1:
        stages.add("Q10")
    if products:
        stages.add("Q11")
    if "epub" in products:
        stages.add("Q08")
    return dict(language=lang,report_language=locale(p.get("report_language",CFG["language"])),
                medium=medium,platform=platform,channel=channel,products=products,
                experts=list(dict.fromkeys(experts)),questions=questions,pending=pending,
                gates={k:CFG["gate_names"][k] for k in sorted(stages)})


def project(file):
    file = Path(file).resolve(strict=True)
    p = read(file)
    jsonschema.validate(p, SCHEMA)
    base = file.parent
    inputs = {"project":file}
    for key in ("source","cover","wrap_art","claims","review"):
        if key in p:
            inputs[key] = local(base,p[key])
    if p.get("print",{}).get("template"):
        inputs["template"] = local(base,p["print"]["template"])
    meta, body = header(inputs["source"].read_text(encoding="utf-8-sig")) if "source" in inputs else ({}, "")
    plan = route(p,meta)
    for key in ("title","author"):
        p.setdefault(key,meta.get(key))
    p.setdefault("direction",meta.get("dir","ltr"))
    if p["direction"] not in ("ltr","rtl"):
        raise ValueError("Unsupported direction")
    if "review" in inputs:
        plan["review_sha256"] = digest(inputs["review"])
    if "claims" in inputs:
        rows = read(inputs["claims"])
        keys = set(read(ROOT/"templates/claims.json")[0])
        if not isinstance(rows,list) or not rows or any(not isinstance(r,dict) or not keys <= set(r) for r in rows):
            raise ValueError("Incomplete claim register")
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("Duplicate claim IDs")
        plan["claims_pending"] = [r["id"] for r in rows if r["status"]!="PASS" or
                                  not all(r[k] for k in keys-{"secondary","contradictions"})]
        plan["gates"]["Q02"] = CFG["gate_names"]["Q02"]
    plan["inputs"] = {k:digest(v) for k,v in inputs.items() if k!="review"}
    return p,plan,inputs,body
