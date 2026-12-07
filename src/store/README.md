# src/store

**Single responsibility:** Own the append-only event store: durable append,
fsync, per-device sequence continuity, crash recovery, and the immutable alert
log. It never overwrites or silently repairs raw records.

**ICD boundary:** ICD-1 writes raw `SensorRecord`s; ICD-4 writes `AlertRecord`s.
Exposes read/replay with detectable sequence gaps.

**Failure states:** `WRITE_FAILED | FSYNC_FAILED | OK`.

**P0 status:** README only. No implementation.