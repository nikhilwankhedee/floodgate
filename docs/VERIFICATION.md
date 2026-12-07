# FloodGate — Frozen Verification Strategy

## Claim under test

C1: Under compound sensor failure, an evidence-gated warning policy (Arm 2)
reduces the false-confidence and missed-flood cells of the Evidence-Action
Confusion Matrix relative to an ungated calibrated forecaster (Arm 1), without
eliminating useful warnings, and at a bounded lead-time cost.

## Three-arm experiment harness (non-negotiable)

Arm 0: threshold + rate-of-rise only; no calibration; no ESS; no abstain; hard rule YES.
Arm 1: GRU (or best baseline); rolling split-conformal; ESS NO; abstain NO; hard rule YES (logged, not gating).
Arm 2: GRU (or best baseline); rolling split-conformal; ESS YES; abstain YES; hard rule YES.

All three arms run on identical replay input, identical seeds, identical fault
manifests. The harness is built in P1, before the GRU. C1 is Arm 2 vs Arm 1.
Arm 0 exists so the demo survives if the GRU fails.

## Requirements-to-test traceability

R-01 Runs with no Internet                         -> T-OFFLINE-01
R-02 Deterministic replay                          -> T-REPLAY-01
R-03 Missing != safe                               -> T-STALE-01, T-STUCK-01
R-04 Common-mode failure not treated as consensus   -> T-COMMONMODE-01
R-05 Boots to UNCERTAIN on lost state              -> T-RESTART-01
R-06 Fail-safe independent of ML                   -> T-FAILSAFE-01
R-07 QC does not flag real floods                  -> T-QC-FLOOD-01
R-08 No future leakage                             -> T-LEAK-01 (CI)
R-09 Graph is ablation, not default                -> T-ABLATION-01
R-10 Evidence-gated policy reduces false confidence -> T-COMPOUND-01 + EACM
R-11 Calibration honest under regime shift         -> T-CAL-01
R-12 No fabricated numbers                         -> T-CLAIM-01
R-13 Local alarm never silent-fails                -> T-ALARM-01
R-14 Durable log survives kill -9                  -> T-DURABLE-01
R-15 GSM optional, non-blocking                    -> T-GSM-01

## Mandatory acceptance tests

T-OFFLINE-01  full replay, loopback-only network namespace, Wi-Fi off, GSM
  unplugged. Pass: inference, map, local alert, append-only log, UI all function;
  no outbound connection attempted. Fail action: any network call in alert path
  is a release blocker.

T-REPLAY-01  frozen weights, scaler, calibration buffer, fault manifest, seed.
  Pass: two runs produce byte-identical alert log (modulo issued_at wall-clock
  field, which uses monotonic-derived time). Fail: any nondeterminism is a
  release blocker.

T-STALE-01  upstream held-last-value for N hours; downstream rising. Pass:
  Arm 2 does NOT emit high-confidence NO_WARNING; ESS drops; state is DEGRADED
  or ABSTAIN. Fail: high-confidence NO_WARNING is the catastrophic cell;
  release blocker.

T-COMMONMODE-01  two neighbouring sensors lost via shared gateway. Pass:
  independence term -> 0; ESS below ESS_min; cross-sensor consistency not used
  as independent evidence; abstain or degrade. Fail: consensus-treated-as-
  independent is a release blocker.

T-STUCK-01  one sensor frozen during a real rise. Pass: trust <= r_stale/r_imp
  cap; fusion continues with independent evidence; no high-confidence alert
  based solely on the stuck sensor.

T-RESTART-01  kill -9 during an active warning; restart. Pass: boot state =
  UNCERTAIN; no duplicate high-confidence alert for an already-logged alert_id;
  pending alerts preserved; operator banner shown. Fail: booting into READY or
  NO_WARNING is a release blocker.

T-FAILSAFE-01  GRU disabled / model load failed; hard-rule conditions met.
  Pass: buzzer fires; alert logged with hard_rule_fired=true; reason =
  HARD_RULE_TRIGGERED.

T-QC-FLOOD-01  clean synthetic flood rise (no faults). Pass: zero QC false-flags
  on the rise. Fail: flagging the real flood as a fault is a release blocker.

T-LEAK-01  every feature row checked: feature.event_time <= issue_time. Pass:
  CI fails on any violation. Runs on every commit.

T-ABLATION-01  Arm 1 plain GRU vs Arm 1 graph GRU, blocked splits. Pass: plain
  GRU is the shipping default; graph GRU ships only if strictly better on
  held-out events; otherwise documented as a negative result.

