> Internal en-US adapter scope only. The public PUBLISHEBOOK workflow also supports print and other languages. Compatibility scope: [DOCX/EPUB-only publication channels](publication-channels.md). PDF and print products are excluded from this installation's delivery. Low-level legacy rendering utilities are not part of this workflow.

# Detailed domain workflow

This is supporting domain guidance, read only for the requested phase. SKILL.md defines current scope, proportionality, host context and maintenance rules. Conditional downstream deliverables are required only for the corresponding requested package; do not scaffold all phases for a small task.


# Lulu eBooks v1.9.0

This skill creates a professional digital edition from one semantic source of truth and prepares that edition for Lulu.com publication/distribution.

Unless the user requests a subset, the core editorial outputs are:

2. **EPUB 3.3** — universal reflowable edition and the canonical Lulu eBook release file.
3. **DOCX Kindle** — clean reflowable source for import into Amazon Kindle Create.

Do **not** generate KPF. KPF is a downstream Kindle Create output and remains outside this skill.

Lulu.com is the **only publishing/distribution platform profile** in this skill. Do not ask which distributor to use when none is specified. Do not introduce alternate distributor-specific requirements, metadata fields, templates, assumptions, or workflows unless the user explicitly requests a future redesign of the skill.

## Operating principles

### Final delivery is distinct from Lulu retail readiness

Editorial/production work must not be withheld merely because an ISBN has not yet been assigned or because EPUBCheck/DAISY Ace is unavailable in the current runtime. Missing external/platform inputs are status information, not a reason to refuse or materially downgrade otherwise completed editorial work.

- An unassigned Lulu ISBN never blocks manuscript editing, full analysis, EPUB/DOCX generation, cover/design work, complete ZIP delivery, or editorial scoring.
- `EPUBCheck: NOT_AVAILABLE` never becomes `PASS`, but absence of the executable does not block delivery of a structurally validated candidate. A real EPUBCheck `FAIL` remains a technical defect to repair.
- `DAISY Ace: NOT_AVAILABLE` or not-yet-run does not block full editorial delivery. Ace is the final accessibility confirmation step for the exact candidate once the user supplies/runs it. A real Ace `FAIL` must be evaluated and repaired before making accessibility/conformance claims.
- Editorial quality scores must measure the book itself: thesis, structure, prose, evidence, linguistic quality, design, semantics, and reading experience. Do not lower an editorial score merely because ISBN/Ace is pending. Report platform readiness separately.
- `RTP_READY` remains a narrow Lulu submission/distribution status and may legitimately remain pending after a complete editorial delivery.

### Explicit final-validation activation and complete-package delivery

EPUB ISBN reconciliation activates from the real supplied identifier record, not stale metadata. Record its source under distribution.identifier_source_file. No visual barcode is used in eBooks.

Until those files are supplied, continue normal editing, correction, analysis, EPUB/DOCX generation, design work, QA, and complete ZIP delivery. Missing final-validation inputs are `REQUIRED`/pending status, not an editorial failure.

DAISY Ace, EPUB ISBN, or other late eBook validation inputs are **validation updates**. When they arrive:

- preserve `EDITORIAL_LOCK`;
- change only artifacts/metadata actually dependent on the new validation input unless a real defect is exposed;
- rerun the applicable validation on the exact candidate;
- regenerate and redeliver the **complete package**, never a patch-only ZIP;
- reserve the suffix **`-lulu-RTP.zip`** exclusively for a candidate whose applicable final gates establish `RTP_READY` (Ready to Publish).

A complete non-RTP editorial delivery remains valid and must still contain the root EPUB and DOCX plus the organized design/QA folders.

### Editorial lock and evidence-enrichment policy

Once a book has reached mature developmental structure, contextual copyedit, locale-consistent language QA, semantic consistency, and approved design/reading rhythm, enter **EDITORIAL LOCK**. After lock, do not perform broad rewriting, re-compression, tone restyling, framework churn, or discretionary micro-editing merely to seek a higher score.

Post-lock substantive improvement is evidence-led. Focus on the research and notes that sustain material arguments:

- verify cited articles, official pages, market research, studies, books, authors, datasets, and relevant institutional sources;
- prefer authoritative/primary sources when available;
- check publication/update date and whether the evidence is still relevant to the claim and edition year;
- distinguish durable evidence from time-sensitive market/platform claims;
- replace stale or weak support when stronger current evidence materially improves reader understanding;
- add explanatory source notes only when they clarify, substantiate, contextualize, or give the reader a useful path for further inquiry;
- never add citations merely to increase note count or simulate authority;
- never reopen locked prose unless the evidence exposes a factual error, material ambiguity, contradiction, unsupported claim, or genuinely important missing context.

