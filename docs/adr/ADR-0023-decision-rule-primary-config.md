# ADR-0023 — Primary decision rule and the continuous-probability ablation

- **Status:** ACCEPTED
- **Date:** 2026-12-10
- **Scope:** P2 S10 Part C. Decide the primary decision rule for the paper and
  record the ablation outcomes: fusion, upper-bound decision, graph GRU.
- **Related:** `docs/adr/ADR-0018-*`, `docs/adr/ADR-0022-synthetic-non-degenerate-demo.md`,
  `src/decision/policy.py`, `src/decision/arm1.py`, `src/decision/arm2.py`,
  `src/harness/runner.py`, `src/fusion/README.md`,
  `results/continuous_prob_cost_sensitivity.json`,
  `results/ess_min_sweep.json`, `results/independence_weighting_sweep.json`.

## 1. Decision

**The frozen binary `y_hat >= threshold` rule (ADR-0018) remains the primary
configuration.** The continuous-probability variant
(`USE_UPPER_BOUND_DECISION=True`) is implemented and documented, but it is an
ablation only and stays **off by default**. No ablation in S10 produced a metric
improvement that would justify changing the primary rule.

## 2. C.1 — HuberMean vs masked-mean fusion: DEFERRED

`src/fusion/` is README-only: it has no masked-mean implementation and no
`HuberMean` implementation. There is therefore nothing to ablate. Building both
fusion operators would be new P2 scope, not an ablation of existing code.
Recorded as **DEFERRED**.

Consequence for the paper: the fusion ablation is listed under future work. No
claim in the harvest depends on it.

## 3. C.2 — USE_UPPER_BOUND_DECISION ablation

### 3.1 What changed

`src/decision/policy.py` adds:

```
p_flood = 1 / (1 + exp(-(U - threshold) / calibration_scale))
```

with `calibration_scale = 0.1 m` (the conservative default from S10 Part B.3).
Arms 1 and 2 accept `use_upper_bound_decision` and `calibration_scale`; the
harness forwards both and records them in `run_meta.json` and the result
document. `U` is the calibrated upper bound from the rolling split-conformal
calibrator. When `U` is undefined (UNDERSAMPLED regime), the arms fall back to
the frozen binary rule rather than inventing a probability.

### 3.2 B.3 results — cost matrix still does not move the EACM

Provenance: `results/continuous_prob_cost_sensitivity.json`; commit field is the
commit that contains this ADR (the sweep is committed with E-0064 so its
provenance commit is the one that ships the code). Seed 5001 / compound_003 seed
from its manifest; data_version recorded per row.

| manifest | arm | matrix | p* | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | FALSE_ALARM | abstain |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| compound_003 | 1 | (100,10,1) | 0.10000 | 76 | 7 | 9 | 0 | 0.0000 |
| compound_003 | 2 | (100,10,1) | 0.10000 | 0 | 0 | 9 | 0 | 0.9062 |
| synthetic_001 | 1 | (100,10,1) | 0.10000 | 7 | 6 | 10 | 0 | 0.0000 |
| synthetic_001 | 2 | (100,10,1) | 0.10000 | 0 | 0 | 10 | 0 | 0.1354 |
| compound_003 | 1 | (10,1,1) | 0.18182 | 76 | 7 | 9 | 0 | 0.0000 |
| compound_003 | 2 | (10,1,1) | 0.18182 | 0 | 0 | 9 | 0 | 0.9062 |
| synthetic_001 | 1 | (10,1,1) | 0.18182 | 7 | 6 | 10 | 0 | 0.0000 |
| synthetic_001 | 2 | (10,1,1) | 0.18182 | 0 | 0 | 10 | 0 | 0.1354 |
| compound_003 | 1 | (1000,10,1) | 0.01089 | 76 | 7 | 9 | 0 | 0.0000 |
| compound_003 | 2 | (1000,10,1) | 0.01089 | 0 | 0 | 9 | 0 | 0.9062 |
| synthetic_001 | 1 | (1000,10,1) | 0.01089 | 7 | 6 | 10 | 0 | 0.0000 |
| synthetic_001 | 2 | (1000,10,1) | 0.01089 | 0 | 0 | 10 | 0 | 0.1354 |

C1a/C1b hold in every cell (PASS/FAIL table in the JSON), but the cells are
**identical across the three matrices**. The continuous variant did not make the
cost matrix matter on these fixtures.

Why: (a) all three `p*` are below 0.5, whereas the sigmoid crosses 0.5 at
`U = threshold`, so all three matrices select the same action for almost every
cycle; (b) the hard rule overrides the model action on every cycle where the
observed stage or rate-of-rise triggers, and those are the flood cycles where the
matrices could disagree. This is a property of the frozen fixtures, not a bug in
the sigmoid. An honest paper reports the ablation as neutral.

### 3.3 Why binary remains primary

- The binary rule is frozen by ADR-0018 and needs no extra assumption.
- The continuous variant adds a calibration-scale assumption (0.1 m) that is not
  validated on this network.
- The ablation shows no metric benefit on either fixture.
- Keeping the primary rule unchanged preserves comparability with S9/S9-FIX.

## 4. C.3 — Graph GRU: DEFERRED

The existing NumPy GRU is single-series `(T, features)` and the dataset builder
produces one target series. A graph GRU needs a multi-station feature tensor and
an adjacency matrix, plus a new training/validation path — more than the 60-minute
budget and a new model class rather than an ablation of the current one. Recorded
as **DEFERRED to future work**. The design report's replication of [3] (graph
does not automatically beat plain GRU) is cited as motivation, not as a measured
result; no graph numbers are claimed.

## 5. Consequences

1. `USE_UPPER_BOUND_DECISION` stays `False` in `src/harness/runner.py`; the
   default result documents record `use_upper_bound_decision: false`.
2. The three cost matrices remain illustrative, not tuned. The paper states that
   cost sensitivity was not demonstrated under either rule.
3. The fusion and graph ablations appear in the harvest's negative-results /
   future-work section as DEFERRED, with no fabricated numbers.
4. The primary-configuration statement is carried into
   `docs/PAPER_HARVEST.md` Section 5 and `docs/CLAIM_LEDGER.md` evidence text.
