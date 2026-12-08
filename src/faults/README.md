# src/faults

**Single responsibility:** read a frozen fault manifest and apply its faults to
a replay stream deterministically per manifest seed, emitting an injection log
with `manifest_id`, fault type, device and per-fault timestamp.

**Supported:** `random_dropout`, `correlated_gateway`, `stale_hold`, `noise`,
`drift_bias`, and embedded `compound` arrays. A dropped reading becomes
`value=None`; it is never imputed to zero.

**Determinism:** sorted records + `random.Random(manifest.seed + fault_index)`.
The replay seed is separate and threaded by the harness.

**P1 status:** implemented. It does not decide, fuse, or model anything.
