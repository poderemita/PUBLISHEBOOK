#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import zipfile
from xml.etree import ElementTree as ET


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _overall_earl_outcome(data: Any) -> str | None:
    """Return a report-level EARL outcome when present.

    Ace's EARL report commonly ends with a root-level
    {"earl:result": {"earl:outcome": "pass|fail"}}. Do not infer PASS from
    individual assertions when the report-level outcome is absent.
    """
    if isinstance(data, dict):
        result = data.get("earl:result")
        if isinstance(result, dict):
            outcome = result.get("earl:outcome")
            if isinstance(outcome, str):
                return outcome.lower()
        # Some serializers expose the outcome directly at root.
        outcome = data.get("earl:outcome")
        if isinstance(outcome, str):
            return outcome.lower()
    return None


def _epub_identity(epub: Path) -> dict[str, str | None]:
    """Read identity fields from the package document to preserve run provenance."""
    container_ns = "urn:oasis:names:tc:opendocument:xmlns:container"
    dc_ns = "http://purl.org/dc/elements/1.1/"
    with zipfile.ZipFile(epub) as zf:
        container = ET.fromstring(zf.read("META-INF/container.xml"))
        rootfile = container.find(f".//{{{container_ns}}}rootfile")
        if rootfile is None or not rootfile.get("full-path"):
            raise ValueError("EPUB container has no package document")
        opf = ET.fromstring(zf.read(rootfile.get("full-path")))
    values = {}
    for name in ("identifier", "title", "creator", "language"):
        node = opf.find(f".//{{{dc_ns}}}{name}")
        values[name] = node.text.strip() if node is not None and node.text else None
    return values


def _report_identity(data: dict[str, Any]) -> dict[str, str | None]:
    subject = data.get("earl:testSubject")
    meta = subject.get("metadata", {}) if isinstance(subject, dict) else {}
    titles = meta.get("dc:title")
    if isinstance(titles, list):
        title = titles[0] if titles else None
    else:
        title = titles
    return {
        "identifier": meta.get("dc:identifier"),
        "title": title,
        "creator": meta.get("dc:creator"),
        "language": meta.get("dc:language"),
    }


def _ace_version(exe: str | None) -> str | None:
    if not exe:
        return None
    try:
        proc = subprocess.run([exe, "--version"], text=True, capture_output=True, timeout=30)
        lines = (proc.stdout or proc.stderr).strip().splitlines()
        return lines[0].strip() if proc.returncode == 0 and lines else None
    except Exception:
        return None


def _parse_ace_output(report_dir: Path) -> dict[str, Any]:
    json_files = sorted(report_dir.rglob("*.json"))
    parsed = []
    overall = None
    overall_source = None
    overall_identity = None
    for path in json_files:
        if path.name == "ace-run.json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        outcome = _overall_earl_outcome(data)
        parsed.append({"file": str(path.relative_to(report_dir)), "sha256": sha256(path), "overall_earl_outcome": outcome})
        if outcome in {"pass", "fail"}:
            # Prefer obvious EARL/report filenames, otherwise retain the first
            # root-level result found.
            name = path.name.lower()
            if overall is None or "earl" in name:
                overall = outcome
                overall_source = str(path.relative_to(report_dir))
                overall_identity = _report_identity(data)
                if "earl" in name:
                    break
    return {
        "overall_earl_outcome": overall,
        "overall_outcome_source": overall_source,
        "report_identity": overall_identity,
        "json_reports": parsed,
    }



def ingest_ace_report(report_source: str | Path, epub: str | Path) -> dict[str, Any]:
    """Import an Ace report; require its run record to prove exact-candidate binding."""
    epub_path = Path(epub).resolve()
    src = Path(report_source).resolve()
    base = {
        "tool": "DAISY Ace (user-supplied report)",
        "epub": str(epub_path),
        "sha256": sha256(epub_path) if epub_path.exists() else None,
        "report_source": str(src),
        "binding": "UNVERIFIED until ace-run.json matches candidate and report hashes",
    }
    if not src.exists():
        return {**base, "status": "REQUIRED", "overall_earl_outcome": None, "error": "Ace report source not found"}

    temp_context = None
    if src.is_dir():
        report_root = src
    elif src.suffix.lower() == ".zip":
        temp_context = tempfile.TemporaryDirectory(prefix="ebook-edition-ace-import-")
        report_root = Path(temp_context.name)
        with zipfile.ZipFile(src) as zf:
            zf.extractall(report_root)
    elif src.suffix.lower() == ".json":
        report_root = src.parent
    else:
        return {**base, "status": "REQUIRED", "overall_earl_outcome": None, "error": "Supply Ace JSON, report directory, or ZIP output"}

    parsed = _parse_ace_output(report_root)
    outcome = parsed.get("overall_earl_outcome")
    manifest_path = next(iter(report_root.rglob("ace-run.json")), None)
    binding_status = "UNVERIFIED"
    binding_error = "No Ace run manifest binds this report to the candidate EPUB."
    if manifest_path and epub_path.exists():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            report_items = manifest.get("report_files", [])
            if report_items:
                report_files_valid = bool(report_items) and all(
                    isinstance(item, dict)
                    and isinstance(item.get("file"), str)
                    and not Path(item["file"]).is_absolute()
                    and ".." not in Path(item["file"]).parts
                    and (manifest_path.parent / item["file"]).is_file()
                    and item.get("sha256") == sha256(manifest_path.parent / item["file"])
                    for item in report_items
                )
                has_json_report = any(Path(item.get("file", "")).suffix.lower() == ".json" for item in report_items if isinstance(item, dict))
                report_matches = report_files_valid and has_json_report
            else:
                # Earlier exact-candidate manifests bind one Ace JSON report by hash.
                # Accept only a report file in the manifest directory tree with that exact hash.
                expected_report_hash = manifest.get("report_sha256")
                json_reports = [p for p in report_root.rglob("*.json") if p.resolve() != manifest_path.resolve()]
                report_matches = bool(expected_report_hash) and any(
                    sha256(report_path) == expected_report_hash for report_path in json_reports
                )
            if manifest.get("epub_sha256") == base["sha256"] and report_matches:
                binding_status, binding_error = "PASS", None
            else:
                binding_error = "Ace run manifest hash does not match the candidate EPUB or its report."
        except Exception as exc:
            binding_error = f"Ace run manifest is invalid: {exc}"
    if temp_context:
        temp_context.cleanup()
    status = ("UNVERIFIED" if binding_status != "PASS" else
              ("PASS" if outcome == "pass" else ("FAIL" if outcome == "fail" else "REQUIRED")))
    return {
        **base,
        "status": status,
        "binding_status": binding_status,
        "binding_error": binding_error,
        "overall_earl_outcome": outcome,
        "overall_outcome_source": parsed.get("overall_outcome_source"),
        "report_identity": parsed.get("report_identity"),
        "json_reports": parsed.get("json_reports", []),
    }


