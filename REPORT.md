# Embedding Retrieval Report

This is the living synthesis report for the repo.

It should answer one question cleanly:

What can we currently say, with evidence, about compositional embedding
retrieval?

## Current High-Confidence Claims

- Definition-style handles usually beat bare keyword handles.
- Weighted mixing is a real retrieval-steering primitive.
- Single-axis debiasing can work for "X but not Y" retrieval.
- Contrastive axes can isolate useful discriminative directions when the poles
  are well chosen.

## Current Fragile Claims

- Tone and style are queryable, but the signal is weak and heavily confounded by
  topic.
- High-overlap debiasing can help, but it can also narrow the query into a
  distorted residual.
- Deep composition chains are not yet a generally trustworthy workflow.

## Current Negative or Unsupported Claims

- We should not claim that `debias_removed_fraction` is a faithful energy or
  `R^2` diagnostic unless the live runtime actually behaves that way.
- We should not claim support for helpers that are not callable on the public
  surface.
- We should not speak as if embedding composition is a robust semantic calculus.

## How This Report Gets Updated

- New experiments land in `experiments/suites/`.
- Multi-suite benchmark programs land in `campaigns/`.
- Live results land in `artifacts/runs/` and `state/research.sqlite`.
- Claims are promoted or downgraded through `claims/`.
- This report is revised only when the evidence bar in `docs/methodology.md` is
  met.

## Immediate Open Questions

- Which emotional or stylistic directions are actually queryable at useful
  precision?
- When do centroids outperform sentence handles?
- How much of the definition-handle effect survives wording ablation?
- Which diagnostics predict failure before a human looks at the results?
- What is the simplest baseline that each fancy operator must beat?
- When does explicit normalization matter enough to survive judged evaluation?
- How fast do deeper composition chains degrade?
