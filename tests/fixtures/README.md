# tests/fixtures

**Rule:** fixtures are local, deterministic, and committed; no test performs
network I/O.

- `replay_nominal.jsonl` — P0 synthetic 18-row replay used by the safety spine.
- `sentinel_cases.jsonl` — ADR-0001 classification cases.
- `compound_replay.jsonl` — derived 2024-09-16..2024-09-19 hero-window replay
  (seven stations, one row per station-hour, `null` for missing hours).
  Regenerate with `python scripts/build_replay.py`.
- `rajghat_1_stage.jsonl` — derived full Rajghat_1 stage series (event_time,
  value) used to prove the ADR-0002 C-5 7 warning / 6 danger episode count.
  Regenerate with `python scripts/build_replay.py`.

Both derived fixtures come from the frozen CWC source recorded in
`data/manifest.json` (SHA-256 `bbf85bb1…ca1ae`). They are derived artifacts, not
a second source of truth.
