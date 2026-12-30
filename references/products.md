# Products and channels

Record URL, date, country, channel, product, and edition-specific template version. Check current uploader requirements when available. Document conflicts and keep only affected approvals pending. Example dimensions are never universal defaults.

## Lulu Publishing

- [Bookstore cover upload](https://help.lulu.com/en/support/solutions/articles/64000282777-upload-your-cover-file) — RGB JPG or PNG, 625 × 1000 through 10000 × 10000 px, up to 5 MB, at least 72 ppi. Upload EPUB directly or use DOCX as an alternative conversion input. Inspect the converted EPUB when available.
- [Retail Distribution](https://help.lulu.com/en/support/solutions/articles/64000255463-mandatory-ebook-distribution-requirements), called Global in legacy modules — English ebook, assigned ISBN, EPUBCheck, consistent metadata. Flat RGB JPG/PNG, 612 × 792 px, 72–300 ppi. This conflicts with the general store minimum. Keep separate cover profiles, verify the selected workflow, and avoid claiming simultaneous compatibility without evidence. One shared EPUB and one cover per upload. See [conversion details](../engines/lulu/references/publication-channels.md).
- [Interior and bleed](https://help.lulu.com/en/support/solutions/articles/64000255584) — uniform single PDF pages, embedded fonts, no marks, password, or cover. For full bleed add 0.125 in (3.175 mm) per side, totaling 0.25 in per dimension. Keep essential content 0.5 in inside trim and adjust gutter for binding and thickness. Check the selected no-bleed profile separately.
- [Template](https://www.lulu.com/pricing) — use final trim, stock, finish, binding, and page count. For a standard paperback prepare one landscape PDF page with back, spine, front, and exterior bleed per template. Use 300–600 ppi images, embedded fonts, rasterized vectors, and flattened transparency per cover guide. For hardcovers, jackets, coils, and inside printing follow the specific template including flaps, turn-ins, and extra pages. Check ISBN and barcode rules per channel.

## Clube de Autores

See [detailed sources](../engines/clube/references/platform-standard.md) and [profile](../engines/clube/config/platform-clube.json). Reconfirm limits and eligibility.

- Digital — reading PDF and/or EPUB per store. Prefer EPUB for wider distribution. Verify ISBN and partners separately. Avoid duplicate distribution. Check digital image requirements independently of print geometry.
- [Interior](https://cloudchat3.cloudhumans.com/hc/clube-de-autores/articles/1788291451-como-preparar-o-pdf-do-seu-livro-para-evitar-erros-na-grafica) — one unlocked PDF without cover, 20–700 pages, reference limit 50 MB. A5 148 × 210, 160 × 230, Pocket 105 × 148, square 200 × 200, or A4 210 × 297 mm. Use 20 mm safety margins, embedded fonts, effective 300 ppi, CMYK, and independently validated PDF/X-1a or PDF/X-4. Obtain bleed from the current template.
- [Print cover](https://cloudchat3.cloudhumans.com/hc/clube-de-autores/articles/1767713502-qual-e-o-melhor-formato-de-arquivo-para-enviar-a-capa-jpg-png-pdf) — CMYK JPEG at 300 DPI. Preserve ICC profile and separate sRGB proof. Reference limits of 50 MB for a wrap or 10 MB per panel require current verification. Use editor dimensions for back, spine, front, and optional flaps. Check matching heights and sum pixel widths including allowances exactly once. Reserve barcode space without drawing a barcode. Check ISBN 979 handling.

Recalculate spine and revalidate artwork after changes to paper, pagination, finish, or template. Never transfer spine formulas across publishers.
