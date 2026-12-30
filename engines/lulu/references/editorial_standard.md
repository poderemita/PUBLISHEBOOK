# Editorial standard

## Purpose

Default house system when the user supplies no established brand or publishing specification.

## Hierarchy

Use semantic hierarchy: book title, subtitle, chapter/H1, H2, H3, body, quote, caption, list, code, callout, notes/references. Do not create decorative heading variants that obscure hierarchy.

## PDF typography

Use one shared hierarchy for the premium digital PDF and print interior. The default 6 × 9 in body is 10.8–11 pt with leading around 1.25–1.35× (the current 10.8 pt / 14 pt pair is about 1.30×). The house hierarchy is approximately H1 2.2×, H2 1.45×, and H3 1.18× body size across formats. Captions, notes, code, and table text use named profile tokens; do not hardcode a second scale in a builder. For print, maintain at least 9 pt supporting text unless a documented, reviewed exception is necessary. Print may change page geometry, mirrored margins, folios, and pagination; do not silently change body size to compensate for a different page count. The values are this skill's house defaults, not a claim that all publishers require one universal point size. Favor readable line length and language-aware hyphenation. Never use extreme word/letter spacing to force justification.

User-supplied typefaces may be embedded when licensing permits. Do not bundle font files with the skill.

## EPUB / Kindle DOCX typography

Carry the same semantic hierarchy and relative heading/body proportions into every format while adapting the units to each rendering model. EPUB remains reflowable: do not fix a physical body font size, use relative heading and supporting-text scales, preserve reader font/size overrides, and do not shrink table text for narrow screens; use wrapping or a scrollable table container. DOCX uses Normal/Heading styles with a body around 11 pt and no print-only page-number, header, or footer dependencies. Unified QA must validate the actual generated files against `config/editorial_defaults.json`; do not infer typography from a template or source settings alone. Any deliberate deviation must name its reason, affected formats, and visual review record.

The house profile is a controlled starting point, not a universal publisher mandate. Readability is verified in rendered pages and representative EPUB reading-system viewports.

## Developmental compression

For long-form nonfiction, prefer **idea density over raw length reduction**. Preserve central ideas, author voice, technical precision and material caveats. Compress repeated explanations, overlapping frameworks, disposable examples, excessive rhetorical questions, micro-headings and drafting scaffolding only when the edit strengthens the causal path of the argument.

Commercial comparison titles may inform architecture—framework concentration, chapter progression, example leverage and cognitive simplicity—but never justify copying another writer's language or imposing a universal template. See `developmental_compression_edit.md`.

## Paragraph rhythm

Use one coherent system per book: classic first-line indents for continuous prose or modest inter-paragraph spacing for business/guide material. Avoid simultaneously using large indents and large paragraph gaps.

## Notes and references

Preserve source note semantics and numbering. Never fabricate citations. EPUB notes should be linked semantically; DOCX uses true notes; PDF may render notes as stable section endnotes to preserve pagination.

## Images

Preserve aspect ratio; do not upscale weak raster assets unnecessarily. Use captions consistently, alt text for informative images, and keep important prose out of raster images whenever possible.

## Tables

Use tables for structured data, never page layout. Flag overly wide tables in preflight. Simplify/split tables that cannot remain readable in reflowable media.

## Code

Use monospaced treatment, preserve whitespace where meaningful, and wrap safely so no code crosses PDF margins. Avoid syntax-color schemes that become unreadable in monochrome/e-ink contexts.

## Front matter

Typical order: title opening, copyright/legal, dedication/epigraph, contents, foreword/preface/introduction. Do not invent jurisdiction-specific legal language.

## Back matter

Typical order: conclusion/afterword, notes, references/bibliography, resources, acknowledgements, about the author, other books/site/newsletter CTA.

## QA principle

A structurally valid file is not automatically publication-ready. Release requires structural checks plus actual rendered visual inspection for PDF and DOCX.

## Editorial lock

Once developmental structure, contextual copyedit, linguistic consistency, semantic architecture and reading rhythm have reached the approved mature state, lock the prose against discretionary global rewriting. Later improvement should be evidence-led rather than style-led. Reopen prose only for factual correction, contradiction, material ambiguity, unsupported claims, or genuinely useful new context.

After lock, source-note improvement should prioritize authoritative and current material: primary/official sources, relevant market research, durable books/authors, datasets, and publications whose dates remain appropriate to the edition. Source freshness is not a universal recency contest: use the newest reliable evidence for time-sensitive claims and the strongest durable evidence for stable principles. Never add citations merely to inflate authority.

## Scoring separation

Keep editorial quality and platform readiness separate. Pending Lulu ISBN assignment, unavailable EPUBCheck runtime, or pending DAISY Ace confirmation must not materially reduce an editorial-quality score when the book itself has been fully evaluated. Report those items under technical/platform readiness. Real validator failures remain technical defects.

## Current references

- [EPUB Reading Systems 3.3](https://www.w3.org/TR/epub-rs-33/) describes reflowable processing and reading-system/user overrides; this supports keeping EPUB typography relative and adjustable.
- [Lulu PDF creation settings](https://help.lulu.com/en/support/solutions/articles/64000255519-pdf-creation-settings) and [custom cover upload requirements](https://help.lulu.com/en/support/solutions/articles/64000282777-upload-your-cover-file) define current print geometry, safety, template, and image requirements. Exact live project templates remain authoritative.
- [EPUBCheck project](https://github.com/w3c/epubcheck) identifies version 5.4.0 as the current production-ready release at the 2026-10-02 review; rerun a current-version check for each release candidate.
