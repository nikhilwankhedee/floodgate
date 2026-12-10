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
| **C1** | CENTRAL | Under compound sensor failure, an evidence-gated warning policy (Arm 2) reduces the false-confidence and missed-flood cells of the Evidence-Action Confusion Matrix (EACM) relative to an ungated calibrated forecaster (Arm 1), without eliminating useful warnings, and at a bounded lead-time cost. | **UNSUPPORTED** | E-0056/E-0057: post-gateway-fix EACM holds (C1a/C1b PASS 4/4) but the mechanism is not non-degenerate (Arm 2 abstain 0.9583 on compound_003b; ESS < 0.5 at 96/96 cycles). Verdict PARTIALLY SUPPORTED, not citable as SUPPORTED. `docs/adr/ADR-0021-gateway-fix-and-c1-reevaluation.md`. | `dae3c94` |
| **C1a** | SUB-CLAIM | Arm 2 false-confidence count < Arm 1 under compound failure. | **UNSUPPORTED** | E-0057: Arm 2 FALSE_CONFIDENCE 0 vs Arm 1 76 on all four manifests (delta -76), but achieved by universal abstention; ESS never reaches ESS_MIN. Not re-promoted. | `dae3c94` |
| **C1b** | SUB-CLAIM | Arm 2 missed-flood count ≤ Arm 1 under compound failure. | **UNSUPPORTED** | E-0057: Arm 2 MISSED_FLOOD 0 vs Arm 1 0/0/7/12 (deltas 0, 0, -7, -12), same degeneracy caveat. Not re-promoted. | `dae3c94` |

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

## S9-FIX note (C1) — current

C1a/C1b were promoted to SUPPORTED in S9 (commit 142b02e) on a degenerate
mechanism: ESS = 0.0 at every cycle because the replay rows carry no gateway_id,
so all stations collapse into one gateway and detect_common_mode marks every
group CONFIRMED. The 0 false-confidence is trivial. S9-FIX fixed the gateway
propagation (E-0056) and re-ran all 12 jobs. ESS now varies (0.0 to 0.288964;
5-6 distinct values per manifest) but stays below ESS_MIN = 0.5 at 96/96 cycles
on every manifest, because the witness pairs are genuinely common-mode confirmed
and independence is frozen at 1/3. The EACM inequalities still hold (C1a/C1b PASS
4/4), but Arm 2 abstains 0.8333/0.8333/0.9062/0.9583 of cycles, and the 0.9583
on compound_003b fails the pre-registered non-degeneracy bar (< 0.95). Verdict:
**PARTIALLY SUPPORTED**. C1/C1a/C1b stay **UNSUPPORTED**. Do not cite the S9
SUPPORTED status in the paper. See E-0057 and ADR-0021.

**Paper limitations text (exact):** "C1 as stated is only partially supported on
the current hero-window fixture. After fixing station-to-gateway provenance, the
Evidence Sufficiency Score varies with the evidence (0.00-0.29) but never reaches
the 0.5 gate, because the correlated witness pairs are co-missing and independence
stays at 1/3. Arm 2 therefore abstains on 83-96% of cycles; its lower
false-confidence count reflects universal abstention on the 76 unknown hours, not
evidence-gated discrimination. The claim is not falsified, but it is not
demonstrated on a non-degenerate operating point."

## S9 note (C1) — historical, reverted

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
