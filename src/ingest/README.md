# src/ingest

**Single responsibility:** turn a local CWC replay stream into validated records
with the ADR-0001 sentinel rule applied.

- `sentinel.py` — ADR-0001: blank/non-numeric/`0.0`/`< -10.0 m` → MISSING,
  everything else finite → VALID. Missing is `None`, never zero.
- `replay_reader.py` — read NDJSON or a JSON array from disk; write NDJSON with
  LF endings. No sockets, no downloads.

**P1 status:** implemented. Network staging is a one-time, out-of-band data
step documented in `docs/PROVENANCE.md`; no delivered code path fetches data.
