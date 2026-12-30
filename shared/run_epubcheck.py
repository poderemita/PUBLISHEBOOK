#!/usr/bin/env python3
from __future__ import annotations
import os, re, shutil, subprocess
from pathlib import Path

OUTPUT_ENCODING = "mbcs" if os.name == "nt" else "utf-8"


def _version(cmd_prefix: list[str]) -> str | None:
    candidates = [cmd_prefix + ["--version"], cmd_prefix + ["-version"]]
    for cmd in candidates:
        try:
            p = subprocess.run(cmd, text=True, encoding=OUTPUT_ENCODING, errors="replace", capture_output=True, timeout=20)
        except Exception:
            continue
        text = ((p.stdout or "") + "\n" + (p.stderr or "")).strip()
        m = re.search(r"(?i)epubcheck\s*(?:version)?\s*[:=]?\s*v?(\d+(?:\.\d+){0,2})", text)
        if not m:
            m = re.search(r"\b(\d+\.\d+(?:\.\d+)?)\b", text)
        if m:
            return m.group(1)
    return None


def _resolve_java(explicit: str | None = None) -> str | None:
    candidates = [explicit, os.environ.get("EPUBCHECK_JAVA")]
    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidates.extend([str(Path(java_home) / "bin" / "java.exe"), str(Path(java_home) / "bin" / "java")])
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    return shutil.which("java")


def run_epubcheck(epub: str | Path, *, java_executable: str | None = None, jar_path: str | Path | None = None) -> dict:
    epub = str(Path(epub).resolve()); cmd=None; prefix=None
    exe=shutil.which("epubcheck")
    jar = str(Path(jar_path or os.environ.get("EPUBCHECK_JAR", "")).resolve()) if (jar_path or os.environ.get("EPUBCHECK_JAR")) else None
    java = _resolve_java(java_executable)
    if exe:
        prefix=[exe]; cmd=[exe,epub]
    elif jar and Path(jar).is_file() and java:
        prefix=[java,"-jar",jar]; cmd=prefix+[epub]
    if not cmd:
        return {"status":"NOT_AVAILABLE","command":None,"version":None,"stdout":"","stderr":""}
    version=_version(prefix or [])
    p=subprocess.run(cmd,text=True,encoding=OUTPUT_ENCODING,errors="replace",capture_output=True)
    stdout=p.stdout or ""; stderr=p.stderr or ""
    return {"status":"PASS" if p.returncode==0 else "FAIL","command":cmd,"version":version,"returncode":p.returncode,"stdout":stdout[-12000:],"stderr":stderr[-12000:]}


def main():
    import argparse, json
    ap = argparse.ArgumentParser(description="Run official EPUBCheck with a system or explicit portable Java runtime")
    ap.add_argument("epub")
    ap.add_argument("--java", help="Explicit Java runtime path; also accepted through EPUBCHECK_JAVA or JAVA_HOME")
    ap.add_argument("--jar", help="Explicit EPUBCheck JAR path; defaults to EPUBCHECK_JAR")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    report = run_epubcheck(args.epub, java_executable=args.java, jar_path=args.jar)
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.json_out:
        Path(args.json_out).write_text(payload, encoding="utf-8")
    print(payload)
    raise SystemExit(1 if report.get("status") == "FAIL" else 0)


if __name__ == "__main__":
    main()
