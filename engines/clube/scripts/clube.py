"""Single command entrypoint for Clube eBook and print production workflows."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "quality-control.json"


def load_config() -> dict:
    data = json.loads(CONFIG.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("skill") != "clube-ebooks":
        raise ValueError("Unsupported or mismatched Clube quality-control config")
    commands = data.get("commands", {})
    for key in ("skill_check", "build", "qa_module", "delivery_validation"):
        rel = commands.get(key)
        if not isinstance(rel, str) or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError(f"Invalid command path in quality-control config: {key}")
        if not (ROOT / rel).is_file():
            raise FileNotFoundError(f"Configured command does not exist: {rel}")
    for rel in commands.get("test_suite", []):
        if Path(rel).is_absolute() or ".." in Path(rel).parts or not (ROOT / rel).is_file():
            raise FileNotFoundError(f"Invalid or missing test command: {rel}")
    policy = data.get("quality_policy", {})
    if not all(policy.get(name) is True for name in (
        "ace_is_bound_to_exact_epub_sha256",
        "never_promote_unverified_or_not_available_to_pass",
        "automated_checks_do_not_claim_editorial_or_platform_approval",
        "submission_and_physical_proof_are_separate_gates",
    )):
        raise ValueError("Quality-control config weakens a required release invariant")
    if data.get("output_policy", {}).get("generate_python_files_in_book_directories") is not False:
        raise ValueError("Quality-control config must prohibit generated Python in book directories")
    output = data.get("output_policy", {})
    if output.get("generate_delivery_zip") is not False:
        raise ValueError("Clube delivery must not generate a ZIP archive")
    if output.get("replace_canonical_files_in_place") is not True or output.get("create_versioned_duplicate_filenames") is not False:
        raise ValueError("Quality-control config weakens stable canonical file paths")
    return data


def invoke(rel: str, args: list[str]) -> int:
    return subprocess.run([sys.executable, str(ROOT / rel), *args], cwd=ROOT).returncode


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="Run skill validation and its regression suite")
    b = sub.add_parser("build", help="Build selected PT-BR digital formats and optional print interior")
    b.add_argument("book_json")
    b.add_argument("--out-dir", required=True)
    b.add_argument("--formats", nargs="+", choices=["pdf", "epub", "docx"], default=["pdf", "epub", "docx"])
    b.add_argument("--print-interior", action="store_true")
    b.add_argument("--evidence")
    q = sub.add_parser("qa", help="Run hash-bound QA for exact artifacts")
    q.add_argument("book_json")
    q.add_argument("--artifact", action="append", required=True, metavar="KIND=PATH")
    q.add_argument("--evidence")
    q.add_argument("--qa-dir")
    q.add_argument("--ace-report", action="append", metavar="KIND=REPORT_ROOT",
                   help="Import exact-candidate Ace evidence instead of running Ace")
    q.add_argument("--json-out", required=True)
    d = sub.add_parser("deliver", help="Validate the canonical title folder without creating an archive")
    d.add_argument("--title-dir", required=True)
    return p


def validate_language(config: dict, book_json: str) -> None:
    book = json.loads(Path(book_json).read_text(encoding="utf-8-sig"))
    expected = config["scope"]["language"]
    actual = (book.get("identity", {}).get("language")
              or book.get("metadata", {}).get("language", ""))
    if actual.casefold() != expected.casefold():
        raise ValueError(f"This Clube workflow requires metadata.language={expected}")


def run_qa(config: dict, args: argparse.Namespace) -> int:
    validate_language(config, args.book_json)
    allowed = {"pdf", "epub", "docx", "print"}
    artifacts = {}
    for value in args.artifact:
        if "=" not in value:
            raise ValueError("--artifact syntax is KIND=PATH")
        kind, raw_path = value.split("=", 1)
        if kind not in allowed or kind in artifacts:
            raise ValueError(f"Invalid or duplicate artifact kind: {kind}")
        path = Path(raw_path)
        extension = ".pdf" if kind in ("pdf", "print") else "." + kind
        if path.suffix.lower() != extension or not path.is_file():
            raise ValueError(f"Expected an existing {extension} file for {kind}: {path}")
        artifacts[kind] = path
    if not artifacts:
        raise ValueError("Supply at least one exact artifact")
    ace_reports = {}
    for value in args.ace_report or []:
        if "=" not in value:
            raise ValueError("--ace-report syntax is KIND=REPORT_ROOT")
        kind, report_root = value.split("=", 1)
        if kind != "epub" or kind in ace_reports or not Path(report_root).exists():
            raise ValueError(f"Invalid or duplicate exact Ace report source: {kind}")
        ace_reports[kind] = Path(report_root)
    sys.path.insert(0, str(ROOT / "scripts"))
    from clube_qa import build_report
    report = build_report(args.book_json, artifacts, args.evidence, args.qa_dir, ace_reports)
    report["quality_control_config_sha256"] = sha256(CONFIG)
    target = Path(args.json_out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"structural_status": report["structural_status"],
                      "editorial_complete": report["editorial_complete"],
                      "RTP_READY": report["RTP_READY"], "report": str(target)}, ensure_ascii=False))
    return 1 if report["structural_status"] == "FAIL" else 0


def main() -> int:
    args = parser().parse_args()
    config = load_config()
    commands = config["commands"]
    if args.command == "check":
        for rel in [commands["skill_check"], *commands["test_suite"]]:
            code = invoke(rel, [])
            if code:
                return code
        print("CLUBE SKILL CHECK PASS")
        return 0
    if args.command == "build":
        validate_language(config, args.book_json)
        forwarded = [args.book_json, "--out-dir", args.out_dir, "--formats", *args.formats]
        if args.print_interior:
            forwarded.append("--print-interior")
        if args.evidence:
            forwarded.extend(["--evidence", args.evidence])
        return invoke(commands["build"], forwarded)
    if args.command == "qa":
        return run_qa(config, args)

    scope = config["scope"]
    title = Path(args.title_dir).resolve(strict=True)
    if title.parent.name != scope["platform"]:
        raise ValueError("Book folder must be directly under Clube de Autores, without a language subfolder")
    master = json.loads((title / "MASTER.json").read_text(encoding="utf-8-sig"))
    identity = master.get("identity", {})
    if identity.get("platform") != scope["platform"] or identity.get("language", "").casefold() != scope["language"].casefold():
        raise ValueError("Delivery master is outside this skill's platform/language scope")
    role_map = scope["role_extensions"]
    seen = set()
    seen_paths = set()
    for product in master.get("products", []):
        role, rel = product.get("role"), product.get("path", "")
        if role not in role_map or Path(rel).suffix.lower() not in role_map[role]:
            raise ValueError(f"Undeclared or wrong-format product: {role} {rel}")
        seen.add(role)
        if rel in seen_paths:
            raise ValueError(f"Two product roles cannot point to the same canonical file: {rel}")
        seen_paths.add(rel)
    missing = set(scope["required_product_roles"]) - seen
    if missing:
        raise ValueError("Missing required product roles: " + ", ".join(sorted(missing)))
    forwarded = ["--title-dir", str(title)]
    code = invoke(commands["delivery_validation"], forwarded)
    if code:
        return code
    print("Canonical title folder validated; no delivery archive created")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Clube control error: {exc}", file=sys.stderr)
        raise SystemExit(2)
