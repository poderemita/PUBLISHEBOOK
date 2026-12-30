# Cover specifications and asset separation

## Canonical digital assets

| Asset | Baseline dimensions | Purpose |
|---|---:|---|
| Retail/design master | 1600 × 2560 | Canonical typography/composition source |
| Global Distribution EPUB | 612 × 792 | Current mandatory Global Distribution EPUB cover derivative |
| Lulu Bookstore/direct ebook | 625×1000 minimum; 10000×10000 maximum | Current uploader range; RGB; ≤5 MB; use live uploader as authority |
| Internal EPUB cover | 1000 × 1600 | EPUB package cover image |

These sizes are separate canvases, not instructions to scale a flattened page image. Each deliverable must be independently composed from an editable/layered source for its exact canvas. Keep visual hierarchy and approved wording consistent, while adapting font size, line breaks, spacing, and placement to each format's safe area. A fit that only works by shrinking below the declared minimum size is not a fit: reflow/recompose the typography and background, or stop and request a corrected source. Never stretch a master, crop text, or smear edge strips to fill a different aspect ratio.

The 1600×2560 image is a source design canvas, not an authority that every derivative can reuse unchanged. A flattened raster containing text is not a sufficient editable source when the target canvas needs different typography. Require separated text/vector layers or an equivalent reproducible layout file and render every target from it. If the only supplied artwork is flattened and already clipped, fail closed; do not present resize, padding, or generative fill as a verified text repair.

For every target canvas, maintain a layout specification with exact pixel dimensions, source/render hashes, named safe regions, expected title/subtitle/author/edition/tagline copy, and each text block's font file, size, minimum size, line spacing, tracking, alignment, and bounding box. Run `scripts/validate_cover_layout.py` against the exact rendered image. It checks the declared geometry and minimum type fit; it cannot prove that the raster contains the declared words or that the composition looks right. Every render therefore also needs a human visual review against the specification, with approval tied to that render's SHA-256. A missing, rejected, or hash-mismatched review keeps cover QA `REQUIRED`/`FAIL` and blocks release approval.

## Barcode rule

- EPUB: no visual barcode.
- PDF eBook: no visual barcode.
EPUB and DOCX covers never contain a visual barcode. No print cover or barcode product is part of this delivery.

## Source-art rules

Do not place publication year, guessed ISBN, guessed barcode, price, retailer logos, QR codes, ranking claims, or platform-generated identifiers in reusable source artwork unless an explicitly locked release step requires them.

For English first editions, default to `1st Edition`. For non-English editions, retain the exact localized edition label from `metadata.edition`; stop if it is missing rather than rendering English copy.

## Typography

Preserve the approved Design Kit typefaces in externally authored covers. The Lulu Cover Tool may be used, but do not substitute typography merely because an exact typeface is unavailable in the tool. Export with correctly embedded fonts and fit the approved design to the exact Lulu project template.

Cover fit is a layout task: adjust position, size, line breaks, tracking, and spacing per canvas while preserving hierarchy and minimum readable sizes. Verify all text bounding boxes inside the declared safe areas, including text near the right edge. A successful export or correct pixel dimensions alone never establishes cover approval.

## Durable digital measurements

Record exact channel pixel dimensions, RGB mode, source/font/layout hashes and visual approval in MASTER.json. Use the approved layered source to compose each canvas. Approval supplied in the conversation is valid authorization; bind it to the unchanged approved files without requesting it again.

## Conflicting official dimensions

The general creation page and mandatory distribution page disagree. Dimensions above are configured channel profiles, not a guarantee of acceptance. See `publication-channels.md` and `config/platform-rule-provenance.json`; keep live uploader/preview confirmation pending until actually reviewed.
