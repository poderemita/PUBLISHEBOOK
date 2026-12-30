---
name: lulu-ebooks
description: Produce EN-US Lulu eBooks as EPUB and editable DOCX, with channel-specific covers and validated Bookstore and Global Distribution deliveries.
metadata:
  version: "3.3.2"
---

# Internal compatibility record for Lulu eBooks

These archived constraints apply only to the en-US digital adapter. Never route a new edition using this record. Follow the PUBLISHEBOOK entry point for print, other languages, and user-facing decisions.

## Technical behavior and project data

This skill is agnostic to book titles, authors and production history. It contains procedures, contracts, validators and anonymized technical examples. Current identity, geometry, author preferences, approvals and pending gates belong in the active project's MASTER.json and source files. Never incorporate produced-book records into the installed skill during ordinary production.


## Editorial and release workflow

This library uses Lulu exclusively for EN-US. Require metadata.language=en-US before production/delivery; route PT-BR books to clube-ebooks without automatically translating them. This is a user convention, not a platform language restriction.

Resolve the manuscript/semantic master, language, edition, audience, approved assets and requested phase. For a localized review, handle that scope directly. For full production, use one book.json semantic master → contextual editing → semantic preflight → format-specific renderings → exact-artifact technical and visual review → complete requested package. Preserve existing author decisions and approved cover artwork. A textual correction does not authorize redesigning a cover.

EPUB stays semantic and reflowable; DOCX stays reflow-friendly. The delivery contains no PDF reading edition or print product. Synchronize content and metadata without forcing pixel-identical layouts. Non-English editions require an explicit localized edition label rather than an invented English default. After EDITORIAL_LOCK, reopen prose only for demonstrated substantive defects; missing research evidence does not authorize arbitrary stylistic churn.

Separate complete editorial delivery from Lulu submission readiness. Missing ISBN, Ace or platform review does not block editing or a complete non-RTP package. NEVER label NOT_AVAILABLE as PASS. Reserve -lulu-RTP.zip and RTP_READY=true for the exact candidate whose applicable gates have evidence. Bind EPUBCheck, Ace and cover checks to candidate hashes. Physical-proof and print-barcode gates do not apply to this eBook-only delivery. Do not claim visual/copyedit review from a mechanical pass.

EPUB ISBN incorporation is input-activated: use the supplied identifier record, not stale metadata. Never embed a visual barcode in an eBook. Run late final validation, including Ace, only when the user authorizes the exact final candidate. Validation updates preserve approved editorial/design decisions unless a real defect is exposed. Redeliver a complete package when a full-package correction is requested.

## Publication scope and delivery channels

This installation follows an explicitly selected eBook-only delivery profile: **DOCX and EPUB**, with eBooks prepared for **Lulu Bookstore and Global Distribution**. Do not generate or include digital PDFs, print interiors, print wraps, spines, back-cover print panels, print templates, print ISBN/barcode files, or physical-proof gates in the final delivery. These are delivery preferences, not statements that Lulu cannot publish those products.

Read [publication channels](references/publication-channels.md) before organizing files or evaluating readiness. Deliver exactly one canonical EPUB, one editable DOCX and the distinct approved cover images required by channel profiles. The same EPUB serves Bookstore and Global Distribution; never copy it into a second channel folder. Keep one canonical DOCX directly in the title folder; it is the editable source and an alternative Lulu-conversion input, never a second simultaneous interior. Keep one cover image per channel when uploader profiles differ.

Honor existing explicit user approval for unchanged approved artifacts; do not request the same approval again. Keep publication, payment, retailer acceptance and Lulu preview as separate external steps. Apply the actual EPUB ISBN requirements and review fee for Global Distribution; absence of paid submission or platform preview does not block a complete local editorial delivery.

## Delivery organization

