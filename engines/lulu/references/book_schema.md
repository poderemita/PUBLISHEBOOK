# Semantic book master (`book.json`)

`book.json` is the single source of truth for PDF, EPUB and Kindle DOCX. Validate it against `schemas/book.schema.json` before generation.

## Minimal example

```json
{
  "metadata": {
    "title": "Book title",
    "author": "Author",
    "language": "en"
  },
  "chapters": [
    {
      "id": "chapter-1",
      "title": "Chapter One",
      "blocks": [
        {"type": "paragraph", "text": "Opening paragraph."}
      ]
    }
  ]
}
```

## Metadata

Core fields include `title`, `subtitle`, `author`, `language`, `identifier`, `publisher`, `description`, `rights`, `cover_image`, and optional accessibility metadata. If `identifier` is absent, EPUB generation may create one.

Accessibility metadata may include a summary plus explicit access modes, sufficient access modes, accessibility features, and hazards. Only assert values supported by the actual publication.

## Sections

`front_matter`, `chapters`, and `back_matter` are arrays of sections. A section contains a `title`, optional stable `id`, and `blocks`.

Stable IDs are used by cross-references and output bookmarks/anchors.

## Rich inline content

Simple text fields remain supported for uncomplicated content. Rich content uses a `content` array.

```json
{
  "type": "paragraph",
  "content": [
    {"type": "text", "text": "Read the "},
    {"type": "strong", "text": "important concept"},
    {"type": "text", "text": " and see "},
    {"type": "xref", "text": "Chapter Two", "target": "chapter-2"},
    {"type": "text", "text": "."}
  ]
}
```

Inline types: `text`, `strong`, `emphasis`, `code`, `link`, `xref`, `note_ref`, `line_break`, `superscript`, `subscript`, and `small_caps`.

## Notes

Notes are declared centrally and referenced from inline content.

```json
{
  "notes": [
    {
      "id": "n1",
      "kind": "footnote",
      "content": [{"type":"text","text":"Explanatory note."}]
    }
  ]
}
```

Reference it with:

```json
{"type":"note_ref","target":"n1"}
```

`kind` may be `footnote` or `endnote`. EPUB uses semantic note links; DOCX uses true OOXML footnotes/endnotes; PDF uses stable section-end note treatment for predictable fixed-layout pagination.

## Blocks

Supported block types:

- `paragraph`
- `heading2`
- `heading3`
- `quote`
- `bullet_list`
- `numbered_list`
- `image`
- `table`
- `code_block`
- `callout`
- `horizontal_rule`
- `page_break`

Blocks may define stable IDs where allowed.

## Images

```json
{
  "type":"image",
  "id":"fig-flow",
  "src":"assets/figure.png",
  "alt":"Description of the informative image",
  "caption":"Figure caption",
  "numbered":true,
  "width_percent":85
}
```

For decorative images set `decorative:true`; do not provide misleading alt text.

## Tables

```json
{
  "type":"table",
  "id":"table-1",
  "caption":"Comparison",
  "numbered":true,
  "header":["Format","Behavior"],
  "rows":[
    ["PDF","Fixed layout"],
    ["EPUB","Reflowable"]
  ]
}
```

Cells may also use rich inline arrays. Use tables for data, not page layout.

## Code blocks

```json
{
  "type":"code_block",
  "language":"python",
  "code":"print('hello')"
}
```

## Callouts

```json
{
  "type":"callout",
  "label":"Note",
  "content":[{"type":"text","text":"Important editorial guidance."}]
}
```

## Design overrides

Optional `design` values may override safe defaults. Do not allow overrides to create unreadable typography, broken reflow, or clipped output.

## v1.2 metadata additions

`metadata.cover_alt` is the concise alternative text for the cover image. It should identify the publication meaningfully (normally title + author and, when useful, edition) rather than describe decorative scenery in excessive detail.

For EPUB accessibility, use `metadata.accessibility` only for claims that can be asserted truthfully. Prefer explicit `access_modes`, `access_mode_sufficient`, `features`, `hazards`, and `summary` when the source and generated edition support them.

## Lulu release metadata (v1.6.1)

`book.json` may include a root `distribution` object. If omitted, the skill resolves publication/distribution to `lulu`.