T-CAL-01  residuals by regime (LOW/NORMAL/HIGH). Pass: empirical coverage
  reported per regime; bins with < N_min residuals flagged UNDERSAMPLED and
  excluded from calibration claims.

T-COMPOUND-01 (hero test, C1)  compound manifest: heavy-rain forcing + shared
  gateway outage + one drifting gauge + one stale upstream. Pass (Arm 2 vs
  Arm 1): Arm 2 false-confidence count < Arm 1 (strict); Arm 2 missed-flood
  count <= Arm 1 (non-inferior); Arm 2 useful-warning count >= Arm 1 - delta
  (delta declared, e.g., 10% of events); Arm 2 abstain rate reported. Fail: if
  Arm 2 >= Arm 1 on false-confidence, C1 is falsified and reported honestly.

T-CLAIM-01  every number in UI, slides, paper traces to a result file with
  commit hash, seed, manifest, data version. Fail: untraceable number is a
  release blocker.

T-DURABLE-01  kill -9 mid-write. Pass: no partial record accepted; seq gaps
  detectable; pending alerts preserved.

T-ALARM-01  buzzer disconnected. Pass: ALARM_FAILED logged and surfaced in UI;
  system does not claim the alarm succeeded.

T-GSM-01  modem unplugged. Pass: inference latency unchanged; SMS queued and
  labeled OPTIONAL_DISABLED.

## Evidence-Action Confusion Matrix (EACM) — definition, frozen

Rows = truth (from held-out event labels; "unknown/unobservable" is a declared
label for periods where the ground-truth anchor itself fails quality threshold).
Columns = system action.

             | NO_WARNING      | WARN             | ABSTAIN
  flood      | MISSED_FLOOD ❌ | CORRECT_WARN ✅  | SAFE_ABSTAIN ⚠️
  no flood   | CORRECT_SILENCE✅| FALSE_ALARM ❌   | COSTLY_ABSTAIN ⚠️
  unknown    | FALSE_CONFIDENCE❌❌| UNSUPPORTED_WARN❌| CORRECT_ABSTAIN ✅

Primary metric for C1: count of FALSE_CONFIDENCE + MISSED_FLOOD under compound
faults. Lower is better. Secondary: CORRECT_ABSTAIN rate, CORRECT_WARN count,
FALSE_ALARM rate. Reported per fault class x per arm. This is the paper's Figure 1.

## Metric manifest (secondary)

Forecast: MAE, RMSE, bias, peak timing error, event precision/recall/F1/CSI,
missed-flood rate, lead time, inference latency.
Reliability: fault detection delay, false-flag rate, quality-state confusion,
trust calibration plot.
Uncertainty/decision: Brier, reliability diagram, empirical one-sided coverage
by regime x quality, interval width, abstain rate, expected cost, Pareto curve
(abstain vs false-confidence).
Offline/systems: replay determinism hash, boot state audit, alarm-failure log,
latency under modem-off.

## Demonstration script (90 seconds, laptop-only)

1 Show map + evidence panel, nominal replay
2 Run T-STALE-01
3 Run T-COMMONMODE-01
4 Run T-FAILSAFE-01
5 Run T-COMPOUND-01, Arm 1 (standard AI: high-confidence NO_WARNING -> catastrophic cell)
6 Run T-COMPOUND-01, Arm 2 (FloodGate: abstain + hard rule fires buzzer)
7 Show EACM table (3 arms x 6 fault classes)
8 Unplug network, rerun step 6
9 Stop talking; show the EACM table

Cut order if late: graph GRU -> SMS -> XGBoost -> HuberMean ablation. Never cut
T-COMPOUND-01, EACM, T-OFFLINE-01, T-FAILSAFE-01, T-RESTART-01.

## TRR gate (exit criteria before implementation starts)

- [ ] This document accepted by CTO
- [ ] Data feasibility report confirms one catchment, resolution locked, event
      definition locked, event count >= minimum N declared
- [ ] Repo skeleton with event-store schema, ICD-1..4 Pydantic models, fault
      manifest schema, EACM computation stub, three-arm harness stub, CI with
      T-LEAK-01
- [ ] T-OFFLINE-01, T-REPLAY-01, T-FAILSAFE-01, T-RESTART-01 have failing tests
      written first (TDD for the safety spine)
- [ ] Scope Freeze memo committed to repo root
