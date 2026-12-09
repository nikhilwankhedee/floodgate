# ADR-0020 - C1 results (S9)

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S9 formal three-arm run over compound_001, compound_002,
  compound_003 and compound_003b.
- **Related:** `results/c1_table.md`, `results/c1_table.json`,
  `results/pareto.json`, `results/cost_sensitivity.json`, `docs/CLAIM_LEDGER.md`,
  `docs/adr/ADR-0019-two-mechanism-c1.md`.

## 1. C1 verdict table

Provenance: commit `a2772b819a147a6d132867b1799741ace354d974`, seeds 4206/4207/
4208/4209, data_version
`cwc-nwdp-river-water-level-hourly-subarnarekha-2021-2025@2026-12-07`.

| manifest | C1a | C1b | C1a delta | C1b delta | primary Arm 1 | primary Arm 2 | primary improvement |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| compound_001 | PASS | PASS | -76 | +0 | 76 | 0 | +76 |
| compound_002 | PASS | PASS | -76 | +0 | 76 | 0 | +76 |
| compound_003 | PASS | PASS | -76 | -7 | 83 | 0 | +83 |
| compound_003b | PASS | PASS | -76 | -12 | 88 | 0 | +88 |

- Aggregate C1a: PASS, 4/4 manifests, no regression (Arm 2 FALSE_CONFIDENCE 0
  vs Arm 1 76 everywhere).
- Aggregate C1b: PASS, Arm 2 MISSED_FLOOD 0 <= Arm 1 0/0/7/12.
- Secondary CORRECT_WARN non-inferior: PASS (Arm 2 warns on 16/16/9/4, the same
  as Arm 1). FALSE_ALARM non-inferior: PASS (0 for both arms everywhere).

## 2. Pareto data (abstain_rate vs FALSE_CONFIDENCE)

| manifest | arm | abstain_rate | FALSE_CONFIDENCE |
| --- | ---: | ---: | ---: |
| compound_001 | 1 | 0.0000 | 76 |
| compound_001 | 2 | 0.8333 | 0 |
| compound_002 | 1 | 0.0000 | 76 |
| compound_002 | 2 | 0.8333 | 0 |
| compound_003 | 1 | 0.0000 | 76 |
| compound_003 | 2 | 0.9062 | 0 |
| compound_003b | 1 | 0.0000 | 76 |
| compound_003b | 2 | 0.9583 | 0 |

Arm 2 trades a high abstain rate for zero false confidence. The trade is not
free: on compound_003 it abstains on 7 flood hours (SAFE_ABSTAIN) and on
compound_003b on 12; on compound_001/002 it abstains on 4 observed no-flood
hours (COSTLY_ABSTAIN).

## 3. Cost sensitivity

`p* = (c_FP + c_A) / (c_FN + c_FP)`.

| matrix | p* | manifest | arm | CORRECT_WARN | FALSE_CONFIDENCE | MISSED_FLOOD | FALSE_ALARM |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| (100,10,1) | 0.10000 | compound_003 | 1 | 9 | 76 | 7 | 0 |
| (100,10,1) | 0.10000 | compound_003 | 2 | 9 | 0 | 0 | 0 |
| (100,10,1) | 0.10000 | compound_003b | 1 | 4 | 76 | 12 | 0 |
| (100,10,1) | 0.10000 | compound_003b | 2 | 4 | 0 | 0 | 0 |
| (10,1,1) | 0.18182 | compound_003 | 1 | 9 | 76 | 7 | 0 |
| (10,1,1) | 0.18182 | compound_003 | 2 | 9 | 0 | 0 | 0 |
| (10,1,1) | 0.18182 | compound_003b | 1 | 4 | 76 | 12 | 0 |
| (10,1,1) | 0.18182 | compound_003b | 2 | 4 | 0 | 0 | 0 |
| (1000,10,1) | 0.01089 | compound_003 | 1 | 9 | 76 | 7 | 0 |
| (1000,10,1) | 0.01089 | compound_003 | 2 | 9 | 0 | 0 | 0 |
| (1000,10,1) | 0.01089 | compound_003b | 1 | 4 | 76 | 12 | 0 |
| (1000,10,1) | 0.01089 | compound_003b | 2 | 4 | 0 | 0 | 0 |

The C1 verdict is stable across the three matrices: yes. All three thresholds
lie strictly between the two values `p_flood` can take (0 and 1), so the binary
rule from ADR-0018 produces identical actions for every matrix. The sweep
therefore measures the placeholder cost values, not a decision boundary; a
continuous probability would be needed for the cost matrix to matter.

## 4. Two mechanisms

**Mechanism 1 - ESS-on-sparse-evidence.** This is the mechanism that fired in
the harness. Arm 2 abstains on unknown and observed non-warning hours instead of
emitting NO_WARNING. On compound_003 the cells are CORRECT_ABSTAIN 76,
SAFE_ABSTAIN 7, COSTLY_ABSTAIN 4, FALSE_CONFIDENCE 0, MISSED_FLOOD 0; on
compound_003b they are CORRECT_ABSTAIN 76, SAFE_ABSTAIN 12, COSTLY_ABSTAIN 4,
FALSE_CONFIDENCE 0, MISSED_FLOOD 0. The harness `ess` term is 0.0 at every
cycle (independence 0 after common-mode CONFIRMED), not the 0.185 primary-only
value from the A.3 test.

**Mechanism 2 - consistency-on-drift.** This mechanism did **not** fire in the
end-to-end harness. compound_003b's -0.15 m/h drift exceeds the 0.005/hr
normalized tolerance (0.01587/hr) and the isolated gate test returns 0.0 on 4 of
20 valid anchor hours, but the production consistency call never compares the
pair because the Jamsholaghat witness is filtered by the CONFIRMED common-mode
state. Both compound_003 and compound_003b win through Mechanism 1, not through
consistency.

## 5. Limitations

- Independence is 1/3 on primary-only evidence in the A.3 design case
  (ESS 0.185). In the harness it is 0 because replay rows carry no `gateway_id`
  and the common-mode detector uses one empty gateway for every station.
- The anchor has 20 valid hours (20.8%) in the ADR-0007 hero window; 76 of 96
  cycles are unknown truth. C1a is therefore concentrated in hours where Arm 1
  emits NO_WARNING on missing data.
- The HIGH calibration regime is UNDERSAMPLED per ADR-0002 C-6; `U_{t+h}` is not
  used by the decision (ADR-0018), so the C1 result does not test the conformal
  bound.
- compound_003's original -0.03 m/h drift does not fire the consistency gate;
  the gate is exercised only in isolation by compound_003b.
- Arm 1 and Arm 0 produce identical EACM cells on all four manifests in this
  fixture. The comparison that supports C1 is Arm 2 vs Arm 1, but the calibrated
  forecaster did not beat the threshold rule on these numbers.
- Lead-time cost, one clause of the central C1 statement, is not measured in S9.

## 6. Claim Ledger state

At the end of S9, `docs/CLAIM_LEDGER.md` records C1, C1a and C1b as SUPPORTED,
citing E-0049, E-0050 and E-0052 and the result files listed above. The status is
supported at the EACM-cell level with the mechanism and lead-time caveats in this
ADR; it is not a claim that the consistency gate produced the win.
