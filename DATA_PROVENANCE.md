# Data provenance

## Source

| Field | Value |
|---|---|
| Dataset | Udacity A/B test course dataset (the canonical "new page didn't help" experiment) |
| Mirror used | [`ab_data.csv` @ github.com/30lm32/ml-ab-testing](https://github.com/30lm32/ml-ab-testing) |
| Raw rows | 294,478 |
| Columns | `user_id`, `timestamp`, `group`, `landing_page`, `converted` |
| Raw size | 16,196,412 bytes |
| SHA256 | `2be2d4441ccc51c329b305958d9fc0f9a8725a76b8affc269da29fae7eece3f5` |
| PII | None — `user_id` is an opaque integer; timestamps are exposure times, not personal data |

## How it is obtained

The raw CSV is **not committed to this repository** (`data/raw/` is
git-ignored). On first run the loader downloads it from the mirror above and
caches it byte-for-byte; every subsequent read — fresh download or local
cache — is verified against the pinned SHA256 in
`src/data_loader.EXPECTED_SHA256`, and a mismatch raises instead of
silently analyzing a changed file.

To fully pin the analysis, the digest can be reproduced locally:

```bash
sha256sum data/raw/ab_data.csv
# 2be2d4441ccc51c329b305958d9fc0f9a8725a76b8affc269da29fae7eece3f5
```

## Licensing / use

The dataset originates from Udacity's public course materials and is
redistributed by the mirror above; no explicit license accompanies it. It is
used here for education/portfolio demonstration under fair use, unmodified
in content (the analysis pipeline drops and derives rows, but never edits
the raw file). This repository licenses its **code** (MIT) and claims no
rights over the underlying data.

## Processing applied

`src.data_loader.clean_ab_data` performs and accounts for every step:
294,478 raw → 3,893 group/landing_page mismatches dropped → 1 duplicate
user dropped → 290,584 analyzed. `derive_segments` then adds two
timestamp-derived boolean columns (`is_weekend`, `is_business_hours`). The
processed parquet is a local cache under `data/processed/` and never leaves
the machine. Regenerate every README figure with
`python scripts/compute_findings.py`.
