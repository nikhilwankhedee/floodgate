# src/reliability

**Single responsibility:** Convert QC flags and provenance into a heuristic trust
weight in [0,1], an availability mask, an age, imputed/stale flags, and a
common-mode state. It applies the hard caps and the common-mode hard switch.

**ICD boundary:** ICD-2 — `ReliabilityRecord` -> fusion. `imputed=true` implies
`trust <= r_imp`; `stale=true` implies `trust <= r_stale`; any common-mode state
other than `CLEAR` makes cross-sensor consistency unusable as independent
evidence.

**Failure states:** `TRUSTED | DEGRADED | STALE | UNAVAILABLE | COMMON_MODE_SUSPECT`.

**P0 status:** README only. No implementation.