# S9 C1 evaluation

## EACM table

| manifest | arm | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | SAFE_ABSTAIN | CORRECT_ABSTAIN | COSTLY_ABSTAIN | FALSE_ALARM | UNSUPPORTED_WARN | primary_metric | abstain_rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| compound_001 | 0 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_001 | 1 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_001 | 2 | 0 | 0 | 16 | 0 | 76 | 4 | 0 | 0 | 0 | 0.8333 |
| compound_002 | 0 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_002 | 1 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_002 | 2 | 0 | 0 | 16 | 0 | 76 | 4 | 0 | 0 | 0 | 0.8333 |
| compound_003 | 0 | 76 | 7 | 9 | 0 | 0 | 0 | 0 | 0 | 83 | 0.0000 |
| compound_003 | 1 | 76 | 7 | 9 | 0 | 0 | 0 | 0 | 0 | 83 | 0.0000 |
| compound_003 | 2 | 0 | 0 | 9 | 7 | 76 | 4 | 0 | 0 | 0 | 0.9062 |
| compound_003b | 0 | 76 | 12 | 4 | 0 | 0 | 0 | 0 | 0 | 88 | 0.0000 |
| compound_003b | 1 | 76 | 12 | 4 | 0 | 0 | 0 | 0 | 0 | 88 | 0.0000 |
| compound_003b | 2 | 0 | 0 | 4 | 12 | 76 | 4 | 0 | 0 | 0 | 0.9583 |

## C1 verdicts

| manifest | C1a | C1b | C1a delta | C1b delta | primary Arm 1 | primary Arm 2 | primary improvement |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| compound_001 | PASS | PASS | -76 | +0 | 76 | 0 | +76 |
| compound_002 | PASS | PASS | -76 | +0 | 76 | 0 | +76 |
| compound_003 | PASS | PASS | -76 | -7 | 83 | 0 | +83 |
| compound_003b | PASS | PASS | -76 | -12 | 88 | 0 | +88 |

Aggregate C1a: PASS (4/4 manifests, regressions: none)
Aggregate C1b: PASS (Arm 2 MISSED_FLOOD <= Arm 1 on all four manifests)
Secondary CORRECT_WARN non-inferior: PASS; FALSE_ALARM non-inferior: PASS
