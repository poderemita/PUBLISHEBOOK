import sys
import tempfile
import unittest
import zipfile
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_epub import SECTION_ROLE_MAP, section_semantics
from run_ace import ingest_ace_report, run_ace, sha256
from validate_epub import ARIA_ROLE_ALLOWLIST, validate


def minimal_epub(path: Path, role: str = "") -> None:
    container = '''<?xml version="1.0" encoding="UTF-8"?>
<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
  <rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>'''
    opf = '''<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="pub-id">urn:uuid:test</dc:identifier><dc:title>Teste de direitos</dc:title><dc:creator>Autora de teste</dc:creator><dc:language>pt-BR</dc:language></metadata>
  <manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="body" href="body.xhtml" media-type="application/xhtml+xml"/></manifest>
  <spine><itemref idref="nav"/><itemref idref="body"/></spine>
</package>'''
    nav = '''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body><nav epub:type="toc"><ol><li><a href="body.xhtml">Conteúdo</a></li></ol></nav></body></html>'''
    role_on_section = role if role not in {"doc-endnotes-on-list", "doc-endnotes-with-footnote"} else ("doc-endnotes" if role == "doc-endnotes-with-footnote" else "")
    role_attr = f' role="{role_on_section}"' if role_on_section else ""
    if role.startswith("doc-endnotes"):
        semantic = 'epub:type="backmatter endnotes"'
        list_role = ' role="doc-endnotes"' if role == "doc-endnotes-on-list" else ""
        item_role = ' role="doc-footnote"' if role == "doc-endnotes-with-footnote" else ""
        content = f'<ol{list_role}><li{item_role}><p>Nota final.</p></li></ol>'
    else:
        semantic = 'epub:type="copyright-page"'
        content = ""
    body = f'''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body><section {semantic}{role_attr}><h1>Direitos</h1><p>Informação editorial.</p>{content}</section></body></html>'''
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container)
        zf.writestr("EPUB/package.opf", opf)
        zf.writestr("EPUB/nav.xhtml", nav)
        zf.writestr("EPUB/body.xhtml", body)


class EpubAccessibilityTests(unittest.TestCase):
    def test_copyright_page_uses_epub_semantic_without_aria_role(self):
        self.assertEqual(section_semantics({"role": "copyright"}, "frontmatter"), ("copyright-page", None))
        self.assertNotEqual(SECTION_ROLE_MAP["copyright"][1], "doc-copyright")

    def test_renderer_roles_stay_inside_reviewed_allowlist(self):
        emitted = {role for _semantic, role in SECTION_ROLE_MAP.values() if role}
        self.assertLessEqual(emitted, ARIA_ROLE_ALLOWLIST)
        self.assertNotIn("doc-copyright", ARIA_ROLE_ALLOWLIST)

    def test_doc_endnotes_is_a_defined_dpub_aria_role(self):
        self.assertIn("doc-endnotes", ARIA_ROLE_ALLOWLIST)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "endnotes.epub"
            minimal_epub(path, "doc-endnotes")
            errors, _warnings = validate(str(path))
        self.assertFalse(any("ARIA role" in error or "doc-endnotes" in error for error in errors))

    def test_doc_endnotes_must_wrap_a_list(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "endnotes-on-list.epub"
            minimal_epub(path, "doc-endnotes-on-list")
            errors, _warnings = validate(str(path))
        self.assertTrue(any("doc-endnotes must wrap a list" in error for error in errors))

    def test_doc_footnote_is_not_repeated_inside_endnotes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "endnotes-footnote.epub"
            minimal_epub(path, "doc-endnotes-with-footnote")
            errors, _warnings = validate(str(path))
        self.assertTrue(any("doc-footnote must not be used inside doc-endnotes" in error for error in errors))

    def test_structural_validator_rejects_unapproved_aria_role(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid-role.epub"
            minimal_epub(path, "doc-copyright")
            errors, _warnings = validate(str(path))
        self.assertTrue(any("Unapproved or invalid ARIA role" in error and "doc-copyright" in error for error in errors))

    def test_copyright_page_without_role_passes_role_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "copyright-page.epub"
            minimal_epub(path)
            errors, _warnings = validate(str(path))
        self.assertFalse(any("ARIA role" in error for error in errors))

    def test_ace_run_is_hash_bound_and_raw_report_is_retained(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            epub = root / "candidate.epub"
            report_dir = root / "technical-qa" / "ace-run"
            minimal_epub(epub)

            def fake_ace(command, text, capture_output, **kwargs):
                if "--version" in command:
                    return __import__("subprocess").CompletedProcess(command, 0, "Ace 1.4.6", "")
                output_dir = Path(command[command.index("-o") + 1])
                report = {
                    "earl:result": {"earl:outcome": "pass"},
                    "earl:testSubject": {"metadata": {
                        "dc:identifier": "urn:uuid:test", "dc:title": ["Teste de direitos"],
                        "dc:creator": "Autora de teste", "dc:language": "pt-BR",
                    }},
                    "assertions": [],
                }
                (output_dir / "report.json").write_text(json.dumps(report), encoding="utf-8")
                return __import__("subprocess").CompletedProcess(command, 0, "", "")

            with patch("run_ace.shutil.which", return_value="ace"), patch("run_ace.subprocess.run", side_effect=fake_ace):
                result = run_ace(epub, report_dir)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["sha256"], sha256(epub))
            self.assertTrue((report_dir / "report.json").is_file())
            imported = ingest_ace_report(report_dir, epub)
            self.assertEqual(imported["status"], "PASS")
            raw_report = report_dir / "report.json"
            raw_original = raw_report.read_bytes()
            raw_report.write_bytes(raw_original + b" ")
            tampered = ingest_ace_report(report_dir, epub)
            self.assertEqual(tampered["status"], "UNVERIFIED")
            raw_report.write_bytes(raw_original)
            report_only = root / "report-only"
            report_only.mkdir()
            (report_only / "report.json").write_bytes((report_dir / "report.json").read_bytes())
            unbound = ingest_ace_report(report_only, epub)
            self.assertEqual(unbound["status"], "UNVERIFIED")
            changed = root / "changed.epub"
            changed.write_bytes(epub.read_bytes() + b"changed")
            mismatch = ingest_ace_report(report_dir, changed)
            self.assertEqual(mismatch["status"], "UNVERIFIED")

    def test_legacy_exact_candidate_manifest_with_report_sha256_is_accepted(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            epub = root / "candidate.epub"
            report_dir = root / "ace"
            report_dir.mkdir()
            minimal_epub(epub)
            report_path = report_dir / "report.json"
            report_path.write_text(json.dumps({"earl:result": {"earl:outcome": "pass"}, "assertions": []}), encoding="utf-8")
            manifest = {
                "tool": "DAISY Ace", "epub_sha256": sha256(epub),
                "report_sha256": sha256(report_path), "status": "PASS",
                "overall_earl_outcome": "pass",
            }
            (report_dir / "ace-run.json").write_text(json.dumps(manifest), encoding="utf-8")
            result = ingest_ace_report(report_dir, epub)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["binding_status"], "PASS")
            manifest["report_sha256"] = "0" * 64
            (report_dir / "ace-run.json").write_text(json.dumps(manifest), encoding="utf-8")
            self.assertEqual(ingest_ace_report(report_dir, epub)["status"], "UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
