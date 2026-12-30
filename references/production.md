# Production workflow

Use the dedicated Windows Python at %USERPROFILE%\.codex\venvs\publishebook\Scripts\python.exe when available. Else install root requirements.txt in an isolated environment with Python 3.11+ and Chrome for PDF rendering. PUBLISHEBOOK_BROWSER may select an installed Playwright channel such as msedge. EPUBCheck, DAISY Ace, LibreOffice and a PDF/X preflight tool are independent dependencies. Never install scripts inside a title folder.

## Entry point

Copy templates/project.json and templates/book.md to a project outside the skill. Work on the copy. Paths inside the JSON must be relative to that project. Run these commands from the skill root with actual project paths and separate empty destinations.

```text
python scripts/publishebook.py plan PROJECT/project.json
python scripts/publishebook.py build PROJECT/project.json --stage PROJECT/stage
python scripts/publishebook.py validate PROJECT/project.json --stage PROJECT/stage
python scripts/publishebook.py audit PROJECT/project.json --stage PROJECT/stage --out PROJECT/qa
python scripts/publishebook.py deliver PROJECT/project.json --stage PROJECT/stage --out PROJECT/handoff --evidence PROJECT/qa/audit.json
python scripts/publishebook.py check
```

- **plan** reads schemas/project.json and config/workflow.json. Use task edit, chapter, research, write, proof, cover, audit, produce, or full. Set medium digital, print, or both. Select local, lulu, or clube independently of language. For lulu choose store or retail. Set language and report_language separately. Machine keys remain stable in English. Write the narrative handoff in the selected report language.
- **build** produces only named products. Use EPUB (epub), editable Word (docx), reading PDF (reading), print PDF (interior), digital JPEG/PNG (front), or print exterior (wrap). Provide source as UTF-8 Markdown with H1 chapters, local PNG/JPEG images with alt text, notes, and YAML title, author, lang, and dir. Set direction explicitly for RTL. Set accessibility_summary in the edition language after checking actual features and limitations. English text-only manuscripts get a limited factual summary by default. For illustrated titles verify alt text, image hazards, reading order, and accessibility metadata independently. The CLI typesets supplied content. Complete research and editing before rendering. Existing structured book.json projects can keep their semantic source and use the compatibility procedures below.
- **validate** inspects files against the exact inputs and candidate hashes. **audit** also writes audit.json and requests external EPUB checks. Inspect per-product results even after a nonzero exit. Code 1 indicates failure, 2 indicates pending inputs or invalid arguments. Never clear an open check by changing its label. For an external candidate without candidate.json, use the same role filenames as a build and record provenance independently. Delivery requires the original build manifest.
- **deliver** copies verified local candidates to a new empty handoff with MASTER.json. Use --evidence with the current audit whenever available. A draft handoff without that option leaves all external checks pending. It grants no approval. Resolve failed products or build a separate requested subset. Keep staging and evidence out of the final folder. Reconcile the prior master and approval history before promotion. Never replace an existing edition with a fresh unapproved master.
- **check** runs legacy regressions, language tests, structured routing cases, and integration tests using temporary data. It never submits a book.

## Inputs and constraints

Use cover for an approved digital front image. Set claims to the project copy of templates/claims.json for nonfiction. Set review to the path of templates/cover-review.json copied into the project. Keep its path stable and complete the hash-bound review after rendering. Supply only assigned ISBN-13 values in isbn.epub and isbn.interior. Verify assignment independently. Include authorized copyright and ISBN text in the manuscript. Never borrow identifiers.

Print dimensions in mm refer to finished width and height. Set margin, optional gutter and symmetric bleed. The renderer provides a text-oriented candidate with mirrored margins, folios, and trim and bleed boxes. It does not extend artwork through bleed, convert RGB into a certified CMYK profile, or guarantee PDF/X. Use specialized layout software for full-page illustration, jackets, inside printing, unusual binding, or complex writing systems. Reinspect the final export.

For an exterior, first close pagination. Set print.paper, binding, pages, template (first page of the actual full-size PDF or 300 ppi image), and print.wrap. The latter needs total width and height plus back, spine, and front widths including outer allowances exactly once. Set wrap_art to the approved flat artwork, excluding guides. Lulu accepts the resulting single PDF exterior for the matching profile. For Clube provide a CMYK JPEG at 300 ppi, correctly profiled. The template check verifies outer dimensions only. Verify real panel positions and fold lines visually. When both whole and split files are requested, export panels from the same editable layout, compare heights and summed widths in pixels, and record the selected uploader route.

## Proof and maintenance

Inspect every PDF page and the DOCX rendered with LibreOffice. Check heading hierarchy, notes, list numbering, widows, orphans, fonts, page boxes, gutters, transparency, linked contents, and image detail. Validate EPUB navigation, keyboard and screen-reader use, zoom, reading order, and reflow. See [accessibility](../engines/clube/references/accessibility.md) and [stage evidence](quality.md). Automated text comparison samples supported blocks only. Review unmatched blocks and excluded tables, equations, footnotes, and images manually.

For legacy semantic projects retain book.json, module schemas, and approved paths. Use the internal adapter engines/lulu/scripts/lulu.py only for compatible en-US digital contracts, and engines/clube/scripts/clube.py for compatible pt-BR contracts. Consult their --help for legacy build and QA arguments. When outside those contracts, map the existing structure to reviewed Markdown and compare it to the original before using the unified route. Never alter a language tag just to pass a legacy check.

Use Lulu/EN-US/<Title>/ for en-US or Lulu/<locale>/<Title>/ otherwise, and Clube de Autores/<Title>/ for Clube. Protect technical sources and evidence under Work Files/<distributor>/Technical/<Title>/. The folder name does not authorize deletion. Preserve current paths and replace validated corrections atomically. Keep only current products and MASTER.json in the title directory, images under Images/, and no ZIP by default.