### One semantic master, multiple renderings

Use one authoritative semantic manuscript master and render it appropriately for each format.

- EPUB must remain reflowable, semantic, responsive, and independent of physical pagination.
- Kindle DOCX must remain reflow-friendly and free of text boxes, fake columns, floating essential content, or print-only page dependencies.

The outputs must be **editorially consistent, not pixel-identical**.

### Lulu is the release standard

The source-of-truth hierarchy is:

1. user-approved manuscript, metadata, branding, edition, series, and release decisions;
2. the current live Lulu project requirements and current official Lulu documentation when available;
3. the Lulu baseline rules stored in this skill;
4. generic EPUB, accessibility, and publishing standards.

When a Lulu requirement can change, revalidate it at release time before declaring `RTP_READY`.

### Canonical edition and series labeling

For an English-language first edition, use **`1st Edition`** as the canonical edition label unless the user explicitly provides another label.

For a non-English book, preserve an explicit localized `metadata.edition` value. If it is absent, stop the build with a clear error rather than inserting an English label or inventing a translation. Resolve the label once in the semantic master and synchronize it across every output.

For a numbered series, preserve exact `Volume N` labeling. Title, subtitle, author, edition, series, and volume must remain synchronized across:

- cover copy;
- title page;
- copyright/publication page where applicable;
- EPUB package metadata;
- Lulu project metadata;
- metadata handoff;
- release manifests.

Do not place the publication year on reusable source cover artwork unless explicitly requested. Do not place guessed ISBNs, guessed barcodes, prices, retailer logos, QR codes, ranking claims, or platform-generated identifiers into source cover artwork. No visual barcode is included in eBooks.

## Canonical macro-phase orchestration

The canonical workflow has seven macro phases. The numbered stages below are internal gates, not independent orchestration authorities.

1. **M1 Intake & Evidence** — lock edition, audit corpus, establish current release evidence.
2. **M2 Editorial Architecture** — research, outline, manuscript, Developmental Compression Edit and language QA.
3. **M3 Semantic Master** — create and preflight the single semantic book model.
4. **M4 Format Builds** — render EPUB, editable DOCX and digital cover derivatives from the semantic master.
5. **M5 External & Reading QA** — reading QA, EPUBCheck, Ace/accessibility and format-specific checks.
6. **M6 Release Reconciliation** — EPUB ISBN state, Lulu metadata, artifact-consistency and release-state reconciliation.
7. **M7 Atomic Delivery** — rebuild impacted DAG nodes only, validate delivery, generate manifest/checksums, package and deliver.

Read `references/authority-map.md` and `references/hardening-contract.md` before resolving any conflict between duplicated or legacy reference material.

## Internal gate catalog

### Stage 0 — Intake and edition lock

Determine and record:

- title, subtitle, author/brand;
- language/locale;
- edition label;
- series and volume when applicable;
- publication year/date when known;
- rights/copyright state;
- target output formats;
- Lulu channel;
- release stage (`draft`, `pre_isbn`, or `final`);
- publication format `epub`, with editable DOCX source;
- ISBN strategy (`lulu_free`, `own`, or `unassigned`);
- current format-specific ISBN/publisher/imprint state;
- manuscript hierarchy;
- notes, citations, tables, code, callouts, figures, captions, links, front matter, and back matter;
- internal EPUB cover, Lulu eBook upload cover, and canonical cover master when available.

Do not invent ISBNs, citations, legal claims, accessibility certifications, retailer metadata, or platform capabilities.

### Stage 1 — Corpus and source audit

Inventory manuscripts, source articles, research, previous editions, images, tables, notes, references, factual claims, user-provided files, and existing release artifacts.

Separate:

- source evidence;
- editorial inference;
- implementation examples;
- volatile platform/regulatory facts;
- unresolved assumptions.

### Stage 2 — Research and claim architecture

Classify claims by volatility and evidence need. Revalidate time-sensitive regulatory, platform, pricing, policy, legal, technical, or market claims before finalization. Preserve a claim/source ledger when the manuscript depends materially on external facts.

### Stage 3 — Definitive outline and chapter briefs

Lock the book-level thesis, reader transformation, scope boundaries, part architecture, chapter jobs, framework ownership, evidence boundaries, and anti-redundancy rules before full manuscript production.

### Stage 4 — Manuscript production

