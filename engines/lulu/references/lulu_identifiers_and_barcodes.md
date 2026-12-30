# Lulu ISBN and barcode workflow

This reference governs identifier handling for Lulu projects. It applies to the current Lulu-only skill profile.

## One ISBN per publication format

Treat each retail publication format as a distinct bibliographic product. Do not reuse one ISBN across EPUB, paperback, hardcover, another language, or a materially different edition.

The semantic master may retain format-specific identifiers under `metadata.format_isbns`:

```json
{
  "format_isbns": {
    "epub": null,
    "paperback": null,
    "hardcover": null,
    "pdf_ebook": null
  }
}
```

`metadata.isbn` remains supported for backward compatibility and should represent the active release ISBN when used. When a format-specific identifier exists for the active `distribution.publication_format`, it takes precedence.

## EPUB

For a Lulu Global Distribution EPUB:

- use the EPUB-specific ISBN;
- place the ISBN in the Lulu project metadata;
- place the ISBN as text on the copyright/publication page;
- include the ISBN in EPUB package metadata/identifier handling;
- do **not** add a visual barcode anywhere in the EPUB;
- use only a flat front-cover image for the eBook cover.

A barcode image is not an eBook requirement and must not be embedded merely because the eBook has an ISBN.

## PDF eBook

A PDF eBook sold through the Lulu Bookstore is not a Lulu Global Distribution format.

- no visual barcode is required or expected;
- an ISBN is not inherently required for a Lulu-Bookstore-only PDF eBook;
- do not present a PDF eBook as Global Distribution ready.

## Paperback and hardcover

For Retail/Global Distribution print editions:

- use an ISBN assigned to that exact print format;
- include the real print ISBN in Lulu metadata;
- include the real print ISBN as text on the copyright page;
- use the final ISBN/EAN barcode on the **final print distribution cover**, not in the interior;
- keep reusable source/master cover artwork barcode-free until the real ISBN exists;
- never invent, predict, or pre-bake a placeholder barcode.

After the real print ISBN is assigned, obtain the barcode from Lulu in the format offered by the platform (for example SVG, PNG, or PDF), or let Lulu Cover Tool place it. For an externally composed Retail Distribution cover, verify the final barcode is black-and-white, corresponds to the exact 13-digit ISBN/EAN, is not distorted or obscured, and is placed at the Lulu-required physical size.

The current project reference for Retail Distribution specifies a barcode size of **the dimensions required by the exact current Lulu project/template/uploader**.

## Source artwork versus final upload cover

Maintain this distinction:

- **source/master cover artwork:** typography, imagery, composition, branding; no guessed ISBN/barcode/price;
- **final Lulu print cover:** derived after the project format and page count are locked, using the exact Lulu template and the real ISBN/barcode.

This allows the same design system to remain reusable while identifiers stay correct per edition/format.

## Lulu Bookstore cover versus Distribution cover

The Retail Distribution Guide states that Lulu print-network and distribution-partner spine widths can vary slightly. Therefore, when Lulu supplies separate canvases/templates, maintain separate outputs:

- Lulu Bookstore cover PDF;
- Retail Distribution cover PDF.

Do not assume one wrap PDF is dimensionally valid for both merely because the front/back design is identical.

## Exact-template rule

Do not finalize a print wrap from a starter template alone. Lock the interior first, upload it to Lulu, and use the exact project-generated template/canvas for the selected trim, binding, paper, and final page count.

Starter US Trade templates are useful for early composition only. The live/project-generated template supersedes starter geometry for final release.

## Typography

The Lulu Cover Tool can be used to build simple covers and place project elements, including barcode placement. However, the skill must not depend on the Cover Tool having the exact typography used by the established Design Kit.

For branded covers, prefer external composition using the approved typography, embed fonts correctly in the PDF, and use the exact Lulu template. The Lulu tool remains optional rather than the canonical design environment.

## v1.6.1 activation boundary

An ISBN value found in old metadata does not by itself authorize final identifier incorporation. Final reconciliation activates only after the user explicitly supplies the current Lulu identifier/ISBN source file (`distribution.identifier_source_file`). Print barcode placement additionally requires the actual user-supplied `distribution.barcode_asset`. Until then, deliver the complete editorial package normally and mark the relevant release gate pending.

When Ace/ISBN/barcode/proof inputs arrive, preserve editorial lock, modify only dependent artifacts unless a real defect is found, rerun the exact-candidate validation, and redeliver the complete ZIP. Use `-lulu-RTP.zip` only after every applicable final gate passes.
