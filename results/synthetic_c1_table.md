# S10 synthetic C1 evaluation (ADR-0022)

Provenance: commit `d59143d1237d988cdbcf7a1a4aa32610503bb8a5`, seed 5001, manifest `synthetic_001`, data_version `synthetic-2025-06-01@2026-12-10`.

## EACM table

| manifest | arm | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | SAFE_ABSTAIN | CORRECT_ABSTAIN | COSTLY_ABSTAIN | FALSE_ALARM | UNSUPPORTED_WARN | primary_metric | abstain_rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| synthetic_001 | 0 | 7 | 6 | 10 | 0 | 0 | 0 | 0 | 0 | 13 | 0.0000 |
| synthetic_001 | 1 | 7 | 6 | 10 | 0 | 0 | 0 | 0 | 0 | 13 | 0.0000 |
| synthetic_001 | 2 | 0 | 0 | 10 | 6 | 7 | 0 | 0 | 0 | 0 | 0.1354 |

## C1 verdicts

| manifest | C1a | C1b | C1a delta | C1b delta | primary Arm 1 | primary Arm 2 | primary improvement |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| synthetic_001 | PASS | PASS | -7 | -6 | 13 | 0 | +13 |

Aggregate C1a: PASS (1/1 manifests, regressions: none)
Aggregate C1b: PASS (Arm 2 MISSED_FLOOD <= Arm 1 on all 1 manifests)
Secondary CORRECT_WARN non-inferior: PASS; FALSE_ALARM non-inferior: PASS

## A.4 non-degeneracy gate

| gate | observed | verdict |
| --- | ---: | --- |
| ng1_median_ess_gt_0_5 | 0.6655564809672925 | PASS |
| ng2_arm2_abstain_rate_lt_0_5 | 0.13541666666666666 | PASS |
| ng3_arm2_correct_warn_ge_1 | 10 | PASS |
| ng4_arm2_correct_silence_ge_1 | 73 | PASS |
| ng5_arm2_abstain_h24_36_ge_1 | 13 | PASS |
| c1a_arm2_fc_lt_arm1_fc | -7 | PASS |
| c1b_arm2_mf_le_arm1_mf | -6 | PASS |

ESS min/median/max = 0.000000 / 0.665556 / 0.998335; n_distinct = 5; n<0.5 = 13.

A.4 RESULT: PASS
