# FloodGate data

**Rule:** raw source data is not committed. Only `data/README.md`,
`data/manifest.json`, and `data/derived/labels/` are tracked. `data/derived/labels/`
contains timestamps and a truth enum only — no raw CWC stage values.

- `data/cache/` holds the local, git-ignored copy of the frozen source used to
  regenerate labels and replay fixtures.
- `data/manifest.json` records the source URL, byte size, SHA-256, fetch date and
  the `data_version` string carried by every result file (T-CLAIM-01).
- `data/derived/labels/` is the committed, regenerable label table.

Regenerate labels:

```text
python scripts/build_labels.py --source data/cache/rwl_tel_hr_cwc_003_2021_2025.csv
```

The script refuses to invent numbers: if the source is absent it exits with the
expected path and SHA-256.
