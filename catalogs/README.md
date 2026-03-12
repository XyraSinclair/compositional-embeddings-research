# Catalogs

Catalogs are file-backed variable sources for large experiment matrices.

Use them when a suite should sweep many:

- concepts,
- vibes,
- views,
- manually curated composition pairs.

Suites can load a variable from JSON with:

```json
"vibe": {"from_json": "../../catalogs/vibes.json"}
```

Catalog loading also supports simple slicing controls:

```json
"view": {
  "from_json": "../../catalogs/views.json",
  "ids": ["high_score_posts"],
  "offset": 0,
  "limit": 1
}
```

This keeps benchmark definitions readable while allowing very large matrices,
campaign shards, and controlled reruns without copying catalog files.
