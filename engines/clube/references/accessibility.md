# EPUB accessibility and DAISY Ace

## Semantic markup

- Prefer native HTML elements with their built-in meaning. Add ARIA only when it provides a valid, necessary accessibility role or property.
- Treat `epub:type` and ARIA `role` as separate mechanisms. `epub:type` identifies a publication structure; `role` changes how assistive technology interprets an element. Do not mechanically mirror one into the other.
- Every `role` token must be defined by the current WAI-ARIA or DPUB-ARIA specification, permitted on that element, and accurate for the content. Use the official role definition rather than guessing from an EPUB semantic token. A role that exists but misdescribes the section is still wrong.
- Do not create role names by analogy. `doc-copyright` is not a defined DPUB-ARIA role. A copyright/credits page should retain its appropriate `epub:type` (for example, `copyright-page`) and omit `role` unless a valid role precisely describes that page. `doc-credits` applies only when the section is genuinely a collection of credits; it is not a generic replacement for a copyright-page role.
- If a new ARIA role is added to a renderer, update the generated-role allowlist and regression test only after checking the current official specification and the role's context requirements. Retest all affected EPUBs with Ace.

## Current generated roles

The renderer uses a deliberately narrow allowlist for roles it emits: `doc-acknowledgments`, `doc-appendix`, `doc-bibliography`, `doc-chapter`, `doc-conclusion`, `doc-dedication`, `doc-endnotes`, `doc-epigraph`, `doc-footnote`, `doc-introduction`, `doc-noteref`, `doc-part`, `doc-toc`, `presentation` and `separator`. The `doc-endnotes` role is valid for a containing section with a descendant list; do not apply it to the list itself or place `doc-footnote` roles inside it. The structural EPUB validator checks these constraints. This is a guard for this renderer, not a complete ARIA validator; Ace remains required for the release candidate.

The mapping is contextual. For example, `doc-credits` is not assigned to a generic rights page. `epub:type="landmarks"` does not imply a `doc-landmarks` role; use a distinct accessible name on each navigation landmark. Do not create duplicate unnamed navigation landmarks.

## Navigation, notes, images and tables

- Give each navigation landmark a distinct accessible name, such as `Table of contents` or `Landmarks`.
- Keep table headers meaningful and visible to assistive technology. Use `<td>` for cells that are not actual headers; do not emit empty `<th>` cells.
- Every informative image needs accurate alternative text. Decorative images should have empty alternative text and be excluded from the accessibility tree only when they are truly decorative.
- Note references and backlinks must resolve to the intended note and return point. Preserve logical reading order, heading hierarchy, language metadata, and a navigable EPUB table of contents.

## Validation and release evidence

1. Run the structural EPUB validator and EPUBCheck separately. A structural `PASS` or EPUBCheck `PASS` does not replace Ace.
2. Run DAISY Ace on the exact final EPUB bytes after all content, metadata, cover, navigation, semantic-markup, and packaging inputs have been finalized. Any later EPUB change invalidates the prior Ace evidence and requires a rerun.
3. Require the root report outcome `earl:result.earl:outcome == "pass"`. A successful process exit without a parseable report-level outcome is `REQUIRED`, not `PASS`; a missing executable is `NOT_AVAILABLE`; a report-level failure is `FAIL`.
4. Preserve Ace's raw JSON and HTML reports with a machine-readable run record containing the tested EPUB SHA-256, Ace version, report outcome, report-file SHA-256, and the EPUB identity metadata. Do not mark a raw report supplied separately as bound to a candidate unless its run record matches that candidate's hash and the raw report hash.
5. After packaging, compare the EPUB inside the delivery ZIP with the tested candidate by SHA-256. A matching ZIP CRC alone does not prove the tested EPUB was packaged.
6. Record Ace as an automated accessibility check, not as certification or a substitute for reading-order/device review, human assistive-technology testing, or other applicable accessibility evaluation. Never invent `a11y:certifiedBy` or a conformance claim.

## Official references

- [W3C Digital Publishing WAI-ARIA Module 1.1](https://www.w3.org/TR/dpub-aria-1.1/) — current registry and definitions for DPUB-ARIA roles; check the live specification when changing the renderer.
- [DAISY Accessible Publishing Knowledge Base: HTML](https://kb.daisy.org/publishing/docs/html/) — guidance on ARIA roles and the distinct EPUB `type` attribute.
- [Ace by DAISY](https://daisy.org/activities/software/ace/) — tool scope, workflow use, and generated reports.
