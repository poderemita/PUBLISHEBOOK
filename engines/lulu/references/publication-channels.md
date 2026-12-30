# EN-US eBook delivery profile

User-selected scope: DOCX and EPUB only. Channels: Lulu Bookstore and Global Distribution. No PDF or print products in final delivery. Reviewed against Lulu Help on 2026-10-18.

| Channel | Interior upload | Cover | Additional gates |
|---|---|---|---|
| Bookstore | EPUB, or DOCX as an alternative Lulu conversion input | Independently composed RGB JPG/PNG under current uploader limits; current documented range 625x1000 to 10000x10000 px, <=5 MB | Review project metadata and platform preview |
| Global Distribution | English EPUB; a well-formatted DOCX can be converted by Lulu | Flat 2D RGB JPG/PNG, 612x792 px, 72-300 ppi | EPUB ISBN, title/copyright metadata consistency, EPUBCheck v5, Lulu/retailer review; first-submission review fee currently USD/EUR/GBP 4.99, confirmed at checkout |

DOCX is editable source and an optional converter input, not a separately distributed DOCX retail eBook. If Lulu converts it, download and validate the converted EPUB and inspect the Lulu preview. Do not call source-DOCX checks proof of the converter's output.


## One project with both goals

Lulu permits selecting Bookstore and Global Distribution together in one eBook project. That project has one interior and one uploaded cover; Lulu displays that cover in its bookstore and the selected retailers. Use the single canonical Global Distribution EPUB for either channel and the appropriate cover for the selected project profile. The larger Bookstore cover in the delivery is an alternative for a Bookstore-only upload profile, not a second cover to upload simultaneously or a promise that one project displays different covers per storefront. Never create a second channel EPUB copy.

## Final title tree

```text
Lulu/EN-US/<Title>/
  MASTER.json
  READ-ME.txt
  Digital/Bookstore/<Title>-Cover-Bookstore.jpg
  Digital/Global Distribution/<Title>.epub, <Title>-Cover-Global-Distribution.jpg
  Editable/<existing canonical DOCX filename>.docx
  Fontes aprovadas/<semantic manuscript, approved art, digital layouts and required assets>
Lulu/EN-US/<existing canonical archive filename>.zip
```

The Global Distribution EPUB is canonical and also serves Bookstore; there is no Bookstore copy. Keep the existing canonical EPUB filename. Remove retired replicas only after updating all MASTER paths, file inventories, archive entries and dependent instructions. Do not create Raw Formats, Data QA, PDF, Print or ISBN Barcode delivery folders. QA stays outside the final title tree. Preserve unique retired source/template records outside final delivery; remove generated retired products only after dependency and exact-path checks. Never treat artistic approval as publication or platform certification.

## Readiness

Bind validators to exact final EPUB bytes, identities and report hashes. A changed EPUB requires renewed EPUBCheck and Ace evidence. DOCX review covers semantic styles, metadata, notes, tables, links and relevant rendering. Titles/subtitles/authors/edition/year and approved art must agree across source, covers and eBooks. Never invent an ISBN; ISBN pending blocks Global Distribution submission, not local delivery. Record readiness separately for each channel. Physical proof, print ISBN, print barcode, paper, binding and spine gates are not applicable in this profile.

## Current primary references

- [Mandatory eBook distribution requirements](https://help.lulu.com/en/support/solutions/articles/64000255463-mandatory-ebook-distribution-requirements): English EPUB, cover dimensions, metadata and review fee.
- [Publishing an eBook for Global Distribution](https://help.lulu.com/en/support/solutions/articles/64000255592-publishing-an-ebook-for-global-distribution): EPUB/DOCX conversion workflow and submission.
- [Lulu basics FAQ](https://help.lulu.com/en/support/solutions/articles/64000255302-lulu-the-basics): physical proof requirements relate to print retail distribution, which is outside this profile.
- [Global Distribution basics](https://help.lulu.com/en/support/solutions/articles/64000255456): applicable distribution eligibility and review stages.

Use the current uploader for channel-specific limits. Lulu's eBook page contains inconsistent image-count language (5.6 million pixels and a later 2 million reference); retain the conservative existing 2 million internal-image profile and record the inconsistency rather than claiming the FAQ is unambiguous.


## DOCX profiles

An editable DOCX remains the canonical source. When intended as Lulu converter input, run `docx_conversion_qa.audit(path, "lulu_conversion")`: Heading 1–3 only, consecutive levels, no unsupported text boxes, charts, math or embedded objects. Manual TOC styles/fields require review. The editable profile reports conversion restrictions without rejecting the editable source. Do not silently rasterize meaningful content or remove the direct EPUB contents page. If conversion is used, download, inspect and validate its new EPUB bytes separately.

## Conflicting platform guidance

Read `config/platform-rule-provenance.json` before changing profiles. The general creation guide specifies at least 625×1000 px; the mandatory distribution page specifies 612×792 px. They do not fully resolve the conflict for a combined-goal project. Treat these as configured channel profiles and require real uploader/preview confirmation. Do not claim guaranteed acceptance from local dimensions alone.

The internal-image ceiling of 2 million pixels is a conservative house policy informed by inconsistent Lulu guidance mentioning both 2 and 5.6 million. File-size guidance also differs: below 50 MB is recommended, above 100 MB has a general retailer warning, and above 500 MB is the distribution page's rejection-risk threshold. Preserve those distinctions. Ace is an automated check; the accessibility declaration also requires human review.

Optional reflow runtime: Python Playwright, or Node Playwright using `LULU_NODE`, `NODE_PATH` and `LULU_BROWSER_EXECUTABLE` when required by the host. A runtime/browser failure is NOT_AVAILABLE. Store runtime locations in project technical configuration, never hardcode a user machine into the installed skill.
