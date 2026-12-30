"""Single command entrypoint for this skill; detailed checks remain modular."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "quality-control.json"


def load_config() -> dict:
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("skill") != "lulu-ebooks":
        raise ValueError("Unsupported or mismatched Lulu quality-control config")
    for key in ("skill_check", "distribution_check", "build", "qa", "package"):
        rel = data.get("commands", {}).get(key)
        if not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError(f"Invalid command path in quality-control config: {key}")
        if not (ROOT / rel).is_file():
            raise FileNotFoundError(f"Configured command does not exist: {rel}")
    policy = data.get("quality_policy", {})
    if not all(policy.get(name) is True for name in (
        "never_promote_not_available_to_pass",
        "readiness_requires_candidate_bound_evidence",
        "automated_qa_does_not_claim_human_or_platform_review",
    )):
        raise ValueError("Quality-control config weakens a required release invariant")
    if data.get("output_policy", {}).get("generate_python_files_in_book_directories") is not False:
        raise ValueError("Quality-control config must prohibit generated Python in book directories")
    return data


def invoke(config: dict, command: str, args: list[str]) -> int:
    target = ROOT / config["commands"][command]
    return subprocess.run([sys.executable, str(target), *args], cwd=ROOT).returncode


def validate_book_language(config: dict, book_json: str) -> None:
    metadata = json.loads(Path(book_json).read_text(encoding="utf-8-sig")).get("metadata", {})
    expected = config["scope"]["language"]
    if metadata.get("language", "").casefold() != expected.casefold():
        raise ValueError(f"This Lulu workflow requires metadata.language={expected}")


def validate_delivery_roles(config: dict, title_dir: str) -> None:
    title = Path(title_dir)
    master = json.loads((title / "MASTER.json").read_text(encoding="utf-8-sig"))
    expected = config["scope"]["language"]
    if master.get("identity", {}).get("language", "").casefold() != expected.casefold():
        raise ValueError(f"This Lulu workflow requires delivery identity.language={expected}")
    roles = config["scope"]["role_extensions"]
    seen = set()
    for product in master.get("products", []):
        role, path = product.get("role"), product.get("path", "")
        suffixes = roles.get(role)
        if not suffixes or Path(path).suffix.lower() not in suffixes:
            raise ValueError(f"Undeclared or wrong-format delivery product: {role} {path}")
        seen.add(role)
    missing = set(config["scope"]["required_product_roles"]) - seen
    if missing:
        raise ValueError("Missing required product roles: " + ", ".join(sorted(missing)))


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="Run skill regression and distribution-integrity checks")
    b = sub.add_parser("build", help="Build EPUB and editable DOCX from a semantic book.json")
    b.add_argument("book_json")
    b.add_argument("--out-dir", required=True)
    b.add_argument("--copyedit-attested", action="store_true")
    b.add_argument("--ace-report-file")
    b.add_argument("--run-ace", action="store_true")
    b.add_argument("--cover-layout", action="append", default=[])
    b.add_argument("--docx-profile", choices=["editable", "lulu_conversion"], default="editable")
    q = sub.add_parser("qa", help="Run integrated exact-file EPUB/DOCX QA")
    q.add_argument("book_json")
    q.add_argument("--epub", required=True)
    q.add_argument("--docx", required=True)
    q.add_argument("--json-out", required=True)
    q.add_argument("--ace-report-file")
    q.add_argument("--run-ace", action="store_true")
    q.add_argument("--cover-layout", action="append", default=[])
    q.add_argument("--docx-profile", choices=["editable", "lulu_conversion"], default="editable")
    d = sub.add_parser("package", help="Validate or package a complete Lulu title delivery")
    d.add_argument("--title-dir", required=True)
    d.add_argument("--zip-name", required=True)
    d.add_argument("--validate-only", action="store_true")
    return p


def main() -> int:
    args = parser().parse_args()
    config = load_config()
    if args.command == "check":
        result = invoke(config, "distribution_check", ["--root", str(ROOT)])
        return result or invoke(config, "skill_check", [])
    if args.command == "build":
        validate_book_language(config, args.book_json)
        forwarded = [args.book_json, "--out-dir", args.out_dir]
        for flag in ("--copyedit-attested", "--run-ace"):
            if getattr(args, flag[2:].replace("-", "_")):
                forwarded.append(flag)
        for flag in ("--ace-report-file", "--docx-profile"):
            value = getattr(args, flag[2:].replace("-", "_"))
            if value:
                forwarded.extend([flag, value])
        for layout in args.cover_layout:
            forwarded.extend(["--cover-layout", layout])
        return invoke(config, "build", forwarded)
    if args.command == "qa":
        validate_book_language(config, args.book_json)
        if Path(args.epub).suffix.lower() != ".epub" or Path(args.docx).suffix.lower() != ".docx":
            raise ValueError("Exact-file QA requires an .epub and a .docx input")
        forwarded = [args.book_json, "--epub", args.epub, "--docx", args.docx, "--json-out", args.json_out,
                     "--docx-profile", args.docx_profile]
        if args.ace_report_file:
            forwarded.extend(["--ace-report-file", args.ace_report_file])
        if args.run_ace:
            forwarded.append("--run-ace")
        for layout in args.cover_layout:
            forwarded.extend(["--cover-layout", layout])
        return invoke(config, "qa", forwarded)
    validate_delivery_roles(config, args.title_dir)
    forwarded = ["--title-dir", args.title_dir, "--zip-name", args.zip_name]
    if args.validate_only:
        forwarded.append("--validate-only")
    return invoke(config, "package", forwarded)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Lulu control error: {exc}", file=sys.stderr)
        raise SystemExit(2)
