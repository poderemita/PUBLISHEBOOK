# Exact-artifact release evidence

`package_delivery.py` enforces complete EPUB/DOCX delivery independently of publication readiness. Missing ISBN or external review permits a complete candidate with both readiness flags false.

`validation_evidence` maps each gate to `{ "path": "relative/project/report.json", "sha256": "report hash" }`. Paths are relative to the project containing `Lulu/`; reports stay outside final delivery. Each report contains `gate`, `status`, `result` with its actual check result/status, and an `artifacts` mapping of every current EPUB, DOCX, channel-cover product and semantic source path to SHA-256. Bind the whole review set conservatively; never copy a stale PASS onto changed artifacts.

Required gates: `epubcheck`, `ace`, `reading`, `typography`, `docx`, `editorial_parity`, `cover`, `human_reading`, `human_accessibility`, `metadata_review`, `lulu_preview`, `upload_profile`. Each channel also requires `platform_bookstore` or `platform_global_distribution`, respectively. Global Distribution also requires `isbn`, with a valid assigned EPUB ISBN in the semantic source. Human/platform attestations include `reviewer`, `reviewed_at` and `review_notes`. The Ace envelope also names `ace_report_file` relative to project root; the validator independently ingests its hash-bound `ace-run.json` and EARL report.

Reports provide traceability, not cryptographic proof that a human performed a review. Create attestations only from actual review evidence. An accessibility declaration needs human review of alternatives, navigation, reading order and table meaning in addition to Ace. Do not convert an automated accessibility pass into a full conformance claim.

Compute channel readiness with `ebook_delivery_contract.evidence_readiness(title_dir, master)`. `submission_ready` and `RTP_READY` require both configured channels to be ready. Retailer acceptance, publication and payment remain distinct external states; RTP is not a claim that the book is already published. No print/proof gates apply.

The integrated QA report records component results and exact input hashes. It does not create human attestations or mark platform preview complete. When reusing prior evidence for unchanged bytes, verify the original report hashes and provenance; do not manufacture new reviews.
