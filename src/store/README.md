# src/store

**Single responsibility:** durable, append-only persistence for sensor records
and alerts.

- `JsonlEventStore` — NDJSON log of record. `flush` + `os.fsync` per append,
  partial-tail detection/recovery, per-device monotonic `seq_id`, gap reporting.
- `SqliteEventStore` — SQLite WAL queryable copy with `UPDATE`/`DELETE` triggers
  that abort.
- `EventStore(path)` — suffix-based facade (`.sqlite`/`.db` → SQLite, else
  JSONL).

Backend rationale: `docs/adr/ADR-0003-event-store-backend.md`.

**P1 status:** implemented and exercised by T-DURABLE-01 and
`tests/test_store.py`.
