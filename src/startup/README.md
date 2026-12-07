# src/startup

**Single responsibility:** Supervise boot and recovery. Set `UNCERTAIN` first,
verify event-store sequence continuity and artifact checksums, activate the
fail-safe rule, and only then allow `UNCERTAIN -> READY` when fresh observations
arrive and ESS >= ESS_min.

**ICD boundary:** exposes boot state and checksum/continuity status to every
module. Does not bypass ICD-1..ICD-4.

**Failure states:** `UNCERTAIN` (default) | `READY` (only after checksums pass).

**P0 status:** README only. No implementation.