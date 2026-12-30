# lulu-ebooks 3.3.2

2026-11-25: Reports local editorial delivery and each channel's status independently while preserving the shared EPUB and the aggregate readiness contract.

# 3.3.1

2026-10-31: Align `VERSION` and README with the release already declared by `SKILL.md` and `DISTRIBUTION.json`. This entry records metadata reconciliation; it does not claim a new workflow behavior.

# 3.3.0

Changed the EN-US Lulu final delivery to one canonical EPUB shared by Bookstore and Global Distribution, one editable DOCX, and distinct channel cover images where profiles require them. Removed EPUB replicas from the contract, intermediate package builder, fixtures and release checklist; the final validator rejects duplicate or unregistered EPUBs. Existing approved channel covers and channel readiness gates are preserved.

# 3.2.0

Added one Lulu command entrypoint (`scripts/lulu.py`) and one skill-owned workflow/quality configuration (`config/quality-control.json`). The controller routes skill checks, EPUB/DOCX build, integrated QA, and package validation to existing internal modules. Clarified that scripts are not generated in book delivery directories and that detailed platform rules remain in their specialized configs.

# 3.1.2

Restart independent numbered lists explicitly; audit numbering in DOCX QA. Require native render review and proportional cover derivatives.

# 3.1.1

Integrated exact editorial parity for EPUB/DOCX, ISBN omission/consistency checks, internal-cover source binding and DOCX description propagation.

# 3.1.0

Complete eBook contract, evidence-bound readiness, integrated EPUB/DOCX QA, PDF-free typography, converter profiles, official-rule provenance and negative regressions.

## 3.0.0

User-requested eBook-only scope: DOCX and EPUB for Bookstore and Global Distribution. Removed PDF/print delivery defaults and print-proof/barcode gates; updated final channel organization, replica integrity enforcement, build and package entrypoints, template and schema. Official Lulu FAQ/requirements checked 2026-10-18.

## 2.1.5

Stable canonical paths for all artifact formats; bounded retention; no automatic full snapshots or lock-driven filename variants; dependency-aware cleanup and package regression controls.

# lulu-ebooks 2.1.4

2026-10-17: Defined two-release retention for approved editions, a separate single active candidate, and canonical JSON records for release history and technical configurations. Added exact cleanup and anti-duplication rules.

# lulu-ebooks 2.1.0

2026-10-04: Reconciled Lulu's current print and ebook distribution rules by language. Print Global Distribution uses the eligible Latin-script languages shown in Lulu's live project builder; ebook Global Distribution remains English-only and EPUB-only. Added current Brazil shipping, production-time, ISBN, fee, tax, and retailer-timing distinctions, plus dated official source links. Updated the market-specific profile and release inventory.

# lulu-ebooks 2.0.0

2026-10-02: Native skill maintenance approved by the owner. Removed owned persistent learning/memory services, consolidated native installation, updated scoped entrypoints and resources, added exact distribution checks and on-request atomic export. Domain-specific controls remain applicable to their requested deliverables. The reliability auditor additionally calibrates heuristic candidates and dependencies.
