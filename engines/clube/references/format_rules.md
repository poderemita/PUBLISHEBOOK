# Cross-format rules

## PDF premium

Controlled fixed-layout edition. Supports page dimensions, page numbers, optional running heads, precise margins, fixed figure placement, exact typography, clickable TOC/bookmarks, tables, code, links and stable notes. It is not a print-ready paperback interior unless separately requested.

## EPUB 3.3

Universal reflowable edition. Requires one logical reading order, semantic headings, navigation document, relative typography, responsive inline images, semantic links/notes/tables/code, and no dependency on physical page numbers or manual spacing. A normal EPUB 3.3 package uses EPUB 3 package metadata; the package document uses the EPUB 3 `version` convention rather than a literal `3.3` package value.

## Kindle DOCX

Reflowable authoring source for Kindle Create. Prefer Heading 1 for chapters, Heading 2/3 for substructure, Normal for body, native Word tables/lists/hyperlinks/bookmarks/notes, inline images, and clean code/callout styles. Avoid headers/footers, page-number TOCs, floating objects, fake columns and print-only references such as “see page 42”.

## Notes

- EPUB: linked semantic notes.
- DOCX: true OOXML footnotes/endnotes.
- PDF: stable section-end note presentation by default.

## Identity consistency

The outputs share title/author metadata, chapter order, semantic hierarchy, notes, tables, figures/captions, links, tone and brand family. They do not share identical pagination, line breaks or physical placement.