For complete deliveries, apply [delivery organization](references/delivery-organization.md): `Lulu/EN-US/<Title>/MASTER.json`, one EPUB, one DOCX, one approved cover image per applicable channel, and durable approved sources; No delivery ZIP by default; technical sources stay outside distributor folders. Record the EPUB's shared channel scope, cover dimensions, asset provenance, file hashes and pending gates in the JSON master. Use templates/delivery-master.json, schemas/delivery-master.schema.json and scripts/package_delivery.py. Technical outputs belong in Work Files; previous releases in Previous Versions. Legacy builders/package_release.py generate intermediate candidates and must not duplicate the EPUB. Follow the release-retention and canonical-JSON contract in the delivery reference.

## Read only the relevant resources

- Editing, research, build/release stages and detailed naming: [domain workflow](references/domain-workflow.md).
- Input contract: templates/ and schemas/; scripts/preflight.py before full builds.
- Builds: scripts/build_all.py --help; scripts/build_epub.py and scripts/build_docx.py when only one format is requested.
- Covers: references/cover-specs.md and scripts/validate_cover_layout.py; use product-specific current Lulu requirements.
- Technical QA: scripts/qa_report.py, scripts/validate_typography_profile.py and format-specific tests under tests/.
- Complete editorial delivery: [delivery organization](references/delivery-organization.md), templates/delivery-master.json and scripts/package_delivery.py. scripts/package_release.py builds intermediate candidates, not the final user-facing layout.

### Single control entrypoint

Use `scripts/lulu.py` as this skill's command-line entrypoint. It reads the skill-owned `config/quality-control.json` and routes `check`, `build`, `qa`, and `package` commands to the existing internal modules. Extend the entrypoint and its JSON when this skill gains a new workflow command or its control policy changes. Keep format-specific/platform specifications in their existing specialized configs; the control JSON governs workflow scope, routing and quality policy, not duplicate copies of those specifications. Do not create Python helper files in a book directory or delivery package. Existing scripts under this skill's `scripts/` remain internal implementation modules and are not generated output.

Examples:

- `python scripts/lulu.py check` — verify skill regressions and distribution inventory.
- `python scripts/lulu.py build book.json --out-dir <candidate-dir>` — build EPUB and editable DOCX.
- `python scripts/lulu.py qa book.json --epub <file.epub> --docx <file.docx> --json-out <qa-report.json>` — run integrated exact-file QA.
- `python scripts/lulu.py package --title-dir <title-dir> --zip-name <canonical.zip> --validate-only` — validate a complete delivery without writing its ZIP.
- Omit `--validate-only` only when the user has requested creation/reconciliation of the canonical delivery archive.

## Scope and proportionality

Resolve the requested deliverable from the conversation and supplied files. Ask only for missing information that changes the result. A short answer or localized edit does not require a full project scaffold, report bundle, state machine, or ZIP. Use full domain validation for production assets and complete packages. User choices and existing authorization determine scope; the skill does not authorize publishing, spending, or modifying an external account.

Use the host's available context and memory capabilities under its own rules. This skill has no independent memory store, learning writer, or self-update process. Do not write to the installed skill during normal work. Record task-specific evidence only in the user's chosen project or requested artifact; never claim persistent learning without a host-confirmed operation.

For volatile platform rules, prices, product specifications or factual claims, use current primary evidence and record material gaps. Tool unavailability means NOT_AVAILABLE or pending, never PASS. Prefer the host's available tools; optional integrations do not block an offline planning deliverable.

## Integrated eBook QA and evidence

Run `scripts/qa_report.py book.json --epub <canonical.epub> --docx <editable.docx> --json-out <technical/report.json>` for an integrated check. Supply existing exact-candidate Ace evidence with `--ace-report-file`, or `--run-ace` when authorized. Add `--cover-layout` for each applicable layout. Omitted or unavailable checks stay pending. `build_all.py` uses this same orchestrator for intermediate candidates.

