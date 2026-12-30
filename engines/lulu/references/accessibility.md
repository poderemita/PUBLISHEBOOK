# Accessibility renderer and QA rules

## DPUB-ARIA mapping

When the renderer emits these EPUB semantics, include the corresponding role where supported:

| EPUB semantic | Role |
|---|---|
| `epub:type="toc"` | `role="doc-toc"` |
| `epub:type="introduction"` | `role="doc-introduction"` |
| `epub:type="part"` | `role="doc-part"` |
| `epub:type="chapter"` | `role="doc-chapter"` |
| `epub:type="conclusion"` | `role="doc-conclusion"` |
| `epub:type="appendix"` | `role="doc-appendix"` |
| `epub:type="footnote"` | `role="doc-footnote"` |
| note backlink/noteref when semantic | `role="doc-noteref"` where appropriate |

The EPUB `landmarks` navigation has no dedicated DPUB-ARIA `doc-landmarks` role. Keep `epub:type="landmarks"` and give the `<nav>` a distinguishable accessible name.

Navigation landmarks must have distinguishable accessible names, for example:

- TOC: `aria-label="Table of contents"`
- landmarks navigation: `aria-label="Landmarks"`

Do not create duplicate unnamed navigation landmarks.

## Tables

Every `<th>` must contain meaningful screen-reader-visible header text. If a cell is not a true header, render it as `<td>` instead of an empty `<th>`.

## Ace gate

Parse the final report. The release candidate passes only when the report-level `earl:result` outcome is `pass` and no unresolved serious/critical findings remain.

Do not treat missing optional certification metadata as permission to invent a certifier or credential. Conformance/certification claims must be truthful.
