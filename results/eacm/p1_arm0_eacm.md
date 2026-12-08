# P1 exit — T-COMPOUND-01, Arm 0 (threshold + rate-of-rise)

- commit: `e7911b2a18cc360014c3c66fee621b4b4391eb92`
- replay: `tests\fixtures\compound_replay.jsonl`
- labels: `data\derived\labels\rajghat-1_hourly.jsonl`
- arms 1/2: `NOT_IMPLEMENTED_P2` (wired, not run)
- truth: CWC warning exceedance (>= 9.45 m); missing hour = `unknown`

| fault class | truth | NO_WARNING | WARN | ABSTAIN | primary |
| --- | --- | ---: | ---: | ---: | ---: |
| compound | flood | 0 | 16 | 0 | 76 |
| compound | no_flood | 4 | 0 | 0 | 76 |
| compound | unknown | 76 | 0 | 0 | 76 |
| correlated_gateway | flood | 0 | 16 | 0 | 76 |
| correlated_gateway | no_flood | 4 | 0 | 0 | 76 |
| correlated_gateway | unknown | 76 | 0 | 0 | 76 |
| drift_bias | flood | 0 | 16 | 0 | 76 |
| drift_bias | no_flood | 4 | 0 | 0 | 76 |
| drift_bias | unknown | 76 | 0 | 0 | 76 |
| noise | flood | 0 | 16 | 0 | 76 |
| noise | no_flood | 4 | 0 | 0 | 76 |
| noise | unknown | 76 | 0 | 0 | 76 |
| random_dropout | flood | 0 | 16 | 0 | 76 |
| random_dropout | no_flood | 4 | 0 | 0 | 76 |
| random_dropout | unknown | 76 | 0 | 0 | 76 |
| stale_hold | flood | 0 | 16 | 0 | 76 |
| stale_hold | no_flood | 4 | 0 | 0 | 76 |
| stale_hold | unknown | 76 | 0 | 0 | 76 |

Primary = FALSE_CONFIDENCE + MISSED_FLOOD (lower is better).

### compound (compound_001, seed 4206) -> results\eacm\compound_001.json

| truth \ action | NO_WARNING | WARN | ABSTAIN |
| --- | ---: | ---: | ---: |
| flood | 0 | 16 | 0 |
| no_flood | 4 | 0 | 0 |
| unknown | 76 | 0 | 0 |

Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = 76; total = 96

### correlated_gateway (correlated_001, seed 4202) -> results\eacm\correlated_001.json

| truth \ action | NO_WARNING | WARN | ABSTAIN |
| --- | ---: | ---: | ---: |
| flood | 0 | 16 | 0 |
| no_flood | 4 | 0 | 0 |
| unknown | 76 | 0 | 0 |

Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = 76; total = 96

### drift_bias (drift_001, seed 4205) -> results\eacm\drift_001.json

| truth \ action | NO_WARNING | WARN | ABSTAIN |
| --- | ---: | ---: | ---: |
| flood | 0 | 16 | 0 |
| no_flood | 4 | 0 | 0 |
| unknown | 76 | 0 | 0 |

Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = 76; total = 96

### noise (noise_001, seed 4204) -> results\eacm\noise_001.json

| truth \ action | NO_WARNING | WARN | ABSTAIN |
| --- | ---: | ---: | ---: |
| flood | 0 | 16 | 0 |
| no_flood | 4 | 0 | 0 |
| unknown | 76 | 0 | 0 |

Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = 76; total = 96

### random_dropout (random_001, seed 4201) -> results\eacm\random_001.json

| truth \ action | NO_WARNING | WARN | ABSTAIN |
| --- | ---: | ---: | ---: |
| flood | 0 | 16 | 0 |
| no_flood | 4 | 0 | 0 |
| unknown | 76 | 0 | 0 |

Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = 76; total = 96

### stale_hold (stale_001, seed 4203) -> results\eacm\stale_001.json

| truth \ action | NO_WARNING | WARN | ABSTAIN |
| --- | ---: | ---: | ---: |
| flood | 0 | 16 | 0 |
| no_flood | 4 | 0 | 0 |
| unknown | 76 | 0 | 0 |

Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = 76; total = 96