Before final packaging, `package_delivery.py` validates exactly one EPUB shared by both channels, exactly one editable DOCX, one applicable cover per channel, channel cover profiles, metadata and the no-replica contract. Readiness flags require hash-bound evidence under `validation_evidence`; see [release evidence](references/release-evidence.md). A successful mechanical check never replaces human reading, accessibility review or Lulu preview. Record channel readiness separately.

Use `docx_profile=editable` for the editable source and `lulu_conversion` when the DOCX is intended for the Lulu converter. See [publication channels](references/publication-channels.md) for converter restrictions and official-rule conflicts. Preserve the direct-upload EPUB's approved contents page; converter restrictions do not authorize deleting it.


### Local delivery and channel status

For the final handoff, state whether the local EPUB, editable DOCX, and applicable covers are complete, then report the Bookstore and Global Distribution gates individually using [release evidence](references/release-evidence.md). An open channel gate stays pending in that channel. Keep the aggregate readiness flags consistent with the packager's full contract. Validate the title directory with `package --validate-only` for a loose-file delivery and keep the one shared EPUB even if only one channel is ready.

### Editorial propagation across formats

When manuscript content or metadata changes, update its semantic source and the affected title/copyright blocks first. Rebuild the affected EPUB/DOCX from that source, preserve canonical filenames, retain only one shared EPUB, and reconcile the same archive. Run `scripts/editorial_parity.py` (also integrated into QA) to compare section text/order, tables, notes, links, title/subtitle/author, copyright ISBN and the internal EPUB cover against the declared source. Unsupported content stays REVIEW_REQUIRED.

Use only the EPUB ISBN explicitly assigned to that edition. Without an assigned ISBN, retain a non-ISBN publication identifier and omit numeric ISBN declarations from DOCX/EPUB pages; do not borrow another title's ISBN or invent one. Global Distribution readiness stays pending; the complete local delivery remains allowed. Verify the actual ISBN both in OPF and copyright, not just in MASTER.json.

For covers, propagate changed title/subtitle/author/edition/year/volume to the approved editable text/layout source and regenerate only affected channel/internal variants. Preserve the approved art. Check exact renders and record their hashes and metadata snapshot. A raster cover is not automatically rewritten by changing book.json; if its text source is unavailable, record a pending correction rather than asserting synchronization. DOCX uses its textual title page for the conversion workflow; do not insert a raster cover merely to make it visually identical to EPUB.

## Validation and maintenance

Validate the exact deliverable and report what was actually checked. Fix confirmed defects, then rerun the affected checks. A passing structural validator is not proof of factual correctness, editorial quality, physical production quality, or real publication. Use [project-validation](references/project-validation.md) only when the production workflow needs a traceable correction loop. Maintenance/export of this skill is a separate user-requested task: validate DISTRIBUTION.json with scripts/validate_distribution.py and export with scripts/package_skill.py --output <destination.zip> only when requested.

## Release retention and canonical JSON

`book.json` is the semantic content source; `MASTER.json` is the single project/edition registry for technical choices, approvals, release state, hashes, and pending gates. Use its `release_history` object for `current_approved`, `previous_approved`, and `active_candidate`. Only officially approved releases occupy the first two slots. Keep at most the current approved release and its immediately preceding approved release for each title, language, and product. Keep one active candidate separately while work or validation remains open; never describe a candidate as an approved predecessor. When a replacement is approved and its exact package is reconciled, shift the former current release into `previous_approved` and remove older approved releases after dependency checks and an exact deletion allowlist. If no release is approved, leave the approved slots null and retain the one active candidate.

Keep `Work Files` as a short-lived work area, not a permanent archive. Retain only the active candidate and evidence/tools required by an open check. Once checks close and dependencies are verified, delete superseded candidates and generated outputs under an exact allowlist; do not move a large obsolete tree into another folder merely to hide it.

