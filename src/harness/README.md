# src/harness

**Single responsibility:** run one of the three frozen experiment arms on a
replay + fault manifest and emit a result document with provenance.

- `Arm 0` — threshold + rate-of-rise only.
- `Arm 1` — shared deterministic GRU + rolling split-conformal; no ESS; no
  abstain.
- `Arm 2` — shared GRU + conformal + reliability + ESS + asymmetric abstain.

All three arms share the same replay, manifest, seed, fault injection and model
weights (one model trained once per process, no per-arm training).

**Result schema v1:** every file carries `commit`, `seed`, `manifest_id` and
`data_version` (T-CLAIM-01). `write_result` refuses a document missing any of
them. `src/harness/result_writer.py` names files
`arm{N}_{manifest_id}_{hash}.json`.

**Decision rule:** `USE_UPPER_BOUND_DECISION = False` (ADR-0018). The primary C1
rule uses `y_hat`; the calibrated `U_{t+h}` decision is an S10 ablation.