def run_ace(epub: str | Path, report_dir: str | Path | None = None) -> dict[str, Any]:
    epub_path = Path(epub).resolve()
    exe = shutil.which("ace")
    candidate_hash = sha256(epub_path) if epub_path.exists() else None
    try:
        identity = _epub_identity(epub_path) if epub_path.exists() else None
    except Exception as exc:
        identity = None
        identity_error = str(exc)
    else:
        identity_error = None
    base = {
        "tool": "DAISY Ace",
        "epub": str(epub_path),
        "sha256": candidate_hash,
        "epub_sha256": candidate_hash,
        "epub_identity": identity,
        "epub_identity_error": identity_error,
        "ace_version": _ace_version(exe),
    }
    if not exe:
        return {**base, "status": "NOT_AVAILABLE", "command": None, "returncode": None, "overall_earl_outcome": None, "report_files": [], "stderr": "Ace executable not found on PATH"}

    def execute(output_dir: Path) -> dict[str, Any]:
        output_dir.mkdir(parents=True, exist_ok=True)
        if any(output_dir.iterdir()):
            return {**base, "status": "REQUIRED", "command": None, "returncode": None,
                    "overall_earl_outcome": None, "report_files": [], "stderr": "Report directory must be empty to prevent stale evidence."}
        cmd = [exe, "-f", "-o", str(output_dir), str(epub_path)]
        proc = subprocess.run(cmd, text=True, capture_output=True)
        parsed = _parse_ace_output(output_dir)
        outcome = parsed.get("overall_earl_outcome")
        report_identity = parsed.get("report_identity")
        compared = ["identifier", "title", "creator", "language"]
        identity_match = bool(identity and report_identity and all(identity.get(k) and report_identity.get(k) == identity.get(k) for k in compared))

        if proc.returncode != 0:
            status = "FAIL"
        elif outcome == "pass" and identity_match:
            status = "PASS"
        elif outcome == "fail":
            status = "FAIL"
        else:
            status = "REQUIRED"

        report = {
            **base,
            "status": status,
            "command": cmd,
            "returncode": proc.returncode,
            "overall_earl_outcome": outcome,
            "overall_outcome_source": parsed.get("overall_outcome_source"),
            "report_identity": report_identity,
            "identity_match": identity_match,
            "json_reports": parsed.get("json_reports", []),
            "stderr": proc.stderr[-12000:],
            "stdout": proc.stdout[-12000:],
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "report_directory": str(output_dir.resolve()),
            "raw_reports_retained": True,
        }
        report_files = list(parsed.get("json_reports", []))
        for html_path in sorted(output_dir.rglob("report.html")):
            report_files.append({"file": str(html_path.relative_to(output_dir)), "sha256": sha256(html_path), "media_type": "text/html"})
        report["report_files"] = report_files
        (output_dir / "ace-run.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return report

    if report_dir is not None:
        output_dir = Path(report_dir).resolve()
        return execute(output_dir)
    with tempfile.TemporaryDirectory(prefix="ebook-edition-ace-") as td:
        report = execute(Path(td))
        report["report_directory"] = None
        report["raw_reports_retained"] = False
        return report


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Run DAISY Ace and require a report-level EARL pass for PASS status")
    ap.add_argument("epub")
    ap.add_argument("--report-dir", help="empty directory in the technical QA area where raw Ace reports and ace-run.json are retained")
    ap.add_argument("--json-out")
    args = ap.parse_args()
    report = run_ace(args.epub, args.report_dir)
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    if args.json_out:
        Path(args.json_out).write_text(payload, encoding="utf-8")
    print(payload)
    if report.get("status") == "FAIL":
        raise SystemExit(1)
    if report.get("status") in {"NOT_AVAILABLE", "REQUIRED"}:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
