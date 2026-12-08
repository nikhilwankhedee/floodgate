# ADR-0003 — Event store backend: JSONL log of record + SQLite WAL queryable copy

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** P1 durable store, ingest log, alert log.
- **Related:** `docs/VERIFICATION.md` (T-DURABLE-01, T-ALARM-01),
  `docs/ARCHITECTURE.md` (ICD-1/ICD-4), `tests/test_durable.py`,
  `src/store/event_store.py`, `src/store/sqlite_store.py`.

## Context

P1 needs an append-only store that survives `kill -9`. The frozen fixtures
(`replay_nominal.jsonl`, the crash writer in `tests/faults/crash_writer.py`)
and ICD-1/ICD-4 are line-oriented NDJSON. The P1 module contract also asks for a
SQLite backend in WAL mode with `UPDATE`/`DELETE` guards.

Two storage engines could each claim to be "the store" and then disagree on
recovery semantics. The checkpoint requirement is explicit: every result file
must carry `commit`, `seed`, `manifest_id` and `data_version`, so the log of
record must be byte-stable and trivially hashable.

## Decision

1. **JSONL is the log of record.** `JsonlEventStore` appends one object per
   line, `flush` + `os.fsync` before returning, never rewrites a complete line,
   and reports a partial tail in `recovery["partial_tail_bytes"]`. A partial
   tail is never returned by `read_all`; on the next open/append it is truncated
   before new data can be glued to it.
2. **SQLite is the queryable copy.** `SqliteEventStore` runs in WAL mode with
   `synchronous=FULL`, mirrors ICD-1, and installs `BEFORE UPDATE` /
   `BEFORE DELETE` triggers that abort. It is selected automatically for
   `.sqlite`, `.sqlite3` and `.db` suffixes.
3. **`EventStore(path)` is the facade.** Both backends expose `append`,
   `append_alert`, `read_all`, `read_sensors`, `read_alerts`, `last_seq`,
   `has_alert`, `alert_ids`, `seq_gaps` and a `recovery` report.
4. **Log-first is enforced by the caller.** `log_first_then_alarm` writes the
   alert before any buzzer/UI side effect; a failed alarm never rolls the log
   back (`docs/VERIFICATION.md`, T-ALARM-01).

## Consequences

- T-DURABLE-01 exercises the real crash path against the JSONL backend.
- Replay determinism hashes the JSONL alert log, not a SQLite page file.
- SQLite `UPDATE`/`DELETE` attempts raise `sqlite3.DatabaseError`; corrupting a
  SQLite file is out of scope for P1 (the JSONL log remains the recovery source).
- Backend parity is tested in `tests/test_store.py`.
