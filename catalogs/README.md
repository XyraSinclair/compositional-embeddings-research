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

This keeps benchmark definitions readable while allowing very large matrices.