Avoid duplicate JSON sources of truth. Put settings directly in `MASTER.json` when its schema covers them. If a builder requires a separate technical configuration, keep one canonical JSON in `Technical/config/` and record its path, path base, and SHA-256 in `MASTER.json` under `technical_configurations`; do not maintain copied variants in delivery, QA, and working folders. Keep generated QA JSON with the candidate in `Work Files` and summarize only durable decisions/results in the master.

## Stable artifacts across every format

EPUB, DOCX, covers, illustrations, source images and ZIPs follow the same lifecycle: one canonical path for each distinct product, source or channel/specification variant. Correct that file in place; do not append correction labels, dates, counters or status words to create another apparent final. Preserve established names; for a new product choose a title-based name with only the role/specification needed to distinguish real products. Genuinely different channel cover dimensions are distinct products. The same EPUB used by multiple Lulu eBook channels is one product and must appear once in the delivery. Do not create or retain channel EPUB replicas. Exact duplicates and retired exports require dependency/role review before removal.

Register each product's `canonical_path` and the archive's `delivery_contract.archive.canonical_filename` in MASTER.json when establishing the delivery. Change those identities only when the user requests a rename or a genuinely different product. Build and validate in one replaceable staging area per active product, then atomically replace its canonical file. On a file lock, preserve the current file, identify the blocking reader and request closure; never fall back to an alternate delivery filename. Propagate corrections to affected derivatives and the same ZIP path.

Routine correction or packaging must not snapshot the whole project, duplicate ZIP plus extracted tree, or create timestamped history directories. Retain only the current and immediately previous officially approved releases plus one active candidate, using one necessary representation per retained release. A genuine approved package must be preserved once before replacement; the packager refuses to destroy its only recorded copy. Completed candidates, extracted previews, redundant QA and obsolete exports are recycled after dependency review and exact-path authorization. Record counts/bytes before and after, a bounded retention reason for remaining history, and a compact deletion ledger. Read the delivery-organization reference for reconciliation; integrity checks do not authorize deletion of unique sources or unreviewed history.

Independent numbered lists must restart at 1 using explicit numbering instances. build_docx.py applies this per semantic list; docx_numbering.py audits the generated DOCX. Render final DOCX with LibreOffice and review all-page overviews plus detailed layout samples. Preserve image aspect ratio in every cover derivative; record the uniform scale and approved composition.

## User delivery layout (takes precedence over legacy examples)

Keep only MASTER.json and current canonical delivery products under each distributor/title. Lulu retains its EN-US language route; Clube uses the title directly. EPUB and editable DOCX belong directly in the title folder. Clube reading and print PDFs also belong there. Use `Images/` for current cover images, named `<Title> - <cover role> - <width>x<height> px.<ext>`; preserve distinct channel profiles and record channel applicability in MASTER.json instead of channel directories. A front-only eBook cover must not be called a full print wrap. Name documents after the title, adding a role only to distinguish real products. Never create Digital, Bookstore, Global Distribution or Editable subfolders.

All non-delivery material belongs in `<project>/Work Files/<distributor>/`, outside distributor trees: technical sources, semantic book.json, configurations, QA, tools and historical records. This location is not deletion authorization. Explicitly protect unique semantic/art sources and open-check evidence through MASTER paths and hashes; do not delete them because their parent says deletable. Use `<project>/Work Files/<distributor>/Technical/<Title>/` for maintenance sources and integrity reports. Keep paths portable, title-relative, and validate resolution inside the project plus this designated distributor subtree; final product paths remain title-local.

Deliver loose files without ZIP by default. An archive requires a separate explicit request and remains outside distributor delivery folders. Preserve existing approval and pending states during organization. Consolidate durable decisions and approval provenance in MASTER.json before deleting superseded generated material. Review exact paths, dependencies and hashes, record a compact deletion ledger and byte counts, and preserve unique sources. Historical JSON is inactive evidence, never an active configuration or a new approval. Do not create full-project snapshots or parallel skill copies during routine work.
