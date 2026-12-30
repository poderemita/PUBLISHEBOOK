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

## Clube product metadata

`metadata.language` is pt-BR and `metadata.edition` is explicit. Preserve format-specific ISBNs and source evidence. `distribution.distributor` is clube; `distribution.print.format` selects A5, 16x23, Pocket, Quadrado or A4. Paper, binding and color describe the live product. Print and ebook external distribution decisions are separate booleans and require authorization.

`distribution.identifier_source_file` activates incorporation of a supplied format ISBN; checksum alone does not prove allocation. `metadata.cover_image` is the digital front cover, never a full print cover. Full print cover dimensions come from the live Clube template after pagination. No barcode asset is required for automatic 978 barcode application.

Roles such as copyright, edition_note, introduction, part, chapter, conclusion, references and appendix preserve semantic order. Do not select front matter purely by numeric position; review its meaning. Schema authority is schemas/book.schema.json, platform authority is references/platform-standard.md.