Draft or consolidate the manuscript from the approved architecture and evidence base. Prefer durable principles over platform-specific filler unless the platform itself is the subject.

### Stage 5 — Developmental Compression Edit

For flagship-length, multi-source, or structurally repetitive nonfiction, run the Developmental Compression Edit in `references/developmental_compression_edit.md` and `tasks/developmental_compression_edit.md`.

Governing rule:

> Never remove a central idea merely to reduce length. Every cut must eliminate redundancy, improve causality, merge overlapping structures, or replace several weaker examples with a stronger example.

When current research is available, benchmark 3–7 relevant commercially successful or category-defining books. Prefer official publisher/author/rightsholder evidence for edition facts, page counts, documented sales/bestseller claims, and organizing frameworks. Do not infer sales status from transient marketplace rank.

Create a Benchmark Evidence Record with:

- title;
- subject fit;
- current source;
- commercial evidence when verifiable;
- organizing principle/framework;
- structural lesson;
- `ADOPT`, `ADAPT`, or `REJECT` decision and rationale.

Lock thesis, central frameworks, chapter claims, material caveats, evidence boundaries, and necessary reader decisions before substantive cuts. Run `scripts/developmental_compression_audit.py` before and after editing. Metrics are diagnostics, never automatic edit instructions.

### Stage 6 — Copyedit and Editorial Language QA

Perform contextual copyediting in the declared locale after developmental editing and before technical production.

For en-US projects, normalize:

- American-English spelling;
- grammar and punctuation;
- typography and apostrophes/quotation marks;
- terminology and capitalization;
- cross-references;
- list syntax;
- heading rhythm;
- repeated rhetorical constructions;
- pseudo-lists encoded as prose;
- malformed punctuation;
- accidental mixed English variants;
- undefined or unreferenced notes;
- stale production markers;
- excessive short-paragraph/micro-heading fragmentation.

Run `scripts/editorial_language_qa.py`. Use review attestation only after real contextual review.

### Stage 7 — Semantic book model

Normalize the publication into `book.json` using `schemas/book.schema.json`. The semantic model is authoritative.

Core structures remain:

- `metadata`;
- optional `distribution` (Lulu only);
- `notes`;
- `front_matter`;
- `chapters`;
- `back_matter`;
- optional `design`.

Important metadata includes title, subtitle, author, language, edition, series, volume, publication year/date, rights, ISBN after assignment, publisher/imprint, retailer description, short author bio, keywords, BISAC, Thema, internal cover image, and cover alt text.

Use section `role` values such as `copyright`, `edition_note`, `note_to_reader`, `introduction`, `part`, `chapter`, `conclusion`, `references`, `appendix`, `tools`, `about_author`, `about_library`, and `license` so semantic rendering and release QA can identify structural components reliably.

Never patch generated XHTML as the primary fix when the defect can be corrected in the semantic model or renderer.

### Stage 8 — Blocking semantic preflight

Run `scripts/preflight.py`. Resolve schema, asset, ID/xref, note, link, table, image-alt, heading, and accessibility failures before generation.

### Stage 9 — EPUB 3.3 build

Use `scripts/build_epub.py`. The EPUB must contain:

- valid package metadata;
- stable identifier handling;
- correct reading order/spine;
- EPUB 3 `nav.xhtml`;
- Lulu-compatible legacy `toc.ncx` when required by the Lulu profile;
- semantic XHTML;
- responsive CSS;
- semantic lists and tables;
- linked notes/endnotes;
- internal cover;
- truthful accessibility metadata;
- no fixed-page simulation for text-first books.

For EPUB builds, resolve the identifier from `metadata.format_isbns.epub` when present, otherwise fall back to the backward-compatible `metadata.isbn`. Never create a placeholder ISBN. Do not embed a visual barcode in the EPUB or its front-cover image.

The renderer must emit matching DPUB-ARIA semantics for the structural elements it creates, including:

- `epub:type="toc"` on navigation → `role="doc-toc"`;
- `introduction` → `doc-introduction`;
- `part` → `doc-part`;
- `chapter` → `doc-chapter`;
- `conclusion` → `doc-conclusion`;
- `appendix` → `doc-appendix`;
- `footnote` → `doc-footnote`;
- noteref links → `doc-noteref` where appropriate.

`epub:type="landmarks"` has no fabricated `doc-landmarks` role. Give that navigation a unique accessible name instead.

Every table header must have meaningful accessible text. If a cell is not a true header, render it as a data cell.

### Stage 10 - Digital covers and EPUB ISBN

