import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import edition_label  # noqa: E402
from docx_notes import _empty_part, _next_note_id, W_NS  # noqa: E402
from run_epubcheck import run_epubcheck  # noqa: E402


class LocalizedEditionTests(unittest.TestCase):
    def test_english_default_is_retained(self):
        self.assertEqual(edition_label({"language": "en-US"}), "1st Edition")

    def test_explicit_portuguese_label_is_preserved(self):
        self.assertEqual(edition_label({"language": "pt-BR", "edition": "1º EDIÇÃO"}), "1º EDIÇÃO")

    def test_missing_non_english_label_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "non-English"):
            edition_label({"language": "pt-BR"})

    def test_docx_note_ids_start_at_one_after_ooxml_special_notes(self):
        root = _empty_part("endnote")
        special = [(n.get(f"{{{W_NS}}}id"), n.get(f"{{{W_NS}}}type")) for n in root]
        self.assertEqual(special, [("-1", "separator"), ("0", "continuationSeparator")])
        self.assertEqual(_next_note_id(root, "endnote"), 1)


class ExplicitJavaRunnerTests(unittest.TestCase):
    def test_epubcheck_runs_with_explicit_portable_java_when_path_is_sanitized(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            java = root / "portable" / "bin" / "java.exe"
            jar = root / "epubcheck.jar"
            epub = root / "candidate.epub"
            for path in (java, jar, epub):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"test")
            completed = subprocess.CompletedProcess([], 0, "EPUBCheck v5.4.0", "")
            with patch.dict(os.environ, {"EPUBCHECK_JAVA": str(java), "EPUBCHECK_JAR": str(jar)}):
                with patch("run_epubcheck.shutil.which", return_value=None):
                    with patch("run_epubcheck.subprocess.run", return_value=completed) as run:
                        result = run_epubcheck(epub)
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["version"], "5.4.0")
            self.assertEqual(result["command"], [str(java.resolve()), "-jar", str(jar.resolve()), str(epub.resolve())])
            self.assertGreaterEqual(run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
