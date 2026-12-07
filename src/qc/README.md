# src/qc

**Single responsibility:** Run deterministic QC rules for range, stuck values,
spikes, drift, staleness, and delay. It emits per-feature flags only; it has no
global system state and makes no trust or alert decision.

**ICD boundary:** consumes `SensorRecord`; emits QC feature flags consumed by
`src/reliability`. No standalone ICD in ARCHITECTURE.

**Failure states:** per-feature flags; no global state.

**P0 status:** README only. No implementation.