Render independent Bookstore and Global Distribution cover canvases from approved art and text layers. The Global Distribution upload derivative is 612x792 px under the current official page; Bookstore follows its own uploader limits. EPUB and DOCX contain no visual barcode. Match title, subtitle, author and edition/year. Use only the real supplied EPUB ISBN for Global Distribution; never create a print identifier or print artwork product in this profile.


### Stage 11 — Technical and reading-experience QA

Run:

- `scripts/validate_epub.py`;
- `scripts/accessibility_preflight.py`;
- `scripts/epub_reading_qa.py`.

Inspect representative phone/tablet/desktop widths and verify:

- no horizontal overflow;
- no image overflow;
- tables remain readable;
- title/contents hierarchy is clear;
- links and notes resolve;
- no unlabeled empty links;
- no missing chapter heading structure;
- typography remains readable;
- long headings and worksheets remain usable.

### Stage 12 — EPUBCheck gate

Run official EPUBCheck through `scripts/run_epubcheck.py` during active production and for every final EPUB. A JAR may be paired with Java on `PATH`, `EPUBCHECK_JAVA`, or `JAVA_HOME`; managed environments can pass explicit `--java` and `--jar` paths so PATH sanitization does not produce a false `NOT_AVAILABLE` result. Record the exact EPUB hash in the result.

For final Lulu retail release under this skill:

- zero fatal errors;
- zero errors;
- default policy: zero unresolved warnings;
- record checker version, counts, exact candidate hash, and run date.

Never convert `NOT_AVAILABLE` into `PASS`. `NOT_AVAILABLE` does not block complete editorial artifact delivery; record it as pending external technical confirmation.

### Stage 13 — DAISY Ace final confirmation gate

Run DAISY Ace through `scripts/run_ace.py` on the **exact release candidate**.

Distinguish **executed** from **passed**. A report whose report-level `earl:result / earl:outcome` is `fail` is not an accessibility pass.

Before release, resolve at minimum:

- missing matching DPUB-ARIA roles;
- unnamed or duplicate navigation landmarks;
- empty table headers;
- inaccessible images or labels;
- broken semantic notes;
- any additional serious/critical Ace finding.

Do not invent certification metadata such as `certifiedBy`, credentials, certifier reports, or formal conformance claims.

Ace is the final accessibility confirmation step for the exact candidate. It does not block delivery of a complete editorial edition when it has not yet been run. `RTP_READY` or an explicit accessibility-conformance claim requires the applicable Ace review to be resolved on the exact release candidate.

### Stage 14 — Lulu pre-ISBN state

Use `EDITORIAL_TECHNICAL_LOCK_PRE_ISBN` when the editorial edition is complete, EPUB/DOCX and cover-source artifacts are deliverable, structural/reading QA is sound, and no known technical `FAIL` remains, while Lulu-only inputs such as the real EPUB ISBN, platform preview and/or final Ace confirmation may still be pending.

Never fabricate a free ISBN. Work in `draft`/`pre_isbn`, deliver the complete pre-ISBN edition normally, create the exact Lulu project for each intended bibliographic format, obtain the real assigned ISBN, and then perform identifier reconciliation without treating the earlier absence as an editorial defect.

### Stage 15 - EPUB identifier reconciliation

Use the supplied real EPUB ISBN in semantic metadata, the copyright page, EPUB package metadata and the Lulu handoff. Revalidate exact affected EPUB bytes after any identifier change. Do not fabricate identifiers or transfer an EPUB ISBN to another bibliographic product. DOCX remains editable source or alternative conversion input.


### Stage 16 — Lulu metadata package

Run `scripts/build_metadata_package.py`. The package must normalize the Lulu upload handoff, including:

- publication format;
- title;
- subtitle;
- author/contributor;
- language;
- edition;
- series/volume;
- publication year/date;
- active ISBN and format-specific ISBN map;
- ISBN strategy;
- publisher/imprint;
- rights;
- description;
- short author bio;
- BISAC;
- Thema;
- keywords;
- accessibility declaration;
- internal cover path;
- Lulu eBook upload cover path;
- canonical cover master path when supplied;

Do not improvise retailer metadata during upload when the prepared handoff exists.

### Stage 17 — Kindle DOCX source

Use `scripts/build_docx.py`. Before creating/editing DOCX in the ChatGPT artifact environment, use the host's available document tools or document skill and follow its rendering/inspection guidance.

Do not generate KPF.

### Stage 18 - Digital delivery scope

Deliver only EPUB and editable DOCX. No digital reading PDF or print product is built. Use the channel-specific covers and organization in publication-channels.md.


