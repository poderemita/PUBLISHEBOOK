"""Render local Markdown as editable DOCX or reflowable EPUB candidates."""
import argparse
import subprocess
import re
import yaml
from pathlib import Path
from pypandoc import get_pandoc_path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--formats", nargs="+", choices=["docx", "epub"], required=True)
p.add_argument("--lang", help="BCP 47 locale, defaults to source metadata or en-US")
p.add_argument("--rtl", action="store_true")
p.add_argument("--cover", type=Path)
a = p.parse_args()
src = a.source.resolve(strict=True)
header = re.match(r"\A---[ \t]*\n(.*?)\n(?:---|\.\.\.)[ \t]*(?:\n|$)", src.read_text(encoding="utf-8-sig"), re.S)
meta = (yaml.safe_load(header[1]) or {}) if header else {}
if not isinstance(meta, dict):
    p.error("Expected a YAML metadata mapping")
source_lang = str(meta.get("lang") or "")
a.lang = a.lang or source_lang or "en-US"
if not re.fullmatch(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*", a.lang):
    p.error("Expected a hyphenated language tag such as en-US")
if source_lang and a.lang.lower() != source_lang.lower():
    p.error("Source language conflicts with --lang. Check the edition before building.")
direction = "rtl" if a.rtl else meta.get("dir", "ltr")
if direction not in ("ltr", "rtl"):
    p.error("Expected dir: ltr or rtl")
out = a.output.resolve()
out.mkdir(parents=True, exist_ok=True)
if any(out.iterdir()):
    p.error("Use an empty staging directory")
for fmt in dict.fromkeys(a.formats):
    target = out / (src.stem + "." + fmt)
    args = [get_pandoc_path(), str(src), "-f", "markdown", "-t",
            "epub3" if fmt == "epub" else "docx", "--toc",
            "-M", "lang=" + a.lang, "-M", "dir=" + direction,
            "--fail-if-warnings", "-o", str(target)]
    if fmt == "epub" and a.cover:
        args.append("--epub-cover-image=" + str(a.cover.resolve(strict=True)))
    subprocess.run(args, cwd=src.parent, check=True)
    print(target)
