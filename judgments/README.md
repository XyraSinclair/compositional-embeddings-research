# Judgments

Judgment files are human-edited scoring sheets produced by:

```bash
cer init-judgments <run_id> --out judgments/<run_id>.json
```

Then ingested with:

```bash
cer ingest-judgments judgments/<run_id>.json
```

The purpose is to turn top-k inspection into explicit evidence:

- relevant or not,
- undesired-topic contamination or not,
- short note for ambiguous cases.
