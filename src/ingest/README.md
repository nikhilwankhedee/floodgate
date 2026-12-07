# src/ingest

**Single responsibility:** Accept local cached sensor and rainfall records,
validate them against ICD-1, assign monotonic ingest provenance, and hand them to
the append-only event store. It performs no forecasting and no alerting.

**ICD boundary:** ICD-1 — `SensorRecord` -> event store. Unknown units are marked
`clock_quality=UNKNOWN`, not rejected. Missing values are preserved as null.

**Failure states:** `REJECTED | UNKNOWN_UNIT | OK`.

**P0 status:** README only. No implementation.