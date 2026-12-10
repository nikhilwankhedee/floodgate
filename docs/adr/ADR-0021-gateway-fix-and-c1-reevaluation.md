# ADR-0021 - Gateway provenance fix and honest C1 re-evaluation

- **Status:** ACCEPTED
- **Date:** 2026-12-10
- **Scope:** P2 S9-FIX. Restore `gateway_id` provenance in the replay path,
  check whether ESS regains a real signal, and re-evaluate C1 without the S9
  degeneracy.
- **Related:** `docs/adr/ADR-0008-evidence-stations.md`,
  `docs/adr/ADR-0014-trust-constants.md`,
  `docs/adr/ADR-0015-ess-and-asymmetric-policy.md`,
  `docs/adr/ADR-0016-cross-sensor-consistency.md`,
  `docs/adr/ADR-0019-two-mechanism-c1.md`,
  `docs/adr/ADR-0020-c1-results.md`, `src/ingest/gateway_map.py`,
  `src/ingest/replay_reader.py`, `tests/test_gateway_propagation.py`,
  `results/c1_table.md`, `results/c1_table_pre_gateway_fix.md`,
  `results/pareto.json`, `results/cost_sensitivity.json`.

## 1. The defect

S9 promoted C1a/C1b on a degenerate mechanism. The replay rows carried no
`gateway_id`, so `qc_series` gave every observation the empty gateway `""` and
`detect_common_mode` saw every station as one correlated gateway. As soon as two
stations were missing in the same hour, all three groups became `CONFIRMED`,
independence collapsed to `0`, and `compute_ess` returned `0.0` at every cycle.
Arm 2 never reached the evidence-gated `NO_WARNING` branch and abstained on all
non-warning hours. The EACM win was therefore "abstain always", not
"discriminate on evidence".

Diagnosis: **data gap**, not a reader or default bug. The fixture rows simply
have no `gateway_id` field:

```
== fixture gateway ==
(no matches)
```

`replay_reader.read_records` passed dicts through unchanged and `qc_series`
defaulted the missing field to `""`.

## 2. The fix

`src/ingest/gateway_map.py` adds `gateway_for(device_id)` with the ADR-0008
grouping:

| device | gateway |
|---|---|
| `cwc-subarnarekha-rajghat` | `gw-suvernarekha-anchor-01` |
| `cwc-subarnarekha-jamsholaghat` | `gw-suvernarekha-downstream-01` |
| `cwc-subarnarekha-ghatsila` | `gw-suvernarekha-downstream-01` |
| `cwc-subarnarekha-jamshedpur` | `gw-suvernarekha-mid-01` |
| `cwc-subarnarekha-adityapur` | `gw-subernarekha-upstream-02` |
| `cwc-subarnarekha-saraikela` | `gw-subernarekha-upstream-02` |
| any other | `gw-suvernarekha-unknown-<device>` |

`read_records` fills `gateway_id` when the source omits it or leaves it empty; an
explicit non-empty value is preserved. The fix is at the reader, so every
consumer (harness, replay, features) gets provenance. `tests/test_gateway_propagation.py`
pins four invariants: every row carries a gateway, Adityapur/Saraikela share the
upstream gateway, Jamsholaghat/Ghatsila share the downstream gateway, and Rajghat
has a unique gateway.

## 3. ESS after the fix

ESS is no longer constant. Over the 12 post-fix runs (commit `dae3c94`):

| manifest | min | median | max | distinct values | cycles with ESS < 0.5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| compound_001 | 0.000000 | 0.000000 | 0.224750 | 6 | 96/96 |
| compound_002 | 0.000000 | 0.000000 | 0.288964 | 5 | 96/96 |
| compound_003 | 0.000000 | 0.000000 | 0.224750 | 6 | 96/96 |
| compound_003b | 0.000000 | 0.000000 | 0.224750 | 6 | 96/96 |

The signal is real but never sufficient. Decomposition at the best compound_003b
cycle (2024-09-17T12:30):

```
independence_map {'PRIMARY': True, 'REDUNDANT': False, 'UPSTREAM': False}
common_mode {'PRIMARY': 'CLEAR', 'REDUNDANT': 'CONFIRMED', 'UPSTREAM': 'CONFIRMED'}
consistency 1.0
terms {'coverage': 0.745160226617849, 'freshness': 0.9048374180359595,
       'health': 1.0, 'independence': 0.3333333333333333, 'consistency': 1.0}
ess 0.22474961849199496
```

`independence` is frozen at `1/3` because the REDUNDANT pair
(Jamsholaghat/Ghatsila) and the UPSTREAM pair (Adityapur/Saraikela) are
co-missing in the fixture, which is exactly the ADR-0009 correlation. The
common-mode state is a non-recovering hard switch over the prefix, so once each
pair is co-missing early, those groups stay `CONFIRMED` for the rest of the
window. With `ESS_MIN = 0.5`, `ESS = coverage x freshness x health x 1/3` cannot
reach the threshold on this fixture. This is a design consequence, not a bug in
the gateway fix.

## 4. Re-evaluated C1 (post-fix)

Cells are unchanged from S9 because Arm 2 still never reaches the `NO_WARNING`
branch. Commit `dae3c947e4d0ce23d95f42187d6e79f523e8b11f`.

| manifest | C1a | C1b | C1a delta | C1b delta | Arm 2 abstain rate |
| --- | --- | --- | ---: | ---: | ---: |
| compound_001 | PASS | PASS | -76 | +0 | 0.8333 |
| compound_002 | PASS | PASS | -76 | +0 | 0.8333 |
| compound_003 | PASS | PASS | -76 | -7 | 0.9062 |
| compound_003b | PASS | PASS | -76 | -12 | 0.9583 |

Secondary CORRECT_WARN is non-inferior (`16/16/9/4` both arms) and FALSE_ALARM
is `0` for both arms.

## 5. Verdict

**PARTIALLY SUPPORTED.** The C1a/C1b inequalities hold on 4/4 manifests, so the
claim is not falsified. But the pre-registered non-degeneracy condition in
S9-FIX is not met: `abstain_rate = 0.9583` on compound_003b (`>= 0.95`) and ESS
is below `ESS_MIN = 0.5` at 96/96 cycles on every manifest. The false-confidence
reduction is produced by universal abstention over the 76 unknown hours, not by
the evidence gate discriminating between good and bad hours. C1, C1a and C1b
remain **UNSUPPORTED** in the Claim Ledger.

## 6. Limitations and consequences

- The fixture is 76/96 unknown and the witness pairs are genuinely correlated;
  ESS cannot cross 0.5 under the frozen constants. Re-promoting C1 would require
  a window or fixture where witnesses are present enough for independence to
  exceed 1/3, or a recoverable common-mode state (new ADR).
- `ESS_MIN = 0.5` was not tuned. Tuning it to fit this fixture would be
  overfitting and is out of scope.
- The common-mode hard switch is non-recovering over a prefix; a single
  correlated gap permanently degrades independence. This is worth a dedicated
  ADR before S10.
- The cost sweep is still flat: all three `p*` values lie strictly between the
  binary `p_flood` values 0 and 1, so cost matrices do not move actions.
- Do not cite the S9 SUPPORTED status. The honest paper statement is the
  limitations text in `docs/CLAIM_LEDGER.md` and the final report.
