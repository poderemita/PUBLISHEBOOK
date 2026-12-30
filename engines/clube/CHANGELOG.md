# clube-ebooks 1.12.4

2026-11-25: Routes corrections and unresolved requirements by affected product and binds visual review to the current canonical file.

# clube-ebooks 1.12.3

2026-10-31: Align the changelog heading with the current skill metadata. The synchronized source snapshot does not include detailed 1.12.2–1.12.3 release notes, so no functional changes are inferred here.

# clube-ebooks 1.12.1

2026-10-21: Place generated EPUB contents after authorized pre-contents sections, matching the PDF/DOCX order. Do not force a reader note after contents to recto; that blank can change the approved print page count when the author biography moves into front matter. Preserve displaced terminal blank leaves to retain the locked count. Allow MASTER file inventories and semantic sources to reference the technical sibling under Clube de Autores/Technical/<Título>, with project-root path validation.

# clube-ebooks 1.12.0

2026-10-21: PDF builders now place an about_author section before generated contents when it is explicitly part of front_matter, while keeping the same role in back_matter after the main text. Added a regression test and aligned the PT-BR sequence guidance.

# clube-ebooks 1.11.0

2026-10-21: Documented an author-approved pre-text sequence for projects that place “Sobre o autor” before the contents: title page, rights/credits and cataloging space, author bio, other approved front matter, contents, then introduction/chapters. Requires recording the choice in the project master, removing a duplicate back-matter bio, and checking order across all generated formats. Clarified this is a project editorial option, not a universal Clube requirement.
# clube-ebooks 1.10.0

2026-10-20: Replaced the Clube delivery route with a direct `Clube de Autores/<Título>` folder, no language subfolder and no generated delivery ZIP. Added a canonical product layout for reading/print PDFs, EPUB, DOCX and images, with technical QA under `Clube de Autores/Technical/<Título>`. Updated build and delivery validation to avoid archive creation and to preserve stable file paths.

## 1.8.9

Stable canonical paths for all artifact formats; bounded retention; no automatic full snapshots or lock-driven filename variants; dependency-aware cleanup and package regression controls.

# clube-ebooks 1.8.8

2026-10-17: Defined two-release retention for approved editions, one separate active candidate, canonical JSON release/configuration records, and exact cleanup rules.

# clube-ebooks history
# 1.9.0

Added one skill-owned command entrypoint (`scripts/clube.py`) and its workflow/quality configuration (`config/quality-control.json`). The controller coordinates skill checks, PT-BR builds, hash-bound PDF/EPUB/DOCX QA, optional print QA through existing modules, import of exact-candidate Ace evidence, and exact ZIP reconciliation. Corrected the EPUB role allowlist and context checks for the valid DPUB-ARIA `doc-endnotes` role. Clarified that the JSON controls workflow scope while detailed platform specifications remain in their dedicated configuration and official references. The skill check can validate its simple native frontmatter without PyYAML being installed.

The Ace evidence importer accepts both the current `report_files` manifest and the earlier single-report `report_sha256` manifest, but only when the report hash and candidate EPUB hash both match.

