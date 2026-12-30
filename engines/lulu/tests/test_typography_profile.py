import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from docx import Document
from docx.shared import Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_typography_profile import validate  # noqa: E402


class TypographyProfileTests(unittest.TestCase):
    def create_artifacts(self, root: Path, *, table_size="1em"):
        docx = root / "book.docx"
        doc = Document()
        for style, size in (("Normal", 11), ("Heading 1", 24), ("Heading 2", 16), ("Heading 3", 13), ("Caption", 9)):
            doc.styles[style].font.size = Pt(size)
        code = doc.styles.add_style("Code Block", 1)
        code.font.size = Pt(9)
        foot = doc.styles.add_style("Footnote Text", 1)
        foot.font.size = Pt(9)
        end = doc.styles.add_style("Endnote Text", 1)
        end.font.size = Pt(9)
        doc.save(docx)

        epub = root / "book.epub"
        css = f"""body {{ line-height: 1.5; }}
h1 {{ font-size: 2.2em; }}
h2 {{ font-size: 1.45em; }}
h3 {{ font-size: 1.18em; }}
table {{ font-size: {table_size}; }}
"""
        with zipfile.ZipFile(epub, "w") as zf:
            zf.writestr("EPUB/styles/book.css", css)
        return docx, epub

    def test_common_profile_passes_without_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docx, epub = self.create_artifacts(root)
            config = ROOT / "config" / "editorial_defaults.json"
            result = validate(docx, epub, config)
            self.assertEqual(result["status"], "PASS", result["errors"])
            self.assertNotIn("pdf_digital_body_mode_pt", result["observed"])

    def test_reduced_mobile_table_text_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docx, epub = self.create_artifacts(root, table_size="0.86em")
            result = validate(docx, epub, ROOT / "config" / "editorial_defaults.json")
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any("table text is reduced" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