### Stage 19 - EPUB and DOCX QA

Use scripts/qa_report.py with --epub and --docx. Check semantic structure, hyperlinks, notes/tables, EPUB reading behavior, EPUBCheck and Ace on the exact bytes. Inspect DOCX rendering when necessary; preserve previous exact-hash visual evidence for unchanged DOCX files. No PDF file is required as a QA input. Keep mechanical checks distinct from human reading and platform preview.


### Stage 20 — Artifact Consistency Gate

No final package may contain stale README files, old manifests, obsolete QA claims, old source filenames, mismatched hashes, contradictory statuses, superseded cover files, or reports from a different candidate.

Compare every release artifact against the exact final candidate. Historical QA may be preserved only when clearly labeled historical and excluded from the current release state.

## Release states

Use only:

- `WORKING_DRAFT`
- `EDITORIAL_LOCK`
- `TECHNICAL_QA`
- `EDITORIAL_TECHNICAL_LOCK_PRE_ISBN`
- `POST_ISBN_REVALIDATION`
- `RTP_READY`

A complete final editorial package may be delivered before `RTP_READY`. Do not conflate package delivery with distributor submission status.

Never use `RTP_READY` when any of the following remains unresolved:

- EPUBCheck has not passed the exact candidate;
- DAISY Ace has not passed the exact candidate;
- ISBN/publisher/imprint reconciliation is incomplete when required;
- Lulu metadata does not match the files;
- the Lulu eBook cover derivative is unresolved for an EPUB release;
- artifact consistency has not passed;
- required human/platform review remains open.

## Default deliverables

Unless the user requests a subset, deliver:

- `<slug>.epub`
- `<slug>-kindle-source.docx`

For Lulu release preparation also retain/generate:

- canonical 1600×2560 cover master;
- editable/layered lossless source and per-target cover layout specifications;
- text-fit validation report and hash-bound visual-review records for every rendered cover;
- Global Distribution 612×792 EPUB cover plus channel-specific Bookstore cover;
- internal 1000×1600 EPUB cover;
- `distribution-metadata.json`;
- `distribution-metadata.md`;
- `qa-report.json`;
- `qa-report.md`;
- EPUBCheck result;
- DAISY Ace result when executed; otherwise a truthful pending-confirmation record;
- artifact consistency/release manifest with hashes.
- typography-profile validation for the exact EPUB and DOCX files.

Keep internal logs and detailed QA in Work Files; summarize essential results and pending gates in MASTER.json, tied to final hashes. Approved semantic/design sources remain durable in the title folder.

## Safety against false QA claims

Do not write `PASS`, `VALID`, `ACCESSIBLE`, `COMPLIANT`, or `RTP_READY` merely because a checker was run. Parse the actual result, preserve unresolved findings, and report the exact gate state.

### Release packaging gate — Complete Lulu package and RTP naming

Apply [delivery organization](delivery-organization.md): `Lulu/<Title>/` contains MASTER.json, approved final products, essential metadata and durable approved sources. `Lulu/<slug>-lulu.zip` contains exactly the same files with paths relative to the title. Preserve necessary Bookstore/Global Distribution distinctions, but omit empty skeletons, Raw Formats duplicates and Data QA from the final ZIP. Technical evidence, configurations and intermediate candidates belong in `Work Files`; prior final releases belong in its `Previous Versions` child.


Run `scripts/build_all.py` and the legacy `scripts/package_release.py` only into the deletable build area. After selecting and reviewing final files, use `scripts/package_delivery.py` on the prepared title folder. A complete editorial delivery may retain explicitly pending submission gates. Append `-lulu-RTP` only when the exact candidate is RTP_READY.

## Hardening control plane

`SKILL.md` is the routing document; `references/authority-map.md` defines precedence and detailed references are subordinate domain modules. Use the seven macro phases as the orchestration layer, deterministic decision fingerprints for editorial/release decisions, and `templates/delivery-dag.json` to invalidate only downstream formats when the semantic master, metadata, ISBN/barcode state, or external QA evidence changes.

## Reliability Envelope
Before production execution, use `templates/project-intent-brief.md` and `config/reliability-envelope.json`. If critical intent is unresolved, enter Discovery Mode rather than silently infer requirements. Context must be routed by decision relevance; source count alone never proves authority. `config/dependency-contract.json` distinguishes packaged dependencies from runtime-generated, external, informational, and optional references. SEML and MSH remain the two core methodologies. Before final delivery, run the reliability validator/tests and preserve non-compensatory blockers. See `references/reliability-envelope.md`.
