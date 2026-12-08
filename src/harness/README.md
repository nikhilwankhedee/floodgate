# src/harness

**Single responsibility:** run one of the three frozen experiment arms on a
replay + fault manifest and emit a result document with provenance.

- `Arm 0` — threshold + rate-of-rise only. **Implemented in P1.**
- `Arm 1` — calibrated model, no ESS, no abstain. Wired; raises
  `NotImplementedError` until P2.
- `Arm 2` — calibrated model + ESS + abstain. Wired; raises
  `NotImplementedError` until P2.

**Result schema v1:** every file carries `commit`, `seed`, `manifest_id` and
`data_version` (T-CLAIM-01). `write_result` refuses a document missing any of
them.

**P1 status:** skeleton + Arm 0. No model dependency is imported.
