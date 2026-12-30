import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_cover_layout import validate  # noqa: E402


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def available_test_font():
    candidates = [
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
    ]
    return next((p for p in candidates if p.is_file()), None)


@unittest.skipIf(available_test_font() is None, "No system test font available")
class CoverLayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.font = available_test_font()
        self.source = self.base / "source.png"
        self.render = self.base / "render.png"
        Image.new("RGB", (240, 320), "white").save(self.source)
        Image.new("RGB", (240, 320), "white").save(self.render)
        self.layout = {
            "schema_version": "1.0",
            "required_target_ids": ["front-test"],
            "required_roles": ["title", "subtitle"],
            "source": {"file": "source.png", "sha256": file_hash(self.source),
                       "text_layers_editable": True, "lossless_master": True},
            "targets": [{
                "id": "front-test",
                "rendered_file": "render.png",
                "canvas_px": {"width": 240, "height": 320},
                "safe_regions": {"front": {"left": 20, "top": 20, "right": 220, "bottom": 300}},
                "text_blocks": [
                    {"id": "title", "role": "title", "text": "Test title", "font_file": str(self.font),
                     "font_size_px": 24, "min_font_size_px": 18, "box_px": {"x": 30, "y": 45, "width": 180, "height": 40},
                     "safe_region": "front", "align": "center"},
                    {"id": "subtitle", "role": "subtitle", "text": "Subtitle", "font_file": str(self.font),
                     "font_size_px": 16, "min_font_size_px": 14, "box_px": {"x": 30, "y": 105, "width": 180, "height": 30},
                     "safe_region": "front", "align": "center"},
                ],
                "visual_review": {"status": "REQUIRED"},
            }],
        }
        self.layout_path = self.base / "layout.json"

    def tearDown(self):
        self.temp.cleanup()

    def write_layout(self):
        self.layout_path.write_text(json.dumps(self.layout), encoding="utf-8")

    def test_measured_geometry_passes_but_visual_review_stays_required(self):
        self.write_layout()
        result = validate(self.layout_path)
        self.assertEqual(result["status"], "REQUIRED_VISUAL_REVIEW")
        self.assertEqual(result["targets"][0]["geometry_status"], "PASS")

    def test_overwide_text_fails_safe_layout(self):
        self.layout["targets"][0]["text_blocks"][0]["text"] = "A title that cannot fit in this small measured area"
        self.write_layout()
        result = validate(self.layout_path)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("wide" in error or "safe-area" in error for error in result["errors"]))

    def test_flattened_text_source_fails_closed(self):
        self.layout["source"]["text_layers_editable"] = False
        self.write_layout()
        result = validate(self.layout_path)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("editable" in error for error in result["errors"]))

    def test_approval_must_match_exact_render_hash(self):
        self.layout["targets"][0]["visual_review"] = {
            "status": "APPROVED", "reviewer": "Editorial reviewer", "reviewed_at": "2026-10-02",
            "render_sha256": "0" * 64,
        }
        self.write_layout()
        result = validate(self.layout_path)
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("hash" in error for error in result["errors"]))

    def test_approved_render_passes_only_with_matching_hash(self):
        self.layout["targets"][0]["visual_review"] = {
            "status": "APPROVED", "reviewer": "Editorial reviewer", "reviewed_at": "2026-10-02",
            "render_sha256": file_hash(self.render),
        }
        self.write_layout()
        result = validate(self.layout_path)
        self.assertEqual(result["status"], "PASS")

    def test_legacy_raster_derivative_entrypoint_is_disabled(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "lulu_cover_derivatives.py"), "old.jpg", "out"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("raster-only cover derivatives are disabled", result.stderr)


if __name__ == "__main__":
    unittest.main()
