# Developmental Compression Edit

## Purpose

The Developmental Compression Edit (DCE) is a developmental-editing gate for long-form nonfiction. Its purpose is to increase idea density, causal clarity, reading momentum, and structural coherence without reducing a book merely to make it shorter.

The governing rule is:

> **Never remove a central idea merely to reduce length. Every cut must eliminate redundancy, improve causality, merge overlapping structures, or replace several weaker examples with a stronger example that performs more intellectual work.**

Compression is a consequence of better architecture, not the objective by itself.

## Agnostic behavior

DCE is book-specific. Do not apply a fixed reduction target, chapter length, heading count, list density, or bestseller template across books.

A book may need:

- no meaningful reduction;
- paragraph consolidation only;
- removal of repeated explanations;
- fewer headings or micro-sections;
- fewer diagnostic questions;
- merging of overlapping frameworks;
- replacement of several disposable examples with one durable case;
- reordering for stronger causality;
- substantial developmental compression.

The intensity must follow the evidence found in that manuscript.

## Real-time commercial benchmark

When web research is available, research **3–7 commercially successful or category-defining books** close to the book's actual subject and reader promise before substantive compression. Treat this as a required DCE input for a serious release, not optional inspiration. Re-run the benchmark when the manuscript's subject, edition context, or market has materially changed.

Prefer official publisher, author, or rights-holder sources for facts such as:

- edition and page count;
- documented bestseller status;
- documented sales milestones;
- named frameworks or organizing principles;
- table-of-contents architecture when legitimately available;
- how the publisher/author describes the book's central promise.

Do not infer bestseller status from transient marketplace rank or search-engine visibility. If the commercial status cannot be verified, describe the book only as a relevant comparison title.

The benchmark is used to study **architecture**, not imitate prose. Appropriate comparison dimensions include:

- number of central frameworks the reader must remember;
- relationship between chapters and the central thesis;
- ratio of explanation to example;
- how often the author re-establishes the same premise;
- use of narrative cases versus disposable hypotheticals;
- heading and list density;
- chapter progression and causal sequencing;
- how a complex domain is made cognitively simple without becoming simplistic.

Never copy another author's language, distinctive expression, anecdotes, proprietary examples, or structure mechanically. Bestseller comparison is evidence for editorial judgment, not a style-transfer instruction.

### Benchmark Evidence Record

For each comparison title, record:

- title and author;
- why it is comparable to this manuscript's subject and reader promise;
- source URL or source reference and date checked;
- the exact commercial evidence available (for example publisher-labeled bestseller status or documented copies sold);
- current edition/page count when useful;
- central organizing principle or framework, when officially documented;
- the structural lesson relevant to this manuscript;
- `ADOPT`, `ADAPT`, or `REJECT`;
- rationale explaining why the lesson does or does not fit this book.

Do not treat page count as a target. Do not average bestseller lengths and force the manuscript toward that number. The benchmark exists to reveal editorial options: idea hierarchy, cognitive load, example leverage, causal progression, and the amount of scaffolding required for the reader.

If live research is unavailable, write `Commercial benchmark: NOT_AVAILABLE` and continue with manuscript-internal developmental evidence. Never silently substitute remembered sales figures or stale ranks.

## Baseline audit

Before editing, create a measurable baseline. Use `scripts/developmental_compression_audit.py` on an EPUB when available and supplement it with contextual reading.

Review at least:

- core word count and chapter distribution;
- paragraph length and one-sentence paragraph rate;
- headings per 1,000 words;
- list items per 1,000 words;
- question density;
- repeated sentence openers and rhetorical constructions;
- chapter-to-chapter lexical similarity;
- repeated or near-duplicate explanations;
- repeated definitions of the same term;
- multiple frameworks that solve the same decision problem;
- examples that repeat the same mechanism;
- process/meta language that discusses the manuscript, corpus, research pipeline, internal tooling workflow, or editorial production instead of developing the reader-facing argument.

Mechanical metrics are diagnostic signals. They do not authorize edits by themselves.

## Claim and framework lock

Before substantive cuts, identify the book's non-negotiable intellectual structure:

1. Central thesis.
2. Primary framework(s).
3. Chapter-level claims needed to prove or develop the thesis.
4. Definitions and distinctions that must remain stable.
5. Evidence, caveats, and examples whose removal would weaken accuracy.
6. Reader transformations or decisions the book must enable.

A compression edit fails if the shorter manuscript is easier to read but less true, less useful, less differentiated, or less capable of supporting the book's central conclusion.

## Compression tests

A candidate cut or merge should pass at least one of these tests.

### Redundancy test

Remove or merge material when the same claim has already been established and the later passage adds no new mechanism, evidence, boundary condition, or implication.

### Causality test

Prefer a sequence in which one idea creates the question that the next idea answers. Merge explanatory fragments when doing so makes the causal chain more visible.

### Framework consolidation test

If several named tools or frameworks classify the same decision using overlapping dimensions, decide whether one can become the canonical framework and the others can become applications, variants, or short lenses.

### Example leverage test

A strong example can replace several weaker examples when it demonstrates the same mechanisms and can be reused later in the book. Prefer examples with enough specificity to be memorable and enough breadth to illuminate more than one concept.

### Scaffolding test

Remove scaffolding that was useful during drafting but is no longer necessary for the reader: repeated chapter previews, repeated recaps, excessive rhetorical questions, meta-explanations of what the book will do, and headings that merely label the next paragraph.

### Boundary-condition test

Do **not** cut a passage simply because it qualifies a claim. Preserve caveats that materially change when the advice is valid, especially in legal, financial, regulatory, safety, measurement, statistical, or cross-border contexts.

## Preferred chapter movement

Avoid forcing every chapter into one formula, but strong business/technical nonfiction often benefits from a movement such as:

**situation or tension → principle → mechanism → evidence/example → implication/decision**

This structure is stronger than repeatedly using:

**claim → definition → contrast → question list → checklist → example → caveat → restated claim → preview of next chapter**

Use this as a diagnostic contrast, not a mandatory template.

## Voice preservation

Compression must preserve the author's intellectual signatures: preferred distinctions, causal reasoning, terminology, degree of technical precision, and characteristic way of seeing the problem.

Do not "simplify" by replacing precise domain language with generic self-help language. Technical quality means correct use of the field's terminology and reasoning, not teaching platform操作 or adding procedural detail for its own sake.

## Process-language cleanup

Reader-facing prose should not sound like a production report. Unless the subject itself genuinely requires the term, rewrite language such as:

- "the corpus behind this book";
- "used in the manuscript";
- "the underlying research synthesis";
- "checked at manuscript lock";
- "as the manuscript moves into editing";
- descriptions of automated checking, source-processing pipelines, or internal editorial stages.

State the substantive conclusion directly. Preserve legitimate terms such as automation, research, verification, corpus, library, manuscript, or editorial when they belong to the subject being discussed (for example, a publisher's editorial system or a ghostwriter's manuscript).

## Post-edit verification

After DCE:

1. Re-run the DCE audit and compare before/after metrics.
2. Read every edited chapter contextually; metrics cannot detect broken transitions or lost list content.
3. Search for orphaned introductions such as "the following:" or "include:" when the expected list was removed.
4. Verify that named frameworks still contain enough mechanism to be useful.
5. Verify that examples were not cut so aggressively that conclusions appear unsupported.
6. Re-run contextual copyediting and the Editorial Language QA Gate.
7. Re-run semantic preflight, EPUB build, structural validation, EPUBCheck, and reading-experience QA.

Report the achieved reduction only as an outcome. Never claim success because a target percentage was reached.
