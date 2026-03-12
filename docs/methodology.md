# Methodology

This repo treats compositional embedding research as an empirical science
project, not as an aesthetics exercise.

## Core Rules

1. Live behavior outranks local theory.
2. Every strong claim must beat a simpler baseline.
3. Counterevidence is first-class and should remain in the repo.
4. Exact handles, SQL, and raw outputs must be replayable.
5. A diagnostic number does not count as evidence unless it predicts retrieval
   behavior.

## Evidence Tiers

### Tier 0: Anecdote

- one run,
- no explicit baseline,
- plausible-looking results.

Use only for internal ideation.

### Tier 1: Replicated live behavior

- public or production-equivalent surface,
- exact artifacts logged,
- explicit before/after comparison,
- repeated across multiple concept families.

Use for careful internal product decisions.

### Tier 2: Measured advantage

- judged top-k quality,
- operator beats a simpler baseline,
- failures are documented,
- multiple task families.

Use for strong public claims.

### Tier 3: Durable primitive

- survives runtime changes,
- semantics match docs,
- regression checks exist,
- failure warnings are productized.

Use for core product positioning.

## Benchmark Families

Every serious report should include these families:

1. Definition vs keyword.
2. Definition wording ablation.
3. Centroid versus definition.
4. Weak-control debias.
5. High-overlap debias.
6. Tone vs topic.
7. Axis collapse.
8. Simpler-baseline challenge.
9. Queryable-vibes sweep.
10. Normalization ablation.
11. Composition-chain stress.
12. Judged adjudication loops.
13. Multi-suite campaign reruns after runtime changes.

## Minimum Recorded Fields

For each case:

- suite ID,
- case ID,
- question,
- handles and texts,
- final SQL,
- raw result JSON,
- top-k human judgment when available,
- notes on failure or ambiguity.

For judged runs, initialize a scoring sheet with `cer init-judgments` and ingest
it with `cer ingest-judgments` so the evidence becomes queryable rather than
remaining a loose note.

For larger benchmark programs, define a campaign under `campaigns/` and execute
it with `cer run-campaign` so the exact suite set and execution controls remain
versioned and replayable.

## Metrics We Actually Care About

- judged relevance at top-k,
- undesired-topic rate at top-k,
- overlap between baseline and transformed retrieval,
- stability across reruns,
- whether a human can explain what changed,
- whether the operator beats a simpler alternative.

## Negative Result Policy

If an operator:

- does not beat a simpler baseline,
- collapses under mild parameter changes,
- depends on diagnostics that are semantically unstable,
- or only works for one cherry-picked concept family,

then the claim should be downgraded rather than marketed harder.
