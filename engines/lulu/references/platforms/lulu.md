# Lulu.com profile — sole publishing/distribution platform

Verified/reconciled on 2026-10-04 against current Lulu Help pages and Newsroom, alongside the project-supplied Lulu Book Creation Guide, Ebook Creation Guide, Retail Distribution Guide, Retail Distribution Eligible Products guide, and US Trade template bundle. Volatile requirements must be checked again in the live project/uploader at submission.

## Resolution rule

Always resolve the publishing/distribution platform to **Lulu.com**. This skill does not ship any alternate publisher/distributor profile.

## Edition labeling

For an English first edition, default the external edition label to `1st Edition` unless explicitly overridden. For a non-English book, require the localized `metadata.edition` value and use it consistently in artwork, metadata, and all renditions; do not silently substitute English. Publication year belongs in metadata/copyright information, not on reusable source cover artwork unless the user requests it.

## Publication format rule

Use `distribution.publication_format` to distinguish:

- `epub` — Lulu retail/global eBook distribution candidate;
- `pdf_ebook` — Lulu Bookstore/direct digital product only;
- `paperback` — distinct print bibliographic product;
- `hardcover` — distinct print bibliographic product.

Do not treat one ISBN or one final cover file as interchangeable across these formats.

## Language, audience, and sales geography

- **Print Global Distribution:** Lulu requires a language eligible in the live project builder and Latin-script metadata. The eligible-language list is presented in the project creation tool. For pt-BR, select the offered Portuguese locale and confirm the chosen product specifications are eligible before preparing the final distribution files. Do not assume every print size/binding is available to each retailer.
- **eBook Global Distribution:** current Lulu requirements are English-only and EPUB-only. Apply this to `en-US` English editions; a pt-BR EPUB can be sold directly through the Lulu Bookstore but cannot be submitted to Lulu's eBook retail network under this rule.
- **PDF eBook:** Bookstore/direct only, regardless of language; it is not a print-production PDF.
- **International/Brazil orders:** Lulu currently says it ships to all countries except those on its published exclusion list. Brazil is not named on that list. The actual product and address options in the live cart remain authoritative. Facilities listed by Lulu are in the US, Canada, UK, France, India, and Australia; production is routed to a suitable nearby printer when possible, but the creator cannot choose it.
- **Timing:** current normal print production estimate is 3–5 business days, separate from transit/customs. eBook file downloads are available immediately after purchase. Retail Global Distribution listing may take at least 12 weeks and depends on retailer review. Never promise a fixed Brazil delivery/listing date.
- **Current sale economics:** Global Distribution has a one-time USD 4.99 (or EUR/GBP 4.99) fee for a first submission; revisions to a published title do not incur that fee. The annual print pricing review can change print cost; recalculate on Lulu's live pricing tool and checkout.
- **Free ISBN:** available for a project eligible for Global Distribution. A Lulu-owned ISBN identifies Lulu as publisher/imprint of record and is not transferable to another publisher. Lulu's current help describes US withholding on applicable US-market royalties for Lulu-owned ISBN titles; publisher-owned ISBN revenue is categorized differently. This is a platform rule summary, not individual tax advice.
- A Global Distribution submission is not a guarantee that a named retailer (including Amazon.com.br) will list the title. Lulu forwards eligible print metadata/files through Amazon/Ingram channels and the final retailer decides whether and where to list. Verify exact channel availability in Lulu's current builder and after submission.

