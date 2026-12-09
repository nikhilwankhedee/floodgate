# src/reliability

This layer converts raw station observations into ICD-2 `ReliabilityRecord`
rows: per-observation QC flags (range, stuck, spike, drift, stale, delay), a
transparent multiplicative trust weight in [0, 1] with auditable `trust_terms`,
an availability mask, an information age, imputed/stale flags, and a per-group
common-mode state with a hard independence switch. It does **not** fuse
channels, compute ESS, or make a decision — fusion is S5.5 and ESS/policy are S7;
this module only supplies their evidence. Inputs are observation dicts with
`seq_id`, `device_id`, `gateway_id`, `value`, `event_time`, and `arrival_time`;
the output is `(list[ReliabilityRecord], independence_map, common_mode_map)`
from `src.reliability.service.evaluate`, where the maps are keyed by
PRIMARY/REDUNDANT/UPSTREAM and the consistency sidecar comes from
`src.reliability.independence.consistency_sidecar`.

**Failure states:** `TRUSTED | DEGRADED | STALE | UNAVAILABLE | COMMON_MODE_SUSPECT`.
