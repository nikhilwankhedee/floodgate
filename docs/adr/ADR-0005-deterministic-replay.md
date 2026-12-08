# ADR-0005 — Deterministic replay and seeded identifiers

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** T-REPLAY-01, alert log bytes, EACM traceability.
- **Related:** `docs/VERIFICATION.md` (T-REPLAY-01, R-02),
  `src/determinism.py`, `src/decision/engine.py`, `src/decision/replay.py`.

## Context

T-REPLAY-01 requires two runs with the same seed, manifest and input to produce
a byte-identical alert log. `AlertRecord.alert_id` is an ICD-4 UUID4, and a
normal `uuid.uuid4()` would differ on every run. Timestamps from the wall clock
would break the hash too.

## Decision

1. **Identifiers are derived, valid UUID4s.** `seeded_uuid4(seed, index)` mixes
   the run seed and cycle index, then sets the UUID version-4 and RFC 4122
   variant bits. The result is a real UUID4 and is stable for a given
   `(seed, index)`.
2. **No wall clock in hashed bytes.** Per-cycle `issued_at` comes from the data
   (`issue_time = event_time + arrival lag`); the run's `generated_at` and
   `commit` live in `run_meta.json`, which is not part of the alert-log hash.
3. **Seed threading.** The harness passes one `seed` through every cycle. Fault
   draws use the manifest's own `seed` (documented in each manifest); the replay
   seed is separate so changing fault randomness cannot silently change
   identifiers.
4. **The alert log is the determinism artifact.** `determinism_hash` is the
   SHA-256 of `alerts.ndjson`. `cycles.ndjson` is a human/EACM join artifact,
   also deterministic, but the frozen replay evidence is the alert log.

## Consequences

- Two runs produce identical bytes, proven by `tests/test_replay.py`.
- Alert IDs are reproducible but not secret; P3 real-time operation can switch
  to OS randomness behind the same function without changing call sites.
- Any future field with wall-clock or PID content must stay out of
  `alerts.ndjson` or T-REPLAY-01 must be renegotiated in a new ADR.