Recheck primary references before final submission: [Global Distribution basics](https://help.lulu.com/en/support/solutions/articles/64000255456), [print distribution workflow](https://help.lulu.com/en/support/solutions/articles/64000255597-publishing-a-print-book-for-global-distribution), [ebook requirements](https://help.lulu.com/en/support/solutions/articles/64000255463), [shipping](https://help.lulu.com/en/support/solutions/articles/64000255307-shipping-the-basics), [ISBN basics](https://help.lulu.com/en/support/solutions/articles/64000255457-isbn-the-basics), [pricing update](https://help.lulu.com/en/support/solutions/articles/64000271603-annual-pricing-update), [creator revenue](https://help.lulu.com/en/support/solutions/articles/64000262744-creator-revenue-guide), [tax withholding](https://help.lulu.com/en/support/solutions/articles/64000255468), [Lulu Newsroom](https://www.lulu.com/newsroom).

## Lulu eBook Global Distribution baseline

- Use EPUB for the reflowable retail edition.
- Keep physical page numbers out of the reflowable navigation/content.
- Preserve EPUB 3 `nav.xhtml` and a complete NCX when required for Lulu distribution compatibility.
- Final Global Distribution requires a real EPUB-specific ISBN; never invent one.
- A Lulu-assigned free ISBN is obtained in the Lulu project, then inserted into the semantic master/copyright/package metadata before the final rebuild.
- Title, subtitle, contributor name, edition, series/volume, and ISBN must match between publication files and Lulu metadata.
- Retail description must not contain advertisements or hyperlinks.
- External links must not function as disallowed retailer/bookseller sales links.
- Global Distribution submissions remain subject to Lulu/downstream retailer review.
- Never add a visual barcode to the EPUB or eBook cover.

## PDF eBook baseline

PDF eBooks are Lulu Bookstore/direct products and are not Lulu Global Distribution files. They do not require a visual barcode. Do not claim Retail/Global Distribution readiness for a PDF eBook.

## ISBN format separation

When required, use different ISBNs for:

- EPUB;
- paperback;
- hardcover;
- another language;
- a materially different edition.

`metadata.format_isbns` may store these identifiers. The active format-specific ISBN takes precedence over legacy `metadata.isbn` for release handoff and QA.

## eBook cover baseline

Maintain three separate eBook assets:

1. **Canonical master:** 1600 × 2560 RGB JPG.
2. **Global Distribution EPUB derivative:** 612 × 792 RGB JPG/PNG under the current mandatory distribution profile.
3. **Lulu Bookstore/direct ebook derivative:** current uploader range (minimum 625 × 1000 px, maximum 10000 × 10000 px, RGB, ≤5 MB); the 1600 × 2560 master is a valid house default when accepted by the current uploader.
4. **Internal EPUB cover:** 1000 × 1600 RGB JPG.

Treat these as separate target canvases, not a resize recipe. Recompose every target from editable/layered artwork and adjust type size, line breaks, spacing, and placement to its own safe area. Never crop, stretch, pad with edge-smears, or rely on a flattened text image to satisfy a different aspect ratio. Validate measured text bounds and require a visual review bound to the rendered file hash before marking a cover approved. Do not impose 612×792 on Bookstore-only editions.

Revalidate the live Lulu uploader before final submission; channel-specific cover requirements may differ.

## Interior images

Use clear RGB images and preserve legibility on multiple device sizes. The skill retains a conservative 2,000,000-pixel house gate per interior image for retail-distribution safety unless the current Lulu project explicitly validates a different requirement.

## Accessibility

The release workflow must not confuse checker execution with checker success. Final EPUB release requires:

- static accessibility preflight with zero blocking findings;
- EPUBCheck pass;
- DAISY Ace report-level pass on the exact release candidate;
- truthful accessibility metadata/declaration.

## Print cover and barcode

For print, use a single integrated back + spine + front PDF per Lulu-supplied final canvas/template.

- Do not calculate or fake final spine geometry before the interior, page count, trim, binding, and paper are locked.
- Use the exact project-generated Lulu template; starter US Trade templates are not the final authority.
- Keep reusable source artwork free of guessed ISBN/barcode data.
- After the user explicitly supplies the current Lulu identifier source and barcode asset, activate final ISBN/barcode reconciliation. Metadata values alone do not activate this step.
- Retail Distribution requires the correct 13-digit ISBN/EAN barcode on the final distribution cover. Lulu support pages currently publish differing barcode-size descriptions; preserve the exact user-supplied Lulu barcode and follow the live project/template/uploader rather than a stale skill constant.
- Never put the barcode in the print interior.
- If Lulu supplies separate Bookstore and Distribution templates, produce separate cover PDFs; do not force one wrap into both geometries.
- For Retail Distribution, omit spine text below 100 pages.
- Approve a physical proof of the most recently published version before distribution proceeds.

## Typography

Do not make the Lulu Cover Tool a dependency for brand typography. Use it when convenient, but preserve the approved type system in externally authored cover files and embed fonts correctly in the PDF.

## API boundary

Do not represent Lulu print/fulfillment APIs as an automated eBook Global Distribution publishing API unless current Lulu documentation explicitly establishes such a capability.
