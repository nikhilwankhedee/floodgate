# ADR-0018 — Decision rule and independence weighting addendum

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S8: the rule C1 will use, the independence weighting, and the
  consistency threshold table.
- **Related:** `src/decision/arm1.py`, `src/decision/arm2.py`,
  `src/ess/score.py`, `src/ess/consistency.py`, `src/evaluate/eacm.py`,
  `docs/adr/ADR-0015-ess-and-asymmetric-policy.md`,
  `docs/adr/ADR-0016-cross-sensor-consistency.md`,
  `docs/adr/ADR-0017-cost-matrix-placeholder.md`.

## 1. Decision rule

Both arms currently reduce the forecast to a binary probability:

```
p_flood = 1.0 if y_hat >= threshold[target_node] else 0.0
```

and compare it to the cost threshold `p*` (ADR-0017). The conformal upper bound
`U_{t+h}` is computed and carried in the ICD-3 `ForecastRecord`, but it is
**unused by the decision**. This is the PRIMARY rule for C1.

A variant that uses `U_{t+h} >= threshold` (calibration-aware decision) will be
run as an S10 ablation to test whether using the calibrated bound changes the C1
conclusion. `USE_UPPER_BOUND_DECISION = False` is the frozen default; the
harness exposes the flag but does not enable it.

## 2. Independence weighting

Current definition (`src/ess/score.py`): the unweighted mean of the three group
flags:

```
independence = mean(independence_map[g] for g in {PRIMARY, REDUNDANT, UPSTREAM})
```

A.3 test result on the compound_002 shape (PRIMARY fresh+healthy, REDUNDANT all
unavailable, UPSTREAM all unavailable):

```
ESS = 0.18518518518518517   ESS_MIN = 0.5   verdict = PASS
terms = {coverage: 0.5555555555555556, freshness: 1.0, health: 1.0,
         independence: 0.3333333333333333, consistency: 1.0}
```

Because ESS < ESS_MIN, Arm 2 abstains on primary-only evidence. The current
weighting therefore passes the compound_002 shape without producing a
high-confidence silence, so no limitation is raised on this test.

The weighting remains an explicit design choice: it treats the absence of the
REDUNDANT and UPSTREAM groups as two thirds of the independence term. Any change
to weighted independence or to `ESS_MIN` is an S10/CTO decision, not an S8 patch.

## 3. Consistency threshold table

The station warning bands are hardcoded in `src/ess/consistency.py`:

```
cwc-subarnarekha-rajghat       9.45   (ADR-0002 C-5)
cwc-subarnarekha-jamsholaghat 48.32   (ADR-0009)
unknown stations              -> None (skipped; no fallback)
```

S8 adds `get_threshold()`, which returns `None` for an unknown station, and the
pair loop skips any anchor or witness whose threshold is `None`. Previously an
unknown station fell back to 9.45 m, which could normalize a sparse witness by
the wrong band and trip a spurious consistency gate. Ghatsila has 1.0% hero-
window coverage and no warning band in ADR-0009; it cannot be a full consistency
witness. A test fixes this: with Ghatsila present as a single 5.0 m reading, the
gate fires only on the anchor-vs-Jamsholaghat pair, and excluding Ghatsila leaves
the result unchanged.

## Consequences

- S9 runs C1 with the current rule (`y_hat`, binary `p_flood`) and the current
  unweighted group independence.
- S10 runs two ablations: calibration-aware `U_{t+h}` decisions, and re-weighted
  independence (or a different `ESS_MIN`).
- Unknown-threshold witnesses are excluded from consistency at both the anchor
  and witness side; they remain usable as context/upstream evidence elsewhere.
- The hardcoded band table stays a documented limitation until station metadata
  is machine-readable.

### Empirical note from the S8 smoke

Over compound_003's 20 valid anchor hours, `cross_sensor_consistency` returned
1.0 throughout: the anchor's normalized rate is distorted by the fixture's
repeated 4.62 m low readings on day 1, and the witnesses are in recession on day
2, so no anchor-down / witness-up pair exists in the real window. Arm 2 still
abstained on all 11 observed non-warning hours and all 76 missing hours (87 of
96 cycles) because coverage and independence keep ESS below 0.5. The gate itself
is exercised by the synthetic A.2 test (anchor -0.03 m/h vs rising Jamsholaghat);
whether it ever fires on the real sparse window is a S9/S10 reporting item, not
an S8 pass condition.

