#!/usr/bin/env python3
"""Retired unsafe raster-only cover resizing entry point.

Use a layered, per-target layout and `validate_cover_layout.py`. This module is
kept by name so an older workflow fails loudly instead of silently repeating
the former crop/pad/edge-smear behavior.
"""
from __future__ import annotations

import sys


def main() -> None:
    print(
        "FAIL: raster-only cover derivatives are disabled. Recompose each exact target canvas from an editable, "
        "lossless layout; run scripts/validate_cover_layout.py and complete hash-bound visual review before export.",
        file=sys.stderr,
    )
    raise SystemExit(2)


if __name__ == "__main__":
    main()
