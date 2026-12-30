# Task — Developmental Compression Edit

Use this task for long-form nonfiction that is structurally complete enough for developmental editing and where the goal is to improve idea density, causal clarity, reading momentum, and editorial authority without weakening the book.

## Gate rule

> Never remove a central idea merely to reduce length. Every cut must eliminate redundancy, improve causality, merge overlapping structures, or replace several weaker examples with a stronger example that performs more intellectual work.

Compression percentage is an outcome, never a success criterion.

## 1. Resolve the manuscript promise

Write down before editing:

- target reader;
- central question;
- central thesis;
- primary framework(s);
- chapter-level claims needed to support the thesis;
- material caveats/boundary conditions;
- reader decisions or transformations the book must enable.

These are the intellectual lock. A shorter manuscript that weakens them fails the task.

## 2. Run current commercial benchmark research

When web research is available, identify 3–7 current comparison titles matched to this manuscript's **actual subject and reader promise**.

Use publisher, author, or rights-holder sources to verify commercial claims. Record current edition/page facts only when supported. Do not use transient marketplace rank as proof of bestseller status.

Create a Benchmark Evidence Record for every comparison:

| Field | Required |
|---|---|
| Title / author | Yes |
| Subject fit | Yes |
| Source + date checked | Yes |
| Commercial evidence | Yes, or `UNVERIFIED` |
| Organizing principle/framework | When documented |
| Structural lesson | Yes |
| Decision | `ADOPT`, `ADAPT`, or `REJECT` |
| Rationale | Yes |

Study architecture, not prose. Never copy distinctive wording, anecdotes, proprietary examples, or a competitor's structure mechanically.

If live research is unavailable, record `Commercial benchmark: NOT_AVAILABLE` and proceed from manuscript evidence without inventing current facts.

## 3. Establish baseline metrics

For EPUB input, run:

```bash
python scripts/developmental_compression_audit.py book.epub \
  --json dce-before.json \
  --md dce-before.md
```

Use the metrics as diagnostics only. Contextual reading remains authoritative.

Inspect at minimum:

- word distribution by chapter;
- one-sentence and micro-paragraph rates;
- headings/list/question density;
- repeated sentence starters and rhetorical constructions;
- high chapter-to-chapter similarity;
- repeated definitions;
- overlapping frameworks;
- repeated examples demonstrating the same mechanism;
- drafting scaffolding and production/meta language.

## 4. Build the compression map

For every candidate change, classify it:

- **KEEP** — unique idea, evidence, caveat, mechanism, or signature example;
- **MERGE** — overlapping passages become one stronger causal unit;
- **COMPRESS** — retain the idea with less scaffolding;
- **REMOVE** — adds no new mechanism, evidence, boundary condition, or implication;
- **REPLACE EXAMPLES** — several weaker cases become one higher-leverage example;
- **REORDER** — idea is sound but causal sequence is weak.

Every material cut must be explainable under at least one DCE test: redundancy, causality, framework consolidation, example leverage, scaffolding, or boundary-condition preservation.

## 5. Edit for causal movement

Prefer, where appropriate:

**situation/tension → principle → mechanism → evidence/example → implication/decision**

Do not force this template on every chapter. It is a diagnostic for escaping repetitive structures such as definition → list → questions → example → caveat → restated definition.

Preserve the author's terminology, intellectual signatures, technical precision, and characteristic distinctions.

## 6. Protect technical truth

Do not cut:

- legal/regulatory caveats that change validity;
- measurement/statistical limitations that change interpretation;
- safety or risk boundaries;
- cross-border distinctions that materially alter the recommendation;
- necessary evidence supporting a non-obvious conclusion.

Technical writing becomes better by becoming more exact, not by becoming generic.

## 7. Remove production-language residue

Reader-facing prose must not sound like an internal research/editing report. Remove or rewrite production-language residue unless it is genuinely part of the subject.

Examples include references to the manuscript, corpus, research pipeline, automated checking, internal source notes, editorial lock, or how the conclusion was assembled. State the substantive conclusion directly.

## 8. Re-audit and contextual review

After editing, re-run the audit and compare before/after. Then read every edited chapter contextually.

Explicitly inspect for:

- broken transitions;
- orphaned phrases such as “the following:” after a removed list;
- headings with insufficient content;
- missing framework dimensions;
- examples cut so far that conclusions become unsupported;
- accidental repetition introduced by merging;
- loss of author voice;
- process-language residue.

## 9. Continue blocking release QA

After DCE:

1. Editorial Language QA / contextual copyedit.
2. Semantic preflight.
3. EPUB build/structural validation.
4. Official EPUBCheck when required.
5. Reading Experience QA.
6. Distributor release QA for the selected profile.

Do not report DCE success because a target word count was reached. Report what structural problems were resolved and give the final reduction only as a secondary outcome.
