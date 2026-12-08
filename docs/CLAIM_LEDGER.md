# FloodGate — Claim Ledger

This ledger is indexed by docs/ENGINEERING_LOG.md; every status change cites an entry ID.


**Status:** initialised on P0 acceptance.
**Rule:** every claim that appears in the UI, slides, paper, or pitch must have a
row here before it is used. A row may not move to `SUPPORTED` without a result
file carrying `commit`, `seed`, `manifest_id`, and `data_version` (T-CLAIM-01).

**Status vocabulary**

| Status | Meaning |
|---|---|
| `UNSUPPORTED` | No traceable result file yet. Must not be cited as a finding. |
| `SUPPORTED` | At least one traceable result file supports the claim. |
| `REFUTED` | A traceable result file contradicts the claim; report honestly. |
| `RETIRED` | Superseded by a later claim ID; kept for history. |

Every status change must cite the result file and the engineering-log entry that
records the change.

## Rows

| Claim ID | Type | Statement | Status | Evidence / test route | Last updated commit |
|---|---|---|---|---|---|
| **C1** | CENTRAL | Under compound sensor failure, an evidence-gated warning policy (Arm 2) reduces the false-confidence and missed-flood cells of the Evidence-Action Confusion Matrix (EACM) relative to an ungated calibrated forecaster (Arm 1), without eliminating useful warnings, and at a bounded lead-time cost. | **UNSUPPORTED** | T-COMPOUND-01 + EACM; no result file yet | `7e7e3fb` |
| **C1a** | SUB-CLAIM | Arm 2 false-confidence count < Arm 1 under compound failure. | **UNSUPPORTED** | T-COMPOUND-01 (strict inequality on the `FALSE_CONFIDENCE` cell) | `7e7e3fb` |
| **C1b** | SUB-CLAIM | Arm 2 missed-flood count ≤ Arm 1 under compound failure. | **UNSUPPORTED** | T-COMPOUND-01 (non-inferiority on the `MISSED_FLOOD` cell) | `7e7e3fb` |

## Integrity notes

- C1 is the only central claim. C1a and C1b operationalize its two primary EACM
  conditions but do not replace it.
- The C1 pass/fail rule is frozen in `docs/VERIFICATION.md` §T-COMPOUND-01.
  If Arm 2 ≥ Arm 1 on false confidence, C1 is falsified and must be reported as
  falsified, not reframed.
- Useful-warning and lead-time conditions of C1 are secondary checks and must be
  reported with the primary C1a/C1b cells when a result file exists.
- No engineering-log entry may mark a row `SUPPORTED` without also recording the
  result-file path and its provenance fields.
