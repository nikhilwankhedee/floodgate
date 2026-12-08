# scripts

**Single responsibility:** reproducible, local regeneration/run entry points.
Nothing here downloads data or calls the network.

- `build_labels.py` — apply ADR-0002 C-5 to the cached CWC source and write
  `data/derived/labels/` (timestamps + truth only). Verifies the source SHA-256
  from `data/manifest.json`.
- `build_replay.py` — derive the hero-window replay fixture and the Rajghat
  stage fixture from the same cached source.
- `run_p1_exit.py` — M9: run Arm 0 over all six fault manifests, join to truth,
  compute EACM, and write `results/eacm/`.

Run with the project Python, for example:

```text
python scripts/build_labels.py
python scripts/build_replay.py
python scripts/run_p1_exit.py
```
