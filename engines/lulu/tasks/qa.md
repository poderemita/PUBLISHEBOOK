> Scope: DOCX and EPUB for both eBook channels only. Follow [publication channels](../references/publication-channels.md). PDF/print products and proof/barcode gates do not apply.

# Release QA — Lulu standard v1.7.1

## Canonical source/version gate

- [ ] Latest complete skill was selected by highest semantic version; modification timestamp was used only to resolve duplicates of the same version.
- [ ] No older skill copy was used as production authority.
- [ ] Current delivery identifies one canonical latest complete ZIP for this title/language/edition.
- [ ] Superseded packages are removed only when deletion is authorized and supported; retained historical copies are clearly labeled and excluded from current production authority.

## Editorial language gate

- [ ] Complete manuscript received contextual copyediting.
- [ ] Declared locale is applied consistently.
- [ ] `scripts/editorial_language_qa.py` returns `PASS` with review attested truthfully.

## Developmental Compression Edit

- [ ] Relevant benchmark is current and supported by reliable sources when research is available.
- [ ] Sales/bestseller status is not inferred from transient marketplace rank.
- [ ] Benchmark is used for structural comparison, not prose imitation.
- [ ] Central thesis and primary frameworks are explicitly locked before cuts.
- [ ] No fixed reduction percentage is imposed.
- [ ] Every material cut is justified by redundancy, stronger causality, framework consolidation, or higher-leverage examples.
- [ ] Material caveats and boundary conditions remain intact.
- [ ] Named frameworks retain enough mechanism to remain useful.
- [ ] Edited chapters were contextually reread after compression.
- [ ] Orphaned introductions and broken list transitions were checked.
- [ ] Process/meta language was removed unless genuinely part of the subject.
- [ ] Before/after DCE audit is available; reduction is reported as an outcome, not a target.

## Semantic preflight

- [ ] `book.json` validates against schema.
- [ ] Required metadata exists.
- [ ] `1st Edition` is used only as the English default; non-English edition labels are explicitly localized and synchronized from metadata.
- [ ] Series/volume metadata is synchronized.
- [ ] No duplicate IDs or broken xrefs/note refs.
- [ ] Assets exist and informative images have alt text.
- [ ] Accessibility metadata is truthful and sufficiently complete.
- [ ] Tables, links, and heading hierarchy are structurally valid.

## Explicit final-validation activation

- [ ] ISBN reconciliation activated only after the user explicitly supplied `distribution.identifier_source_file`.
- [ ] User-supplied Ace result, when used, is associated with the exact EPUB candidate and its hash in the current validation record.
- [ ] `-lulu-RTP.zip` is used only when all applicable final gates PASS.
- [ ] EPUBCheck receives a callable Java runtime (explicit `--java`, `EPUBCHECK_JAVA`, `JAVA_HOME`, or `PATH`) and its report records the exact EPUB hash.

## Lulu edition/release state

- [ ] Lulu is the publication/distribution profile.
- [ ] Release stage is known (`draft`, `pre_isbn`, `final`).
- [ ] Publication format is explicit (`epub`, `pdf_ebook`, `paperback`, or `hardcover`).
- [ ] ISBN strategy belongs to this exact edition/format.
- [ ] Format-specific ISBN has not been reused across EPUB/paperback/hardcover, another language, or a materially different edition.
- [ ] Global Distribution language/channel compatibility has been checked.

## Universal EPUB gate

- [ ] EPUB 3.3 package is structurally valid.
- [ ] `mimetype` is first and uncompressed.
- [ ] Package, manifest, spine, `nav.xhtml`, and NCX resolve.
- [ ] Internal links, notes, xrefs, and images resolve.
- [ ] No fake physical page numbering is used in the reflowable edition.
- [ ] Reading-experience QA passes at phone/tablet/desktop widths.
- [ ] `scripts/accessibility_preflight.py` returns zero blocking issues.
- [ ] Official EPUBCheck is reported honestly as PASS/FAIL/NOT_AVAILABLE.
- [ ] Final Lulu release requires EPUBCheck PASS on the exact candidate.

## DAISY Ace final confirmation gate

