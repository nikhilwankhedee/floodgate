# ADR-0014 — Reliability trust and QC constants

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S5 reliability layer: QC rules, trust score, availability mask,
  hard caps, and common-mode switch.
- **Related:** `src/reliability/constants.py`, `src/reliability/qc.py`,
  `src/reliability/trust.py`, `src/reliability/commonmode.py`,
  `src/reliability/independence.py`, `src/reliability/service.py`,
  `tests/test_stuck.py`, `tests/test_commonmode.py`, `tests/test_qc_flood.py`,
  `tests/test_reliability_unit.py`, `docs/ARCHITECTURE.md` (ICD-2),
  `docs/VERIFICATION.md` (T-STUCK-01, T-COMMONMODE-01, T-QC-FLOOD-01),
  `src/contracts.py` (ReliabilityRecord).

## Context

The frozen ICD-2 defines the shape and the hard implications of the reliability
record but publishes no numeric constants. The three reliability acceptance
tests need concrete thresholds: when a channel is stuck, how fast trust decays
with age, what cap applies to imputed and stale values, when a gateway outage is
common-mode, and what trust is still usable as evidence.

Without a dated decision these numbers would be re-invented in S7 and in the
paper. This ADR freezes them.

## Decision

`ReliabilityConstants` is a frozen dataclass in
`src/reliability/constants.py`. Values:

| Constant | Value | Rationale |
| --- | ---: | --- |
| `R_0` | 1.0 | Neutral trust before any penalty. |
| `LAMBDA_AGE_PER_HOUR` | 0.1 | Exponential freshness decay; half-life ~6.9 h, so a 10 h old reading retains ~37% freshness. |
| `STUCK_PENALTY` | 0.3 | A frozen channel is weak evidence even when its packets arrive. |
| `RESIDUAL_PENALTY` | 0.5 | A bad model residual halves trust. |
| `CAL_PENALTY` | 0.5 | A bad calibration state halves trust. |
| `R_IMP` | 0.3 | Hard cap when a value is imputed. Stricter than the P0 contract cap 0.35, so ICD-2 validation always passes. |
| `R_STALE` | 0.2 | Hard cap when a value is stale. Stricter than the P0 contract cap 0.35. |
| `TRUST_MIN` | 0.5 | Below this a reading cannot be the sole basis of a high-confidence action; availability drops. |
| `STUCK_WINDOW_HOURS` | 3 | Three consecutive identical readings define a stuck channel. |
| `SPIKE_K` | 4.0 | Spike if one-step change exceeds 4x the rolling value std (floor 0.05 m to avoid a zero-std trap). |
| `DRIFT_WINDOW_HOURS` | 24 | One-day window for the sustained-slope rule. |
| `DRIFT_THRESHOLD` | 0.2 | Sustained rolling-mean slope in m/h; a smooth +0.15 m/h flood rise stays below it. |
| `STALE_HOURS` | 3 | A reading older than 3 h at evaluation time is stale. |
| `DELAY_HOURS` | 2 | Arrival later than event by more than 2 h is delayed. |
| `COMMONMODE_WINDOW_HOURS` | 3 | Suspect hours within 3 h belong to the same common-mode episode. |
| `COMMONMODE_CONFIRM_HOURS` | 2 | Two or more suspect hours in one episode confirm common mode; one hour is SUSPECT only. |

Trust is the transparent multiplicative form in `src/reliability/trust.py`:

```
raw = R_0 * exp(-LAMBDA_AGE_PER_HOUR * age_hours)
        * (0 if not range_ok else 1)
        * (STUCK_PENALTY if stuck else 1)
        * (RESIDUAL_PENALTY if not residual_ok else 1)
        * (CAL_PENALTY if not calibration_ok else 1)
trust = clip(raw, 0, 1)
if imputed: trust = min(trust, R_IMP)
if stale:   trust = min(trust, R_STALE)
```

These are engineering assumptions, not calibrated estimates. The sensitivity
sweep in P2-S10 will test whether the C1 outcome is robust to +/-50% on each
constant. If C1 is not robust to a constant, that constant will be reported in
the paper's limitations section.

Two semantic notes, both deliberate:

- **Stale covers held-last information.** Evaluation is streaming: by default a
  reading is QC'd at its own `arrival_time`. A gateway that re-sends a frozen
  packet with an old `event_time` ages, so it becomes both `stale` and `delay`.
  A live sensor that sends fresh timestamps with an unchanged value becomes
  `stuck` and loses availability without being called stale. T-STUCK-01 uses
  the held-last form, matching VERIFICATION.md's "frozen during a real rise".
- **Drift is a sustained slope, not a level step.** The rule needs two full
  `DRIFT_WINDOW_HOURS` windows, so series shorter than 48 hourly points never
  fire it. This is intentional and is why a clean +0.15 m/h rise cannot be
  flagged (T-QC-FLOOD-01).

## Alternatives considered

- **Quantile-based QC thresholds** — rejected: there are too few high-flow
  residuals per regime (only 30 hours >= 9.45 m in 20,019 verified readings) to
  estimate per-regime quantiles honestly.
- **Learned thresholds** — rejected: no labelled fault set exists and P2 forbids
  a learned detector (ARCHITECTURE [3]).
- **Probabilistic trust** — rejected: the ICD-2 contract calls trust a
  heuristic weight, not a probability; treating it as one would be a fabricated
  calibration claim.

## Consequences

- T-STUCK-01, T-COMMONMODE-01, and T-QC-FLOOD-01 depend on these constants; any
  change requires a new ADR and a re-run of those tests.
- `R_IMP = 0.3` and `R_STALE = 0.2` are stricter than the P0 contract caps
  (`R_IMP = R_STALE = 0.35` in `src/contracts.py`). The frozen contract remains
  untouched; the reliability layer simply never approaches its ceiling.
- A stuck channel that keeps sending fresh timestamps is capped only by
  `STUCK_PENALTY * freshness`; at zero age that is 0.3, which is below
  `TRUST_MIN` but above `R_STALE`. It is still flagged unavailable, so it cannot
  be the sole basis of a high-confidence action. The `R_STALE` assertion in
  T-STUCK-01 applies to the held-last form used there.
- The common-mode switch is binary and group-wide: SUSPECT and CONFIRMED both
  make independence False. There is no partial independence credit.
