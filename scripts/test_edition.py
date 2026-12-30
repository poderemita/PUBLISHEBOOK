"""Run with the same Python environment as edition.py."""
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


class EditionTests(unittest.TestCase):
    def build(self, metadata="", args=(), expected="en-US"):
        with tempfile.TemporaryDirectory() as root:
            src = Path(root) / "sample.md"
            out = Path(root) / "out"
            src.write_text(f"---\ntitle: Atlas\nauthor: A\n{metadata}---\n\n# Atlas\n\nAtlas.\n", encoding="utf8")
            result = subprocess.run([sys.executable, str(Path(__file__).with_name("edition.py")),
                                     str(src), str(out), "--formats", "epub", "docx", *args],
                                    capture_output=True, text=True)
            if expected is None:
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(out.exists())
                return
            self.assertEqual(result.returncode, 0, result.stderr)
            with zipfile.ZipFile(out / "sample.epub") as z:
                opf = ET.fromstring(z.read(next(n for n in z.namelist() if n.endswith(".opf"))))
                self.assertEqual(opf.findtext(".//{*}language"), expected)
            with zipfile.ZipFile(out / "sample.docx") as z:
                styles = ET.fromstring(z.read("word/styles.xml"))
                lang = styles.find(".//{*}docDefaults//{*}lang")
                self.assertEqual(lang.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val"), expected)

    def test_default(self):
        self.build()

    def test_explicit(self):
        self.build(args=("--lang", "es-MX"), expected="es-MX")

    def test_preserve(self):
        self.build("lang: pt-BR\n", expected="pt-BR")

    def test_conflict(self):
        self.build("lang: pt-BR\n", ("--lang", "en-US"), None)

    def test_invalid(self):
        self.build(args=("--lang", "invalid_123"), expected=None)


if __name__ == "__main__":
    unittest.main()
