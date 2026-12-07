# src/ess

**Single responsibility:** Compute the risk-weighted Evidence Sufficiency Score
(ESS) as coverage x freshness x health x independence. ESS is an operational
proxy, not a Gramian. It feeds the abstain gate.

**ICD boundary:** ICD-3 — fills `ess` and `ess_terms {coverage, freshness, health,
independence}` and the `evidence_state` on the `ForecastRecord`.

**Failure states:** `SUFFICIENT | DEGRADED | INSUFFICIENT`.

**P0 status:** README only. No implementation.