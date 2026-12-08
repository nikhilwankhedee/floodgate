# ADR-0006 — Arm 0 thresholds and rate-of-rise window

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** Arm 0 (P1 baseline) only; inherited by Arms 1/2 as the hard rule.
- **Related:** `docs/adr/ADR-0002-conventions.md` (C-5/C-7),
  `docs/DATA_FEASIBILITY.md` (Rajghat_1 levels), `src/config.py`,
  `src/failsafe/rule.py`.

## Context

VERIFICATION.md defines Arm 0 as "threshold + rate-of-rise only" and requires a
hard rule that can fire when the model is unavailable. The frozen documents give
CWC warning/danger levels (9.45 m / 10.36 m) but not the Arm 0 rate-of-rise
limit or its window. Leaving these to each module would make the P1 table
irreproducible.

## Decision

For the anchor `cwc-subarnarekha-rajghat` (`Rajghat_1`):

| Parameter | Value | Source |
| --- | ---: | --- |
| warning / stage threshold | 9.45 m | CWC warning level, ADR-0002 |
| danger | 10.36 m | CWC danger level, ADR-0002 |
| rate-of-rise threshold | 0.30 m/h | P1 engineering assumption (this ADR) |
| rate window | 1 hour | P1 engineering assumption (this ADR) |

1. The hard rule fires when **either** the current stage is at/above the stage
   threshold **or** the rate of rise over the window is at/above the limit.
2. A missing stage or missing rate can never fire the rule; a missing stage is
   reported as `HARD_RULE_NO_EVIDENCE`, not as safe and not as zero.
3. The rule lives in `src/failsafe/rule.py` and imports only the standard
   library; it must remain importable with `sys.modules["src.forecast"] = None`
   (T-FAILSAFE-01).
4. These are **P1 assumptions, not calibrated estimates**. They are not claimed
   as flood-frequency or hydraulic truths. 0.30 m/h is roughly 1.5x the largest
   hourly rise cleanly resolvable in the sparse hero window; P2 may fit a
   station-specific value only via a new ADR and a re-run of both arms.

## Consequences

- Arm 0 catches all 16 flood hours in the 2024-09-16..19 hero window with 0
  missed floods and 0 false alarms; it also emits `NO_WARNING` for 76 `unknown`
  hours, producing `FALSE_CONFIDENCE` (see ADR-0004 and E-0015).
- Changing either constant invalidates the P1 EACM table and requires a new ADR.