Typical Lulu EPUB pre-ISBN edition:

```json
{
  "metadata": {
    "edition": "1st Edition",
    "series": "Operator Library",
    "volume": 1,
    "format_isbns": {
      "epub": null,
      "paperback": null,
      "hardcover": null,
      "pdf_ebook": null
    }
  },
  "distribution": {
    "distributor": "lulu",
    "publication_format": "epub",
    "channel": "global_distribution",
    "release_stage": "pre_isbn",
    "isbn_strategy": "lulu_free",
    "cover_master_image": "assets/cover-master-1600x2560.jpg",
    "global_distribution_cover_image": "assets/global-distribution-epub-612x792.jpg",
    "bookstore_cover_image": "assets/bookstore-ebook-1600x2560.jpg",
    "retail_cover_image": "assets/global-distribution-epub-612x792.jpg",
    "accessibility_claim": "accessible",
    "publisher_country": "US"
  }
}
```

`distribution.distributor` accepts only `lulu` in this skill.

Supported publication formats are:

- `epub`
- `pdf_ebook`
- `paperback`
- `hardcover`

Supported Lulu channels are:

- `global_distribution`
- `lulu_bookstore`
- `direct`

Supported ISBN strategies are:

- `lulu_free`
- `own`
- `unassigned`

`metadata.format_isbns` stores format-specific identifiers. Use separate ISBNs for EPUB, paperback, hardcover, another language, and materially different editions when required. `metadata.isbn` remains supported as a backward-compatible active-release identifier.

For an EPUB release, `metadata.format_isbns.epub` takes precedence over `metadata.isbn`. The EPUB ISBN belongs in publication/package metadata and the copyright page, but no visual barcode is added.

For print Retail Distribution, `metadata.format_isbns.paperback` or `.hardcover` identifies the print product. `distribution.barcode_asset` points to the Lulu-issued/downloaded barcode asset used only for the final distribution cover.

Print-cover fields include:

- `distribution.print_cover_template` — backward-compatible selected exact template;
- `distribution.lulu_bookstore_cover_template` — exact Lulu Bookstore cover canvas when distinct;
- `distribution.distribution_cover_template` — exact Retail Distribution canvas;
- `distribution.lulu_bookstore_cover_pdf` — final Bookstore cover PDF;
- `distribution.distribution_cover_pdf` — final Retail Distribution cover PDF;
- `distribution.print_page_count`;
- `distribution.print_binding`;
- `distribution.print_trim_size`.

Use `distribution.global_distribution_cover_image` for the 612×792 Global Distribution EPUB derivative and `distribution.bookstore_cover_image` for the Lulu Bookstore/direct upload derivative. `distribution.retail_cover_image` remains a legacy fallback. Use `distribution.cover_master_image` for the canonical master. `metadata.cover_image` remains the internal EPUB cover.

Additional metadata fields include `isbn`, `format_isbns`, `edition`, `series`, `volume`, `publication_year`, `publication_date`, `publisher`, `publisher_imprint`, `author_bio_short`, `keywords`, `bisac`, and `thema`.

For an English first edition, default `metadata.edition` to `1st Edition` unless the user explicitly overrides it. For any non-English edition, require the exact localized `metadata.edition` value and do not use an English fallback.

A section may carry a semantic `role` such as `copyright`, `edition_note`, `note_to_reader`, `contents`, `introduction`, `part`, `chapter`, `conclusion`, `references`, `appendix`, `tools`, `about_author`, `about_library`, or `license`. Roles are optional for backward compatibility but strongly recommended for semantic rendering and Lulu release QA.

## v1.6.1 explicit final-validation inputs

`distribution.identifier_source_file` records the user-supplied Lulu ISBN/identifier evidence file that activates final ISBN reconciliation. A populated metadata ISBN by itself does not activate the final-validation step. `distribution.barcode_asset` is likewise used only after the actual Lulu barcode file is supplied. `distribution.ace_report_file` may point to user-supplied Ace JSON/directory/ZIP output for final accessibility confirmation.

Optional `distribution.design_assets` maps additional design/cover assets into the final ZIP by area (`global_distribution`, `bookstore`, `raw_formats`) and format (`pdf`, `epub`, `docx`).
