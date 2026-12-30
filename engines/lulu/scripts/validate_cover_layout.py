#!/usr/bin/env python3
"""Validate target-specific cover geometry and render-bound visual approval.

This tool checks declared text against measured font metrics and safe areas. It
does not inspect the pixels for spelling or design quality; each render still
requires a human visual review tied to its SHA-256.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageFont


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve(base: Path, value: str) -> Path:
    path = Path(value)
    return path.resolve() if path.is_absolute() else (base / path).resolve()


def validate(layout_path: Path) -> dict[str, Any]:
    layout_path = layout_path.resolve()
    base = layout_path.parent
    data = json.loads(layout_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    source_errors: list[str] = []
    review_required: list[str] = []
    checked: list[dict[str, Any]] = []

    source = data.get("source", {})
    if source.get("text_layers_editable") is not True:
        source_errors.append("Source must preserve editable text/vector layers.")
    if source.get("lossless_master") is not True:
        source_errors.append("Source master must be lossless or reproducibly layered.")
    source_path = source.get("file")
    if not source_path:
        source_errors.append("Source file is required.")
    else:
        resolved_source = _resolve(base, source_path)
        if not resolved_source.is_file():
            source_errors.append(f"Source file missing: {source_path}")
        elif source.get("sha256") != sha256(resolved_source):
            source_errors.append("Source file SHA-256 does not match the layout record.")
    errors.extend(source_errors)

    targets = data.get("targets")
    if not isinstance(targets, list) or not targets:
        errors.append("At least one target canvas is required.")
        targets = []

    seen_ids: set[str] = set()
    for target in targets:
        target_id = str(target.get("id", ""))
        if not target_id or target_id in seen_ids:
            errors.append(f"Missing or duplicate target id: {target_id!r}")
            continue
        seen_ids.add(target_id)
        target_errors: list[str] = []
        canvas = target.get("canvas_px", {})
        width, height = canvas.get("width"), canvas.get("height")
        if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
            target_errors.append("Canvas width and height must be positive pixel integers.")
            width = height = 0

        render_value = target.get("rendered_file")
        render_path = _resolve(base, render_value) if render_value else None
        render_hash = None
        if not render_path or not render_path.is_file():
            target_errors.append("Rendered target image is missing.")
        else:
            try:
                with Image.open(render_path) as image:
                    if image.size != (width, height):
                        target_errors.append(
                            f"Rendered image is {image.width}x{image.height}; expected {width}x{height}."
                        )
                    if image.mode not in {"RGB", "RGBA"}:
                        target_errors.append(f"Rendered image mode must be RGB/RGBA; found {image.mode}.")
            except Exception as exc:
                target_errors.append(f"Rendered image cannot be read: {exc}")
            if render_path.is_file():
                render_hash = sha256(render_path)

        safe_regions = target.get("safe_regions", {})
        if not isinstance(safe_regions, dict) or not safe_regions:
            target_errors.append("At least one named safe region is required.")
            safe_regions = {}
        for region_id, rect in safe_regions.items():
            try:
                x0, y0, x1, y1 = (rect[k] for k in ("left", "top", "right", "bottom"))
                if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
                    target_errors.append(f"Safe region {region_id!r} falls outside the target canvas.")
            except (KeyError, TypeError):
                target_errors.append(f"Safe region {region_id!r} must define left/top/right/bottom.")

        text_blocks = target.get("text_blocks", [])
        present_roles = {block.get("role") for block in text_blocks}
        for role in data.get("required_roles", ["title"]):
            if role not in present_roles:
                target_errors.append(f"Required text role is missing: {role}")

        for block in text_blocks:
            block_id = block.get("id", "<unnamed>")
            region_id = block.get("safe_region")
            if region_id not in safe_regions:
                target_errors.append(f"Text block {block_id!r} names an unknown safe region.")
                continue
            box = block.get("box_px", {})
            try:
                x, y, box_w, box_h = (box[k] for k in ("x", "y", "width", "height"))
                font_size = block["font_size_px"]
                min_size = block["min_font_size_px"]
                tracking = float(block.get("tracking_px", 0))
                line_gap = float(block.get("line_spacing_px", 0))
                align = block.get("align", "left")
                lines = block["text"].split("\n")
                if not lines or any(not line for line in lines):
                    raise ValueError("text lines must be non-empty")
                if font_size < min_size or min_size <= 0:
                    target_errors.append(f"Text block {block_id!r} is below its minimum font size.")
                if min(x, y, box_w, box_h) < 0 or box_w == 0 or box_h == 0:
                    raise ValueError("text box needs non-negative origin and positive size")
                if align not in {"left", "center", "right"}:
                    raise ValueError("align must be left, center, or right")
                font_path = _resolve(base, block["font_file"])
                font = ImageFont.truetype(str(font_path), font_size)
                region = safe_regions[region_id]
                ascent, descent = font.getmetrics()
                line_height = ascent + descent
                for index, line in enumerate(lines):
                    measured = sum(font.getlength(char) for char in line) + tracking * max(0, len(line) - 1)
                    glyph_box = font.getbbox(line)
                    actual_w = max(measured, glyph_box[2] - glyph_box[0])
                    if actual_w > box_w:
                        target_errors.append(
                            f"Text block {block_id!r} line {index + 1} is {actual_w:.1f}px wide; box is {box_w}px."
                        )
                    if align == "left":
                        text_x = x
                    elif align == "center":
                        text_x = x + (box_w - actual_w) / 2
                    else:
                        text_x = x + box_w - actual_w
                    glyph_top = y + index * (line_height + line_gap) + glyph_box[1]
                    glyph_bottom = y + index * (line_height + line_gap) + glyph_box[3]
                    if text_x < region["left"] or text_x + actual_w > region["right"]:
                        target_errors.append(f"Text block {block_id!r} line {index + 1} exceeds safe-area width.")
                    if glyph_top < region["top"] or glyph_bottom > region["bottom"]:
                        target_errors.append(f"Text block {block_id!r} line {index + 1} exceeds safe-area height.")
                if len(lines) * line_height + max(0, len(lines) - 1) * line_gap > box_h:
                    target_errors.append(f"Text block {block_id!r} exceeds its declared text-box height.")
            except (KeyError, TypeError, ValueError, OSError) as exc:
                target_errors.append(f"Text block {block_id!r} cannot be measured: {exc}")

        review = target.get("visual_review", {})
        if review.get("status") != "APPROVED":
            review_required.append(target_id)
        elif not review.get("reviewer") or not review.get("reviewed_at") or review.get("render_sha256") != render_hash:
            target_errors.append("Visual approval is missing reviewer/date or does not match the rendered-image hash.")

        if target_errors:
            errors.extend(f"{target_id}: {message}" for message in target_errors)
        checked.append({"id": target_id, "canvas_px": [width, height], "render_sha256": render_hash,
                        "geometry_status": "FAIL" if target_errors else "PASS",
                        "visual_review": "REQUIRED" if target_id in review_required else review.get("status")})

    required_targets = data.get("required_target_ids")
    if not isinstance(required_targets, list) or not required_targets:
        errors.append("Declare every output canvas in a non-empty required_target_ids list.")
    else:
        for target_id in required_targets:
            if target_id not in seen_ids:
                errors.append(f"Required output target is missing: {target_id}")

    if errors:
        status = "FAIL"
    elif review_required:
        status = "REQUIRED_VISUAL_REVIEW"
    else:
        status = "PASS"
    return {"status": status, "source_status": "FAIL" if source_errors else "PASS",
            "targets": checked, "review_required": review_required, "errors": errors}


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: validate_cover_layout.py cover-layout.json")
    try:
        result = validate(Path(sys.argv[1]))
    except Exception as exc:
        result = {"status": "FAIL", "errors": [str(exc)], "targets": []}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result["status"] == "FAIL":
        raise SystemExit(1)
    if result["status"] == "REQUIRED_VISUAL_REVIEW":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
