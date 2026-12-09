# ADR-0017 — Cost-matrix placeholder and decision threshold

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S7: the cost-sensitive probability threshold used by Arm 1 and
  Arm 2, and the three illustrative cost matrices.
- **Related:** `src/decision/cost.py`, `tests/test_decision_cost.py`,
  `docs/adr/ADR-0015-ess-and-asymmetric-policy.md`, P2-S10 sensitivity sweep.

## Context

Both arms compare a threshold-exceedance probability against a cost-sensitive
cut-off. That cut-off needs concrete cost numbers, but FloodGate has no local
impact study: the costs of a missed flood, a false alarm, and an abstention are
not measured for this catchment. Pretending they are calibrated would be a
fabricated claim.

## Decision

The decision threshold is the two-action Bayes rule with an abstain cost:

```
p* = (c_FP + c_A) / (c_FN + c_FP)
```

Three illustrative matrices are frozen for the implementation and tests:

| `c_FN` | `c_FP` | `c_A` | `p*` |
| ---: | ---: | ---: | ---: |
| 100 | 10 | 1 | 11 / 110 = 0.1 |
| 10 | 1 | 1 | 2 / 11 = 0.181818... |
| 1000 | 10 | 1 | 11 / 1010 = 0.010891... |

They are a **placeholder, deliberately unvalidated**. The first is the default
used in the Arm 1 / Arm 2 tests; the other two exist only to exercise the
formula and to make the sensitivity range visible.

## Reviewer-facing statement

> These costs are illustrative, not derived from local impact data. The S10
> sensitivity sweep reports the range of `p*` across the three matrices and the
> resulting false-positive / false-negative trade-off.

## Consequences

- Changing any cost entry changes `p*` and therefore the arm's action on
  borderline forecasts; any change requires re-running the Arm 1 / Arm 2 tests.
- `p*` is monotone decreasing in `c_FN`/`c_FP` and increasing in `c_A`; the
  implementation exposes `threshold()` and `sensitivity_sweep()` so S10 does
  not re-derive the formula.
- Hysteresis stays OFF by default (ADR-0015); the cost matrix does not interact
  with it.
