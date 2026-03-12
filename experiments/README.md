# Experiments

This directory holds replayable suite specs.

## Suite Shape

Each suite is a JSON file with:

- suite metadata,
- a variable grid,
- one or more case templates,
- handle text templates,
- SQL templates.

The runner expands the cartesian product of the variables, renders the handles
and SQL, stores unique public-compatible handle names, executes the cases, and
logs exact artifacts.

## Design Intent

This repo should be able to scale from:

- a two-case smoke test,
- to thousands of matrix-expanded cases,
- to large benchmark sweeps across corpora, vibes, operators, and baselines.

The current suite format is intentionally simple enough to diff and review by
hand.

When many suites belong to one benchmark program, bundle them under
`campaigns/` instead of relying on shell history as the source of truth.
