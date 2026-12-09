# ADR-0016 — Cross-sensor consistency as a hard ESS gate

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S7: directional disagreement detection between a healthy-looking
  anchor and healthy-looking witnesses.
- **Related:** `src/ess/consistency.py`, `src/ess/score.py`,
  `docs/adr/ADR-0015-ess-and-asymmetric-policy.md`,
  `docs/adr/ADR-0002-conventions.md` (C-5 anchor bands),
  `docs/adr/ADR-0009-jamsholaghat-threshold.md`,
  `docs/adr/ADR-0014-trust-constants.md`, `manifests/compound_003.json`.

## Context

S5 reliability detects stuck, common-mode, range, spike, stale, delay, residual
and calibration faults. It does **not** detect the compound_003 case: one sensor
drifts the wrong way while looking healthy on every individual check, and an
independent witness rises. The anchor and the witness are both "available", both
"fresh", both "healthy", yet they contradict each other directionally. A trust
score and a common-mode switch cannot see that.

## Decision

For each `(anchor, fresh independent witness)` pair:

1. Take stage history over `CONSISTENCY_WINDOW_HOURS = 6`.
2. Convert each station's change into a dimensionless rate:

   ```
   anchor_rate_norm  = (stage[anchor, t]  - stage[anchor, t-W])  / threshold[anchor]  / W
   witness_rate_norm = (stage[witness, t] - stage[witness, t-W]) / threshold[witness] / W
   ```

3. If `anchor_rate_norm - witness_rate_norm < -CONSISTENCY_TOLERANCE`, return
   `0.0` (inconsistent: the anchor is falling while the witness is rising).
4. Otherwise return `1.0`. No comparable pair also returns `1.0`: consistency
   cannot be contradicted when there is nothing to compare.

`CONSISTENCY_TOLERANCE = 0.005` (normalized rate difference, per hour). The
warning-level bands used for normalization are the ADR-0002 C-5 anchor band
(9.45 m) and the ADR-0009 Jamsholaghat band (48.32 m); unknown stations fall back
to the anchor band.

The ESS layer consumes the returned value as a **hard gate** (ADR-0015): `0`
zeroes ESS; `1` leaves the multiplicative ESS intact.

## Why per-hour, normalized by threshold

Raw metres per hour are not comparable across stations with different alert
bands. Normalizing by each station's own band makes `0.01` mean "one percent of
the station's warning band per hour" everywhere, which is what a directional
consistency check needs. Dividing by the window length makes the tolerance
independent of `W`.

## Justification of the tolerance

`0.005/hr` is half of one percent of a station band per hour. It is wide enough
to ignore ordinary gauge noise and narrow enough to catch a sustained injected
drift of the compound_003 size. This number is an engineering assumption, not a
calibrated estimate; the full sensitivity sweep is deferred to S10.

## Consequences

- Arm 2 will abstain on compound_003 in the hours where the anchor drifts below
  the witnesses. That is the demonstration, not a bug.
- Arm 1 ignores consistency entirely; it is the ungated comparison arm.
- The gate is binary and strict. A transient directional disagreement can zero
  ESS for one cycle. Because Arm 2's default is to abstain rather than to assert
  calm, this errs toward safety.
- The check needs at least `W + 1` hourly points for a pair. Shorter series
  return `1.0` rather than fabricating a contradiction.
