# Brazilian Portuguese compatibility production

Read [platform rules](platform-standard.md), [semantic source](book_schema.md), [typography](format_rules.md), and [accessibility](accessibility.md). Work in a separate candidate directory. Validate the existing project schema before rendering. From this adapter directory use python scripts/clube.py --help to inspect the contract.

- check runs maintenance validation.
- build book.json --out-dir STAGE --formats pdf epub docx generates selected candidates. Add --print-interior when distribution.print.format is configured. Recheck trim and pagination. Specialized PDF/X verification remains separate.
- qa book.json --artifact epub=FILE --artifact docx=FILE --json-out REPORT inspects exact files. Use --ace-report epub=DIR for matching Ace evidence only. Inspect both the report and its hashes. Retain original reports.
- deliver --title-dir TITLE validates the existing folder without creating an archive. See [delivery organization](delivery-organization.md).

Check final text and actual rendering, including credits, localized edition statement, ISBN, contents, chapter order, lists, tables, notes, and the last page. Verify effective resolution, cover panels, safe zones, color profile, and barcode space against the final template. Reject unsupported readiness claims. Keep print, reading PDF, EPUB, and DOCX decisions separate. Any relevant change invalidates prior evidence.
