# src/ui

**Single responsibility:** Serve the local FastAPI app, server-rendered HTML,
static offline map, sensor/evidence panel, alert decision, and alarm status. It
is degraded-mode tolerant and must never block alerting.

**ICD boundary:** reads ICD-3 `ForecastRecord`s and ICD-4 `AlertRecord`s. It does
not write raw observations or decide alerts.

**Failure states:** `DEGRADED_UI` (must never block alerting).

**P0 status:** README only. No implementation.