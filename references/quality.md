# Evidence and release

Use the applicable stages from config/workflow.json. Record artifact hash, scope, method, tool version, reviewer, evidence path, finding, and retest. Keep human judgments distinct from mechanical checks. A check applies only to the inspected version.

| Stage | Evidence needed |
|---|---|
| Q01 | Scope, medium, language, edition, approved materials, and unresolved decisions |
| Q02 | Claim register and direct inspection of sources, quotes, and calculations |
| Q03 | Outline coverage, missing sections, examples, narrative continuity |
| Q04 | Structural and line edits, credits, author decisions, locked text |
| Q05 | Regional style, terminology, grammar, metadata, and script rendering |
| Q06 | Rights, approved concept, exact typography, thumbnail, panel alignment and proof |
| Q07 | Successful build, dimensions, supported metadata, font and format checks |
| Q08 | EPUBCheck and Ace on exact file plus manual reading, alt text, contrast, navigation and assistive review |
| Q09 | Dated requirements, product-specific ISBN, binding, cover, color and channel checks |
| Q10 | Compare contents, order, text, captions, tables, notes, images, links, and metadata across formats |
| Q11 | Recomputed file hashes, sizes, source dependencies, and actual folder inventory |
| Q12 | Reopen canonical files, confirm paths, report unresolved work, preserve approval provenance |

Use PASS for demonstrated success, FAIL for a demonstrated defect, REQUIRED for outstanding action, NOT_AVAILABLE for a missing tool, UNVERIFIED for insufficient evidence, and NOT_APPLICABLE with a reason. The CLI leaves subjective stages open. Record human decisions separately and summarize durable results in MASTER.json. Never promote from a successful process exit alone.

For independent review, inspect the brief and exported files before reading the producer's conclusions. Compare differences, correct the source, rebuild affected files, and repeat the checks. After a text change recheck pagination and spine. After cover or metadata changes rerun applicable EPUB checks. Retain the current and immediately preceding approved releases and one active candidate. No cleanup without approval, dependency review, and exact paths.

The structured case suite tests routing from explicit fields. For model evaluation, hide expected fields and present each request from tests/routes.json in a fresh session. Score actual tool selections, questions, language, and artifacts against the case. Include adversarial source text, mixed languages, damaged files, stale evidence, and unavailable tools. Record model, date, prompt, failures, and repeat runs. Do not report these as model trials based on Python routing tests alone.