- [ ] If Ace has been run, it was run on the exact release candidate. If not yet run, status is recorded as pending final accessibility confirmation without blocking editorial delivery.
- [ ] Report-level `earl:result / earl:outcome` is `pass`.
- [ ] `epub:type="toc"` navigation has `role="doc-toc"` and an accessible name.
- [ ] `epub:type="landmarks"` navigation has a unique accessible name and no fabricated `doc-landmarks` role.
- [ ] Structural semantics have matching DPUB-ARIA roles where emitted.
- [ ] Footnotes use `doc-footnote`; noterefs use `doc-noteref` where appropriate.
- [ ] No empty `<th>` remains.
- [ ] No serious/critical Ace issue remains unresolved.
- [ ] No false certification metadata was added.

## Lulu eBook cover gate

- [ ] Source/master cover is 1600×2560 RGB or the current project-approved canonical master.
- [ ] Editable/layered lossless source and its hash are recorded; flattened-only artwork has not been treated as a responsive source.
- [ ] Every output canvas has its own layout and rendered asset; text size, line breaks, tracking, spacing, and position were fitted to that exact canvas.
- [ ] `scripts/validate_cover_layout.py` confirms measured text bounds fit the declared safe regions and remain above minimum sizes.
- [ ] Human review checked actual visible title, subtitle, author, edition, tagline, back copy, right edge, and all safe regions against the spec; approval is tied to the exact render hash.
- [ ] Missing, rejected, or stale render-hash review leaves cover status `REQUIRED`/`FAIL`; geometry PASS alone is never overall approval.
- [ ] Global Distribution EPUB derivative is 612×792 RGB JPG/PNG.
- [ ] Lulu Bookstore/direct ebook cover follows the current uploader range rather than the Global Distribution-only dimensions.
- [ ] Internal EPUB cover is 1000×1600 RGB JPG.
- [ ] No flattened text master was resized, stretched, padded with edge-smears, or cropped as a substitute for per-canvas composition.
- [ ] Source artwork has no guessed ISBN, guessed barcode, price, retailer logo, QR code, ranking claim, or publication year unless explicitly approved.
- [ ] EPUB cover contains no visual ISBN barcode.
- [ ] Title/subtitle/author/edition/volume match metadata exactly.
- [ ] Live Lulu uploader requirements were revalidated before final upload.

## Editorial lock + evidence gate

- [ ] Mature manuscript is locked against broad discretionary rewriting.
- [ ] Post-lock changes are limited to factual correction, material ambiguity/contradiction, unsupported claims, or evidence-led contextual improvement.
- [ ] Material notes/sources were checked for authority, relevance, publication/update date, and current applicability.
- [ ] Time-sensitive market/platform claims use current evidence where available; durable principles may use older authoritative sources when still appropriate.
- [ ] No citations were added merely to inflate source count.
- [ ] Pending ISBN/Ace/validator availability did not lower the editorial-quality score by itself.

## Lulu metadata/release gate

- [ ] Real ISBN is assigned before actual Global Distribution submission when required; absence does not block full pre-ISBN delivery or editorial evaluation.
- [ ] If using `lulu_free`, ISBN came from Lulu and was not invented.
- [ ] ISBN appears in required publication metadata/copyright content after assignment.
- [ ] Retail description contains no advertising links.
- [ ] Ebook contains no disallowed bookseller sales links.
- [ ] Accessibility declaration is selected truthfully.
- [ ] Exact title/subtitle/author/edition/series/volume/ISBN matching has been manually confirmed.
- [ ] Post-ISBN rebuild and revalidation were completed when identifier fields changed.


## DOCX Kindle gate

- [ ] Heading styles are semantic.
- [ ] Notes, tables, images, and links render correctly.
- [ ] No print-only headers/footers/page-number dependencies.
- [ ] No floating text boxes with essential content.
- [ ] All rendered pages were visually inspected.


## Typography and reading review

Check readable semantic DOCX styles and relative/reflowable EPUB text, headings, tables and notes. No PDF reference file or print typography gate is required.

## Artifact Consistency Gate

- [ ] README/version/manifest refer to the current candidate/version only.
- [ ] QA reports belong to the exact current EPUB candidate.
- [ ] Hashes match delivered files.
- [ ] No superseded cover or EPUB filename is presented as current.
- [ ] No historical FAIL report is represented as current PASS.
- [ ] Final release status is internally consistent across all artifacts.

## QA status semantics

- `PASS`: check ran and succeeded.
- `FAIL`: check ran and failed.
- `NOT_AVAILABLE`: external checker/runtime unavailable.
- `REQUIRED`: human/platform-dependent work remains.

A structural `PASS` is not equivalent to Lulu release-ready. A complete editorial package may still be delivered with Lulu-only items pending. `RTP_READY` requires final Lulu release status `PASS` on the exact candidate.
