#!/usr/bin/env python3
"""Developmental Compression Edit diagnostic for reflowable EPUB nonfiction.

This script is deliberately non-destructive. It measures structural/rhetorical signals
that can inform a contextual developmental edit. It never authorizes cuts by itself.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import statistics
import zipfile
from collections import Counter
from pathlib import Path
from typing import Iterable
from lxml import etree, html

WORD_RE = re.compile(r"\b[A-Za-z0-9][A-Za-z0-9’'_-]*\b")
SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“\"(])")
CHAPTER_RE = re.compile(r"^(chapter\b|introduction\b|conclusion\b)", re.I)
PROCESS_PATTERNS = {
    "manuscript_process": re.compile(r"\b(?:the|this) manuscript\b|manuscript lock|moves? into editing", re.I),
    "corpus_process": re.compile(r"\b(?:the|this) corpus(?: behind| used| provides| suggests| shows)?\b", re.I),
    "research_synthesis_process": re.compile(r"underlying research synthesis|research synthesis behind|used in the research synthesis", re.I),
    "automated_production_process": re.compile(r"(?:AI|language model|automated tool|internal tool).{0,40}(?:checked|generated|verified|organized) (?:the )?(?:book|manuscript|content)", re.I),
}


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_RE.split(text) if s.strip()]


def localname(tag: str) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1].lower()


def read_spine(epub: Path):
    with zipfile.ZipFile(epub) as zf:
        container = etree.fromstring(zf.read("META-INF/container.xml"))
        rootfile = container.xpath("//*[local-name()='rootfile']/@full-path")
        if not rootfile:
            raise RuntimeError("EPUB container does not declare a package document")
        opf_path = rootfile[0]
        opf = etree.fromstring(zf.read(opf_path))
        base = os.path.dirname(opf_path)
        manifest = {
            el.get("id"): el.get("href")
            for el in opf.xpath("//*[local-name()='manifest']/*[local-name()='item']")
            if el.get("id") and el.get("href")
        }
        spine_ids = [el.get("idref") for el in opf.xpath("//*[local-name()='spine']/*[local-name()='itemref']")]
        docs = []
        for idref in spine_ids:
            href = manifest.get(idref)
            if not href:
                continue
            member = os.path.normpath(os.path.join(base, href)).replace("\\", "/")
            if member not in zf.namelist() or not member.lower().endswith((".xhtml", ".html", ".htm")):
                continue
            raw = zf.read(member)
            try:
                root = html.fromstring(raw)
            except Exception:
                root = etree.fromstring(raw)
            for n in root.xpath("//*[local-name()='script' or local-name()='style' or local-name()='nav']"):
                parent = n.getparent()
                if parent is not None:
                    parent.remove(n)
            title_nodes = root.xpath("//*[local-name()='h1'][1] | //*[local-name()='h2'][1] | //*[local-name()='title'][1]")
            title = " ".join(title_nodes[0].itertext()).strip() if title_nodes else member
            paras = []
            list_items = []
            headings = []
            questions = 0
            for el in root.iter():
                ln = localname(el.tag)
                txt = " ".join(" ".join(el.itertext()).split())
                if not txt:
                    continue
                if ln == "p":
                    paras.append(txt)
                    questions += txt.count("?")
                elif ln == "li":
                    list_items.append(txt)
                    questions += txt.count("?")
                elif ln in {"h2", "h3", "h4"}:
                    headings.append(txt)
            text = " ".join(" ".join(root.itertext()).split())
            docs.append({"title": title, "path": member, "text": text, "paras": paras, "list_items": list_items, "headings": headings, "questions": questions})
        return docs


def cosine(a: Counter, b: Counter) -> float:
    if not a or not b:
        return 0.0
    common = set(a) & set(b)
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def normalized_counter(text: str) -> Counter:
    stop = set("the a an and or but if then than to of in on for with from by as at is are was were be been being this that these those it its into through over under across about between within without not no can could should would may might will do does did have has had you your we our they their them he she his her i my".split())
    toks = [w.lower() for w in words(text) if len(w) > 2 and w.lower() not in stop]
    return Counter(toks)


def metrics(epub: Path) -> dict:
    docs = read_spine(epub)
    core = [d for d in docs if CHAPTER_RE.match(d["title"]) or "chapter" in d["path"].lower()]
    if not core:
        core = docs
    core_text = " ".join(d["text"] for d in core)
    w = words(core_text)
    paras = [p for d in core for p in d["paras"]]
    lis = [x for d in core for x in d["list_items"]]
    headings = [x for d in core for x in d["headings"]]
    pwords = [len(words(p)) for p in paras]
    one_sentence = sum(1 for p in paras if len(sentences(p)) <= 1)
    questions = sum(d["questions"] for d in core)

    starters = Counter()
    for s in sentences(core_text):
        ws = words(s)
        if len(ws) >= 2:
            starters[" ".join(ws[:2]).lower()] += 1

    similarities = []
    counters = [(d["title"], normalized_counter(d["text"])) for d in core]
    for i in range(len(counters)):
        for j in range(i + 1, len(counters)):
            score = cosine(counters[i][1], counters[j][1])
            if score:
                similarities.append((score, counters[i][0], counters[j][0]))
    similarities.sort(reverse=True)

    process_hits = []
    for d in docs:
        for label, pattern in PROCESS_PATTERNS.items():
            for m in pattern.finditer(d["text"]):
                process_hits.append({"type": label, "document": d["path"], "context": d["text"][max(0, m.start()-100):m.end()+140]})

    colon_orphans = []
    # Heuristic at the text level; contextual review must confirm.
    for d in docs:
        for p in d["paras"]:
            if p.rstrip().endswith(":"):
                colon_orphans.append({"document": d["path"], "text": p[:240]})

    total = len(w) or 1
    return {
        "epub": str(epub),
        "core_words": len(w),
        "documents": len(docs),
        "chapter_like_documents": len(core),
        "paragraphs": len(paras),
        "median_paragraph_words": statistics.median(pwords) if pwords else 0,
        "paragraphs_le_12_words_pct": round(100 * sum(n <= 12 for n in pwords) / len(pwords), 2) if pwords else 0,
        "one_sentence_paragraphs_pct": round(100 * one_sentence / len(paras), 2) if paras else 0,
        "list_items": len(lis),
        "list_items_per_1000_words": round(1000 * len(lis) / total, 2),
        "headings": len(headings),
        "headings_per_1000_words": round(1000 * len(headings) / total, 2),
        "questions": questions,
        "questions_per_1000_words": round(1000 * questions / total, 2),
        "top_sentence_starters": starters.most_common(15),
        "top_chapter_similarity": [
            {"score": round(s, 4), "a": a, "b": b} for s, a, b in similarities[:10]
        ],
        "process_language_hits": process_hits,
        "colon_ending_paragraphs_for_review": colon_orphans,
        "note": "Metrics are diagnostic only. Contextual developmental review is required before any cut."
    }


def markdown(data: dict) -> str:
    lines = ["# Developmental Compression Audit", "", f"Source: `{data['epub']}`", ""]
    for label, key in [
        ("Core words", "core_words"), ("Paragraphs", "paragraphs"), ("Median paragraph words", "median_paragraph_words"),
        ("Paragraphs â‰¤12 words", "paragraphs_le_12_words_pct"), ("One-sentence paragraphs", "one_sentence_paragraphs_pct"),
        ("List items / 1,000 words", "list_items_per_1000_words"), ("Headings / 1,000 words", "headings_per_1000_words"),
        ("Questions / 1,000 words", "questions_per_1000_words")]:
        val=data[key]
        suffix="%" if key.endswith("_pct") else ""
        lines.append(f"- **{label}:** {val}{suffix}")
    lines += ["", "## Highest chapter similarity"]
    for x in data["top_chapter_similarity"][:8]: lines.append(f"- {x['score']:.4f} — {x['a']} ↔ {x['b']}")
    lines += ["", "## Repeated sentence starters"]
    for k,v in data["top_sentence_starters"]: lines.append(f"- `{k}` — {v}")
    lines += ["", "## Process-language candidates"]
    if not data["process_language_hits"]: lines.append("- None detected by the narrow production-language patterns.")
    else:
        for x in data["process_language_hits"][:30]: lines.append(f"- **{x['type']}** — `{x['document']}` — {x['context']}")
    lines += ["", "> These measurements do not justify edits on their own. Apply the claim/framework lock and contextual reading defined in `references/developmental_compression_edit.md`.", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Non-destructive Developmental Compression Edit audit for an EPUB")
    ap.add_argument("epub", type=Path)
    ap.add_argument("--json", dest="json_path", type=Path)
    ap.add_argument("--md", dest="md_path", type=Path)
    args = ap.parse_args()
    data = metrics(args.epub)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.md_path:
        args.md_path.parent.mkdir(parents=True, exist_ok=True)
        args.md_path.write_text(markdown(data), encoding="utf-8")
    if not args.json_path and not args.md_path:
        print(json.dumps(data, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
