# ADR-0019 - Two-mechanism framing for C1

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S9: how compound_003 and compound_003b exercise the evidence
  gate, and what the C1 result does and does not show.
- **Related:** `docs/adr/ADR-0016-cross-sensor-consistency.md`,
  `docs/adr/ADR-0018-decision-rule-and-weighting-addendum.md`,
  `manifests/compound_003.json`, `manifests/compound_003b.json`,
  `tests/test_manifest_003b.py`, `results/c1_table.md`,
  `results/cost_sensitivity.json`.

## 1. What compound_003 actually exercised

The S8 smoke produced a clean C1 win on compound_003: Arm 2
FALSE_CONFIDENCE/MISSED_FLOOD was 0/0 against Arm 1's 76/7. That win was **not**
produced by the cross-sensor consistency gate. The anchor drift is -0.03 m/h,
which normalizes to 0.03/9.45 = 0.00317/hr against the Rajghat band; it is below
the ADR-0016 tolerance of 0.005/hr. An S9 probe over the real injected replay
returned consistency 1.0 at all 20 valid anchor hours.

The observed harness driver is the ESS gate, but not at the 0.185 value quoted
in the S8 narrative. The harness result files record `ess = 0.0` at every cycle.
The replay rows carry no `gateway_id`; `qc_series` therefore gives every station
the empty gateway `""`, and `detect_common_mode` marks all three groups
CONFIRMED as soon as two stations are missing in an early hour. Once confirmed,
the state persists for the prefix, so `independence = 0` and ESS = 0.0. The
1/3 primary-only independence value is real, but it comes from the A.3 unit test
(`tests/test_ess_independence_weighting.py`), not from the harness run.

Consequence: Arm 2 abstains on all 76 unknown hours and on the observed
non-warning hours. It still warns on the hours where `y_hat` reaches the
threshold (9 on compound_003), so MISSED_FLOOD is 0 rather than 7.

## 2. compound_003b and the consistency mechanism

compound_003b raises the Rajghat drift to -0.15 m/h, which normalizes to
0.01587/hr and exceeds the 0.005 tolerance. The manifest is otherwise the
compound_003 triad: upstream gateway outage on Adityapur/Saraikela, stale hold on
Jamshedpur, heavy cached rain, clean v1 labels.

The isolated gate test (`test_003b_consistency_fires_on_real_fixture`) runs
`cross_sensor_consistency` over the real injected histories and gets 0.0 on 4 of
the 20 valid anchor hours. In the end-to-end harness the gate still does not
fire, for the same common-mode reason: the Jamsholaghat witness is filtered
because its group is CONFIRMED before the rate comparison. compound_003b's C1
result is therefore also ESS-driven: Arm 2 FALSE_CONFIDENCE/MISSED_FLOOD 0/0
against Arm 1's 76/12. Mechanism 2 is verified in isolation, not in the
end-to-end harness.

## 3. Honest framing for the paper

> The consistency gate was not exercised by compound_003 as originally injected:
> its -0.03 m/h drift is below the normalized tolerance. A stronger-drift
> companion scenario, compound_003b, tests the gate explicitly and does fire it
> in isolation on 4 of 20 valid anchor hours. In the current harness both
> scenarios produce the C1 win through the ESS abstain gate rather than through
> consistency-on-drift; the absence of gateway provenance keeps the common-mode
> hard switch CONFIRMED, so the consistency witness is never usable end-to-end.
> Both scenarios reduce FALSE_CONFIDENCE to 0 and MISSED_FLOOD to 0, but the
> result must not be described as a consistency-gate win.

## 4. Independence weighting and limitations

ADR-0018 fixes independence as the unweighted mean of PRIMARY, REDUNDANT and
UPSTREAM. The A.3 compound_002 shape gives independence 1/3 and ESS 0.185, below
ESS_MIN 0.5, so primary-only evidence cannot justify NO_WARNING. That is a
design choice, not a calibration, and belongs in the paper's limitations.

The S9 harness adds a stronger caveat: because the replay has no gateway
provenance, the observed independence is 0, not 1/3. The abstain behaviour is
more conservative than the design case, but the mechanism is not the one the
paper should claim. S10 must either supply gateway provenance or explicitly
retire the common-mode term from the harness narrative.

## Consequences

- C1 is reported as SUPPORTED on C1a/C1b at the EACM level (both pass on 4/4
  manifests), with the mechanism caveat above.
- compound_003b is kept as the stronger-drift companion and as the regression
  scenario for a future gateway-provenance fix.
- The 1/3 independence weighting and the common-mode provenance gap are both
  limitations, not tuning knobs to change inside S9.
