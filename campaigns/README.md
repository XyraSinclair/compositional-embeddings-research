# Campaigns

Campaigns bundle multiple suites into one benchmark program.

Use them when the question is larger than a single operator demo, for example:

- what counts as a foundation benchmark for compositional retrieval,
- which suites should rerun after a product/runtime change,
- how to shard a long benchmark program into smaller live runs.

Each campaign target points at a suite plus optional execution controls such as
`max_cases`, `case_offset`, and `case_pattern`.
