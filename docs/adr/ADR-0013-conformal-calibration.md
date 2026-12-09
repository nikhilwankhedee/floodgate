# ADR-0013 — Rolling split-conformal calibration for the upper bound

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 calibration layer: the calibrated upper bound `U_{t+h}` and the
  `CALIBRATED | UNDERSAMPLED | STALE_BUFFER` states of ICD-3.
- **Related:** `src/calibration/conformal.py`, `tests/test_conformal.py`,
  `docs/adr/ADR-0002-conventions.md` (C-6), `docs/adr/ADR-0004-labels-and-eacm.md`,
  `src/calibration/README.md`.

## Context

The decision policy needs an upper bound `U_{t+h}` that is honest when the model
is wrong, without a cloud service and without a new dependency. MAPIE is not
permitted in P2, and quantile regression would require re-training the GRU with a
different loss. The calibration device must therefore be small, auditable, and
standard library + NumPy only.

Calibration error is regime-dependent: a residual buffer fitted on normal flows
does not bound high-flow error. The device must know when it has too little data
to say anything and must say so rather than invent a radius.

## Decision

1. **Residual buffer.** Keep a rolling buffer of absolute residuals
   `|y - y_hat|` per stage regime. The streaming variant keeps the most recent
   `maxlen` residuals (default 240) per regime.
2. **Regime bins** are fixed stage levels, not learned clusters:
   * `LOW` — stage < 7.0 m;
   * `NORMAL` — 7.0 m <= stage < 9.45 m;
   * `HIGH` — stage >= 9.45 m (the ADR-0002 warning level).
   A missing stage is classified `HIGH`, the conservative choice: an absent
   reading never licenses a narrow bound.
3. **Minimum sample size** `N_MIN_RESIDUALS = 6`, per ADR-0002 C-6 (N = 6). A
   regime with fewer than six residuals returns `UNDERSAMPLED` and **no upper
   bound** (`upper_bound` is null, evidence is `INSUFFICIENT`).
4. **Radius** is the finite-sample split-conformal `1 - alpha` quantile of the
   absolute residuals: sort ascending, take index
   `ceil((n + 1) * (1 - alpha)) - 1`, clipped to `[0, n - 1]`. `alpha` is
   configurable and defaults to 0.1.
5. **No unconditional guarantee.** The radius is a calibration device, not a
   theorem. Under temporal dependence, non-stationarity, or drift the exchangeability
   assumption behind split conformal does not hold, so the nominal `1 - alpha`
   coverage is not guaranteed. Results must be reported as empirical coverage,
   never as a proof.

## Evidence

`tests/test_conformal.py` pins the three behaviours this ADR relies on:

* five residuals in a regime return `UNDERSAMPLED` and no upper bound;
* ten residuals return the finite-sample `1 - alpha` quantile (for `n = 10`,
  `alpha = 0.1` that is the maximum residual, the conservative finite-sample
  quantile);
* `LOW`, `NORMAL`, and `HIGH` radii are computed independently, and adding a
  residual to one regime does not move another regime's radius.

## Consequences

- At Rajghat_1 the `HIGH` bin will usually be `UNDERSAMPLED`. The verified
  2021-2025 series has 20,019 valid hourly readings, of which only 30 are at or
  above 9.45 m and 20 at or above 10.36 m, forming 7 warning-level and 6
  danger-level episodes. A 240-residual buffer is therefore dominated by
  `LOW`/`NORMAL` residuals and cannot fill `HIGH` from ordinary hours.
- High-flow upper bounds will frequently be absent. That is honest and must be
  reported in every P2 EACM; it must not be silently replaced by a wider
  uncalibrated bound or by borrowing the `NORMAL` radius.
- Missing stages are treated as `HIGH`, so an all-missing replay yields
  `UNDERSAMPLED` rather than a fabricated bound. This biases toward caution, not
  toward false confidence.
- The calibrator can be serialised and restored (`as_dict` / `from_dict`) so a
  run's calibration state is reproducible and auditable.

## Alternatives considered

* **Quantile regression heads on the GRU** — rejected for P2: it requires a
  different training loss and a re-train of the shared weights, and it still
  needs the same sample-size honesty.
* **MAPIE** — rejected: dependency not permitted in P2.
* **A single global residual quantile** — rejected: it hides the regime
  dependence and would under-bound high flows.
* **Parametric Gaussian interval** — rejected: assumes a residual distribution
  the data does not justify and would fabricate a radius when the buffer is
  empty.
