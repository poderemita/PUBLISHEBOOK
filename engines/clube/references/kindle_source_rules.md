# Kindle DOCX source rules

The DOCX output is a clean reflowable source for Kindle Create, not a print manuscript.

## Structure

Use semantic Word styles. Chapter titles are Heading 1; subsections are Heading 2/3; body prose uses Normal. Preserve rich emphasis, lists, code, tables, bookmarks, hyperlinks and notes with native structures whenever possible.

## Notes

Footnotes/endnotes are generated as real OOXML notes rather than visually faked superscripts and paragraphs. After generation, render the DOCX and verify that note references and note text appear correctly.

## Navigation

Do not build a print-style contents list containing page numbers. A visible contents section may use semantic links/titles, while Kindle Create handles Kindle navigation downstream.

## Layout

Do not depend on physical page dimensions, exact line breaks, headers/footers, Word page numbering, floating text boxes, facing pages, or multiple body columns.

## Images

Keep images inline, proportionally scaled and supplied with meaningful alt text when informative.

## Tables and code

Use native Word tables for data. Keep them narrow enough to survive reflow. Use a dedicated monospaced code style with safe wrapping.

## Final Kindle step

This skill stops at DOCX. Import the DOCX into Kindle Create, review detected chapters/navigation and visual behavior, then export KPF only if KPF is desired.
