# Lulu official support baseline — project reference set

Baseline reviewed for v1.6.1 on 2026-09-28 from supplied Lulu support documents. Live pages reconciled again for lulu-ebooks 2.1.0 on 2026-10-04; volatile rules below are dated snapshots, and the current live project/uploader takes precedence.

These documents are the primary offline support baseline for the Lulu profile. Live Lulu requirements can change and supersede this snapshot at final submission.

## Live print-interior check — 2026-10-02

The current Lulu help pages were rechecked for a 6 × 9 US Trade paperback interior:

- The interior PDF page is 6.25 × 9.25 in with bleed, while the finished trim is 6 × 9 in; pages are single-page portrait layouts, with no crop/registration marks.
- Keep important content at least 0.5 in inside the trim. For a 401–600 page book, Lulu recommends a 1.125 in binding-side margin (measured from trim). A 0.125 in bleed therefore yields 1.25 in binding-side and 0.625 in outside/safety margins from the PDF canvas edge.
- Odd-numbered pages are right-hand pages; titles and chapters intended to begin on a right-hand page start on odd PDF pages.
- The print cover is a separate single-page integrated spread, created from the exact Lulu template after the final interior page count/project options are known.

Primary sources: [Full Bleed instructions](https://help.lulu.com/en/support/solutions/articles/64000255584), [Interior Formatting: The Basics](https://help.lulu.com/en/support/solutions/articles/64000255590), [PDF Creation Settings](https://help.lulu.com/en/support/solutions/articles/64000255519), and [Upload a Custom Book Cover File](https://help.lulu.com/en/support/solutions/articles/64000282777).

## Current sales, language, geography, and business rules — 2026-10-04

- **Print language is not the eBook language rule.** Lulu Global Distribution print requires an eligible language using Latin characters; the live project creation tool shows the eligible choices. Confirm that Brazilian Portuguese is selectable on the exact print project and that its format is accepted before claiming eligibility. The current Global Distribution basics page explicitly separates this print rule from its English-only eBook rule.
- **eBooks:** Lulu Global Distribution requires English content in EPUB. PDF eBooks are Lulu Bookstore-only. Lulu Bookstore sales of an eligible uploaded eBook and a retailer's Global Distribution listing are separate channels and timelines.
- **Review and listing:** current Lulu Help states a one-time non-refundable fee of $4.99 / €4.99 / £4.99 for the first Global Distribution submission of a print book or eBook; revisions of published projects are exempt. It estimates retail listings can take at least 12 weeks, and retailer approval remains independent.
- **ISBN:** a free Lulu ISBN is available to a project eligible for Global Distribution. It identifies Lulu as publisher/imprint of record and cannot be moved to another publisher if the title leaves Lulu. Lulu says eligible U.S.-market royalty sales for Lulu-owned ISBN titles can be subject to U.S. withholding; own-ISBN revenue is treated differently. A personal tax outcome needs separate professional review.
- **Brazil/international fulfillment:** Lulu's shipping page, modified 2026-06-12, says its print facilities are in France, India, Australia, the UK, Canada, and the US; it routes to a nearby suitable printer where possible and does not let the customer choose the facility. Brazil is absent from the page's current exclusion list, which says all other countries can be served. Normal production is 3–5 business days before transit; checkout supplies an order-specific estimate. Customs duties/taxes may be charged to the recipient. eBook downloads are immediate.
- **Print price volatility:** Lulu's 2026 annual update notice (modified June 10) says print costs can rise or fall. Use the live calculator/checkout for current per-book costs, regional shipping, and any currency conversion.
- **News:** Lulu's Newsroom currently lists its January 9, 2026 CEO appointment press release and an August 31, 2026 third-party article on direct-to-reader sales. These are business/newsroom items; they do not themselves establish changes to book eligibility or production rules.

Live primary sources: [Global Distribution basics](https://help.lulu.com/en/support/solutions/articles/64000255456) (modified 2026-08-07); [print Global Distribution workflow](https://help.lulu.com/en/support/solutions/articles/64000255597-publishing-a-print-book-for-global-distribution) (modified 2026-08-07); [mandatory eBook requirements](https://help.lulu.com/en/support/solutions/articles/64000255463) (modified 2026-09-24); [shipping basics](https://help.lulu.com/en/support/solutions/articles/64000255307-shipping-the-basics) (modified 2026-06-12); [ISBN basics](https://help.lulu.com/en/support/solutions/articles/64000255457-isbn-the-basics) (modified 2026-08-06); [annual pricing update](https://help.lulu.com/en/support/solutions/articles/64000271603-annual-pricing-update) (modified 2026-06-10); [creator revenue guide](https://help.lulu.com/en/support/solutions/articles/64000262744-creator-revenue-guide) (modified 2026-03-25); [tax and withholding](https://help.lulu.com/en/support/solutions/articles/64000255468) (modified 2026-09-25); [Newsroom](https://www.lulu.com/newsroom) (checked 2026-10-04).

## Lulu Book Creation Guide

Key project rules:

- interior print file is a PDF containing the entire book interior, excluding the cover;
- use style-based formatting for consistency;
- Lulu's print-cover upload specifications set embedded-image resolution to at least 300 PPI and no more than 600 PPI;
- Lulu print workflows accept modern RGB/sRGB files and can also work with existing CMYK files;
- bleed is 0.125 in / 3.175 mm;
- US Trade trim is 6 × 9 in; with bleed the interior canvas is 6.25 × 9.25 in;
- exact cover templates are available after the interior/project specification is known;
- paperback spine width varies with page count;
- source print cover is a single integrated back + spine + front PDF;
- fonts must be embedded, transparencies flattened, and template/trim marks omitted from the uploaded final cover;
- a physical proof is strongly recommended before public sale.

For Retail Distribution-specific conflicts, use the stricter Retail Distribution Guide rule.

## Lulu Ebook Creation Guide

Key project rules:

- EPUB is the retail-distribution eBook format;
- PDF eBooks are sold through the Lulu Bookstore and are not retail-distribution files;
- EPUB must include navigable TOC/NCX behavior required by Lulu's distribution workflow;
- title and copyright information must match metadata;
- EPUB is reflowable: do not depend on physical page numbers, page geometry, headers, or footers;
- Lulu requires EPUBCheck v5 for Global Distribution EPUB validation;
- EPUBs must satisfy the applicable accessibility standard for Lulu/retailer publication;
- eBook cover is uploaded separately and is a flat front-cover image.

The current Mandatory Ebook Distribution Requirements page requires 612 × 792 px for Global Distribution EPUB cover art. Lulu Bookstore/direct ebook uploads use the broader current uploader limits (minimum 625 × 1000 px, maximum 10000 × 10000 px, RGB, ≤5 MB). The skill therefore keeps a higher-resolution canonical design master and creates channel-specific derivatives rather than forcing one cover profile onto every channel.

## Lulu Retail Distribution Guide

Key project rules:

- print Retail Distribution requires additional metadata and an ISBN;
- Lulu may provide a free ISBN or the publisher may use an owned ISBN;
- title, subtitle, author, and ISBN must match across metadata and publication files;
- print interior must include title and copyright pages; the copyright page includes the print ISBN;
- print Retail Distribution requires a physical proof of the most recently published version to be ordered, reviewed, and approved;
- retailers can supersede Lulu's minimums with their own current requirements;
- print cover is a single-page PDF and must use the specifications Lulu provides;
- Lulu Bookstore cover and Distribution cover can require different spine geometry;
- the Retail Distribution cover requires the correct 13-digit ISBN/EAN barcode, black on white and unobscured; current Lulu support pages publish differing barcode-size descriptions, so the exact live project/template/uploader is authoritative and the skill must not resize a user-supplied Lulu barcode from a stale hard-coded value;
- do not print a retail price on the cover by default;
- for Retail Distribution, omit spine text when the book has fewer than 100 pages;
- Global Distribution eBooks use EPUB and require the eBook ISBN on the copyright page;
- Global Distribution eBooks are English-only and EPUB-only; this does not make print Global Distribution English-only. Print uses eligible Latin-script languages shown in the live project builder;
- EPUB images are RGB and must remain legible;
- eBook cover is a flat 2D front cover and must match metadata.

## Lulu Retail Distribution Eligible Products

Use this document to confirm that a proposed trim/binding/ink/paper/finish combination is eligible for Retail Distribution. The US Trade 6 × 9 in format is included and is the default print format for this project unless a book explicitly requires another eligible format.

## Lulu US Trade template bundle

The supplied US Trade bundle contains starter cover/interior templates and Adobe PDF export presets. Use it for early composition and production setup only.

For a final print cover, the exact live Lulu project template generated from the locked interior/page count takes precedence over starter files.

## Precedence

When requirements differ:

1. live Lulu project/uploader requirement;
2. current Lulu Retail Distribution requirement for a distributed title;
3. current Lulu Book/Ebook Creation guide;
4. starter-template bundle/defaults;
5. house defaults in this skill.

Never weaken a stricter live or retail-distribution requirement because an older general guide is more permissive.

## v1.6.1 final-validation boundary

ISBN/barcode incorporation is activated only after the user explicitly supplies the current Lulu identifier source and, for print, the barcode asset. Pending Ace/ISBN/barcode/proof/platform inputs do not suppress complete editorial delivery. Final validation updates regenerate the complete package; only an exact candidate with all applicable gates passed receives the `-lulu-RTP.zip` suffix.
