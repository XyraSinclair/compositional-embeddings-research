# Compositional Embeddings Research

Evidence-first research infrastructure for compositional embedding retrieval.

This repo is for building a serious, continuously updated record of what
embedding-space operations actually work, where they fail, and what claims are
defensible in public.

The target is not a gallery of clever demos. The target is a durable research
program that can survive 100,000+ experiment runs, preserve counterevidence,
and keep a living report honest.

## Why This Exists

We now have unusually low-friction access to a large public corpus through
Scry's SQL + embedding surface. That makes it possible to do something most
embedding discussions never do:

- run the same hypothesis across many concept families,
- log exact handles, SQL, and top-k outputs,
- compare fancy composition against simpler baselines,
- keep negative results instead of hiding them,
- converge toward a public claim register grounded in replayable evidence.

## Research Questions

This repo is explicitly designed to answer questions like:

- Do sentence definitions beat keyword handles?
- When does normalization matter, and when is it noise?
- Which "vibes" are queryable as stable directions and which are not?
- Which compositional operations are highest leverage?
- When does debiasing help, and when does it quietly destroy intent?
- Are centroids, contrastive axes, or sentence handles better for a given task?
- Which diagnostics are genuinely informative, and which only look scientific?

## Current Output Surfaces

- `REPORT.md` - living public-facing synthesis
- `claims/` - machine-readable claim register
- `hypotheses/` - hypothesis registry
- `experiments/suites/` - replayable experiment suites
- `artifacts/runs/` - raw run artifacts (gitignored)
- `state/research.sqlite` - local run index (gitignored)

## Quick Start

```bash
cd ~/Documents/compositional-embeddings-research
python3 -m pip install -e .
cer validate experiments/suites/definition_vs_keyword.json
cer expand experiments/suites/definition_vs_keyword.json
cer run experiments/suites/definition_vs_keyword.json --max-cases 2
cer summary
cer init-judgments 20260312T031149Z__definition_vs_keyword --out judgments/example.json
cer render-report --out reports/generated/latest.md
```

Auth behavior:

- If `EXOPRIORS_API_KEY` is set, the runner uses it.
- Otherwise it falls back to the public Scry key:
  `scry_public_readonly_v1_2026`.

This keeps the repo runnable for low-friction public experiments while still
supporting richer private-key workflows.

## CLI

`cer validate <suite.json>`
- Validate and expand a suite spec.

`cer expand <suite.json>`
- Print the expanded case IDs and descriptions without running them.

`cer run <suite.json>`
- Execute a suite against the live Scry API, persist exact artifacts, and index
  the run in SQLite.

`cer init-judgments <run_id> --out judgments/file.json`
- Create a human-editable scoring template from a recorded run.

`cer ingest-judgments judgments/file.json`
- Import completed judgments into SQLite so reports can use them.

`cer summary`
- Show recent suite runs and case outcomes.

`cer render-report`
- Render a lightweight markdown summary from the SQLite run index.

## Repo Layout

```text
claims/                 claim register
catalogs/               file-backed variable sources for large sweeps
docs/                   methodology and research protocols
experiments/suites/     replayable experiment definitions
hypotheses/             hypothesis register
judgments/              human scoring sheets
schemas/                JSON schemas for the registries
src/                    lightweight Python runner and storage code
tests/                  stdlib test suite
REPORT.md               living synthesis report
```

## Design Principles

- Evidence beats rhetoric.
- Counterevidence is first-class.
- Fancy operators must beat simpler baselines.
- Live product behavior matters more than local intent.
- Every claim should be traceable to raw artifacts.
- Negative results should remain legible in the public record.

## Near-Term Priorities

1. Build out benchmark families for definition-vs-keyword, weak-control
   debias, high-overlap debias, tone-vs-topic, and axis collapse.
2. Add adjudication workflows for human scoring of top-k outputs.
3. Grow the claim register from a handful of seed claims into a durable public
   evidence ledger.
4. Add large experiment matrices that can sweep concept families, corpora,
   operators, and diagnostics exhaustively.
5. Keep turning raw run artifacts into adjudicated evidence rather than vibes.
