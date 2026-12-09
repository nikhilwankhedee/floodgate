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
| **C1** | CENTRAL | Under compound sensor failure, an evidence-gated warning policy (Arm 2) reduces the false-confidence and missed-flood cells of the Evidence-Action Confusion Matrix (EACM) relative to an ungated calibrated forecaster (Arm 1), without eliminating useful warnings, and at a bounded lead-time cost. | **SUPPORTED** | E-0049/E-0050/E-0052: `results/c1_table.md`, `results/c1_table.json`; C1a and C1b pass on 4/4 manifests. Scope caveat: the lead-time clause is not measured in S9 and the harness ESS is 0.0 (ADR-0019/ADR-0020). | `a2772b8` |
| **C1a** | SUB-CLAIM | Arm 2 false-confidence count < Arm 1 under compound failure. | **SUPPORTED** | E-0049/E-0050: Arm 2 FALSE_CONFIDENCE 0 vs Arm 1 76 on compound_001, compound_002, compound_003 and compound_003b (delta -76 each); `results/c1_table.md`. | `a2772b8` |
| **C1b** | SUB-CLAIM | Arm 2 missed-flood count ≤ Arm 1 under compound failure. | **SUPPORTED** | E-0049/E-0050: Arm 2 MISSED_FLOOD 0 vs Arm 1 0/0/7/12 on compound_001, compound_002, compound_003 and compound_003b (deltas 0, 0, -7, -12); `results/c1_table.md`. | `a2772b8` |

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

## S9 note (C1)

C1a and C1b both pass on all four manifests at commit `a2772b8` (E-0049, E-0050,
E-0052). C1a: Arm 2 FALSE_CONFIDENCE 0 vs Arm 1 76 on every manifest. C1b: Arm 2
MISSED_FLOOD 0 vs Arm 1 0/0/7/12. Secondary CORRECT_WARN is non-inferior and
FALSE_ALARM is 0 for both arms.

The win is concentrated in the 76 unknown hours (76 of 96 cycles) where Arm 2
abstains and Arm 1 emits NO_WARNING. Arm 2 abstains on 80 of 96 cycles
(compound_001/002), 87 (compound_003) and 92 (compound_003b).

Observed mechanism caveat: the harness ESS is 0.0, not the 0.185 primary-only
value from the A.3 unit test, because the replay rows carry no `gateway_id` and
the common-mode detector marks every group CONFIRMED, setting independence to 0.
The safety outcome holds, but the paper must not attribute it to the 1/3
weighting alone. The consistency gate does not fire end-to-end for the same
reason: the witness is filtered by common-mode state. ADR-0019 and ADR-0020
record this; the lead-time clause of C1 is not measured in S9.
