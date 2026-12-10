# FloodGate — Engineering Log

Claim status changes are governed by docs/CLAIM_LEDGER.md; every status change cites an entry here.


**Status:** active from P0 acceptance.
**Rule:** append-only. New entries are added at the bottom; earlier entries are
never edited or deleted. Entry IDs are monotonic (`E-0001`, `E-0002`, ...).
**Traceability:** every entry carries a commit, references, and a status. A
result cited by an entry must also satisfy T-CLAIM-01 (commit, seed,
`manifest_id`, `data_version`).

**Status vocabulary:** `DONE` (recorded and complete), `OPEN` (in progress),
`BLOCKED` (waiting on a dependency), `WITHDRAWN` (superseded; kept for history).

---

## E-0001

- **Date:** 2026-12-07T21:14:02+05:30
- **Category:** SCOPE
- **Actor:** CTO-gate
- **Commit:** `7e7e3fb`
- **Refs:** `docs/SCOPE_FREEZE.md`, `docs/adr/ADR-0001-cwc-sentinel-rule.md`,
  `docs/adr/ADR-0002-conventions.md`
- **Status:** DONE
- **Observation:** P0 gate accepted after four-blocker remediation;
  PIVOT_DECISION NORMAL (sub-daily); honest claim is sub-daily stage with daily
  rainfall forcing; no convective flash-flood claim permitted.

---

## E-0002

- **Date:** 2026-12-07T21:14:02+05:30
- **Category:** DATA
- **Actor:** Agent (post-gate)
- **Commit:** `7e7e3fb`
- **Refs:** `docs/DATA_FEASIBILITY.md` (§4.1, §5.1, §6),
  `docs/data_feasibility_evidence.json`, `docs/adr/ADR-0002-conventions.md` (C-7)
- **Status:** DONE
- **Observation:** Rainfall forcing is daily, not sub-daily. IMD Pune 0.25°
  gridded daily NetCDF is GATED (no direct download verified); INDOFLOODS
  precipitation is daily event accumulation (`T1d..T10d`) and historical only.
  INDOFLOODS level/event coverage ends 2020-05-27, the CWC resource labelled
  "1991–2020" actually covers 2019-06-12..2020-12-31, and the recent CWC series
  starts 2021-01-01, so no INDOFLOODS label overlaps 2021–2025. The 2021–2025
  truth labels are therefore derived from CWC warning/danger exceedance
  (ADR-0002 C-7). No observed rainfall is verified for 2021–2025; the only
  rainfall forcing there is the declared cached scenario.

---

## E-0003

- **Date:** 2026-12-07T21:14:02+05:30
- **Category:** DECISION
- **Actor:** Agent (post-gate)
- **Commit:** `7e7e3fb`
- **Refs:** `docs/adr/ADR-0001-cwc-sentinel-rule.md`,
  `docs/DATA_FEASIBILITY.md` §6, `tests/test_sentinel_rule.py`,
  `tests/fixtures/sentinel_cases.jsonl`
- **Status:** DONE
- **Observation:** ADR-0001 accepted: exact `0.0` → MISSING; value strictly
  `< -10.0 m` → MISSING/INVALID; every other numeric value VALID, including
  `0.02 m` and `-0.01 m`. Evidence from the full 421,469-row file: 0 literal
  `0.0` values, 0 blank stage cells, and 31 large negatives across 7 stations;
  Rajghat_1 is clean (0 zeros, 0 negatives, 3.80–11.05 m). The earlier P0 claim
  that "empty stage cells = 0" was not supported by the file and is
  **withdrawn**; the `0.0` branch is a defensive contract for other CWC
  resources. Coercions are logged with provenance and can only reduce
  confidence; they must never become high-confidence evidence.

---

## E-0004

- **Date:** 2026-12-07T21:14:02+05:30
- **Category:** DECISION
- **Actor:** Agent (post-gate)
- **Commit:** `7e7e3fb`
- **Refs:** `docs/adr/ADR-0002-conventions.md`, `docs/SCOPE_FREEZE.md`,
  `manifests/*.json`, `src/contracts.py`
- **Status:** DONE
- **Observation:** ADR-0002 accepted, freezing six conventions:
  **C-3** `device_id = cwc-subarnarekha-<station-slug>`;
  **C-5** episode = maximal run of consecutive above-threshold hourly readings,
  closed by one sub-threshold reading;
  **C-6** minimum N = 6 danger-level episodes;
  **C-7** label window 2019-06-12..2020-05-27 from INDOFLOODS, with 2021–2025
  labelled from CWC threshold exceedance;
  **C-8** `data_version = cwc-nwdp-river-water-level-hourly-subarnarekha-2021-2025@<fetch-date>`;
  **C-9** timestamps in IST (`+05:30`).
  `docs/SCOPE_FREEZE.md` points to ADR-0002; D1–D12 are unchanged.

---

## E-0005

- **Date:** 2026-12-08T09:19:18+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `d1cd443`
- **Refs:** `docs/adr/ADR-0001-cwc-sentinel-rule.md`
- **Status:** DONE
- **Observation:** ADR-0001 sentinel rule evidence expanded: across 421,469 rows there are 0 literal 0.0 values, 0 blank stage cells, and 31 negative values across 7 stations (13.42–852.52 m). Rajghat_1 has 0 zeros and 0 negatives. The earlier P0 claim that CWC encodes gaps as 0.0 is withdrawn; the 0.0 branch is retained only as a defensive contract for other CWC files.
- **Decision:** None — evidence expansion of E-0003.
- **Impact:** paper, verification.
- **Next:** none.

---

## E-0006

- **Date:** 2026-12-08T11:05:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `452b783`
- **Refs:** `tests/test_durable.py`, `src/store/event_store.py`,
  `src/store/sqlite_store.py`, `docs/adr/ADR-0003-event-store-backend.md`
- **Status:** DONE
- **Observation:** T-DURABLE-01 GREEN: `pytest -m safety_spine -k durable` ->
  1 passed. After a kill -9 mid-write the JSONL store accepts only the one
  complete record, reports `partial_tail_bytes > 0`, and never returns the
  partial tail. SQLite WAL parity and UPDATE/DELETE abort triggers are covered
  by `tests/test_store.py`.
- **Decision:** JSONL is the log of record; SQLite WAL is the queryable copy
  (ADR-0003).
- **Impact:** durability, replay hashing, alarm log-first.
- **Next:** none.

---

## E-0007

- **Date:** 2026-12-08T11:06:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `0ed9127`
- **Refs:** `tests/test_leak.py`, `src/forecast/features.py`,
  `ci/leak_check.py`
- **Status:** DONE
- **Observation:** T-LEAK-01 GREEN: `pytest -m safety_spine -k leak` -> 1
  passed. Every Arm 0 feature row satisfies `event_time <= issue_time`; the CI
  leak gate returns 0 on the serialized rows. Missing values stay `None` and are
  never converted to stage 0.
- **Decision:** None — implements the frozen leak rule.
- **Impact:** features, decision, EACM joins.
- **Next:** none.

---

## E-0008

- **Date:** 2026-12-08T11:07:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `222fe4a`
- **Refs:** `tests/test_failsafe.py`, `src/failsafe/rule.py`,
  `src/failsafe/service.py`, `src/alarm/`
- **Status:** DONE
- **Observation:** T-FAILSAFE-01 GREEN: `pytest -m safety_spine -k failsafe` ->
  1 passed. With `sys.modules["src.forecast"] = None`, the hard rule still
  triggers on threshold/rate-of-rise and fires the buzzer. A missing stage
  cannot fire and is reported as `HARD_RULE_NO_EVIDENCE`. `UsbAlarm` honestly
  reports `ALARM_FAILED` when no hardware is present.
- **Decision:** None — the safety spine is independent by construction.
- **Impact:** safety, demo, P3 hardware.
- **Next:** none.

---

## E-0009

- **Date:** 2026-12-08T11:08:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `0928877`
- **Refs:** `tests/test_restart.py`, `src/startup/state.py`,
  `src/startup/supervisor.py`, `src/startup/crash_harness.py`
- **Status:** DONE
- **Observation:** T-RESTART-01 GREEN: `pytest -m safety_spine -k restart` ->
  1 passed. After kill -9 mid-alert, the durable marker survives and
  `read_boot_state` returns `UNCERTAIN` even though the last written state was
  `READY`. The pending alert marker is preserved for operator action.
- **Decision:** A stale crash marker always outranks a prior `READY`.
- **Impact:** boot, demo, alert durability.
- **Next:** none.

---

## E-0010

- **Date:** 2026-12-08T11:09:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `36ea4f2`
- **Refs:** `tests/test_offline.py`, `src/decision/alert_path.py`,
  `src/decision/engine.py`, `src/ui/state.py`
- **Status:** DONE
- **Observation:** T-OFFLINE-01 GREEN: `pytest -m safety_spine -k offline` ->
  1 passed. The guard records zero outbound socket/DNS attempts while the alert
  path runs features -> hard rule -> alert log -> alarm -> static UI stub. The
  UI writes local HTML/JSON/PNG only.
- **Decision:** Missing evidence maps to `NO_WARNING` + `EVIDENCE_INSUFFICIENT`
  in Arm 0; this ungated behaviour is what the EACM must expose.
- **Impact:** offline claim, demo, P2 abstain baseline.
- **Next:** none.

---

## E-0011

- **Date:** 2026-12-08T11:10:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `5ac67e3`
- **Refs:** `tests/test_replay.py`, `src/decision/replay.py`,
  `src/determinism.py`, `docs/adr/ADR-0005-deterministic-replay.md`
- **Status:** DONE
- **Observation:** T-REPLAY-01 GREEN: `pytest -m safety_spine -k replay` -> 1
  passed. Two runs with seed 42, `compound_001` and the same replay produce
  byte-identical, non-empty alert logs. IDs are seeded valid UUID4s; hashed
  timestamps come from the data, not the wall clock.
- **Decision:** Seeded UUID4 + data-derived issue time (ADR-0005).
- **Impact:** reproducibility, EACM traceability.
- **Next:** none.

---

## E-0012

- **Date:** 2026-12-08T11:20:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `e7911b2`
- **Refs:** `tests/test_harness.py`, `src/harness/runner.py`
- **Status:** DONE
- **Observation:** Harness skeleton GREEN. Arm 0 runs end to end and its result
  carries `commit`, `seed`, `manifest_id`, `data_version`. Arms 1 and 2 are
  dispatched but raise `NotImplementedError` with an explicit P2 message; no
  model, calibration, ESS or abstain code exists.
- **Decision:** None — arming order is fixed by `docs/VERIFICATION.md`.
- **Impact:** P2 adds arms without changing the harness contract.
- **Next:** P2.

---

## E-0013

- **Date:** 2026-12-08T11:21:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `e7911b2`
- **Refs:** `src/harness/runner.py`, `docs/VERIFICATION.md` (T-CLAIM-01)
- **Status:** DONE
- **Observation:** Result schema v1 is frozen as
  `floodgate.result.v1`. Every result document must contain `commit`, `seed`,
  `manifest_id` and `data_version`; `write_result` raises if any is missing.
  Per-manifest EACM documents live in `results/eacm/<manifest_id>.json`.
- **Decision:** Freeze schema v1 before any result is cited.
- **Impact:** every P1/P2 number is traceable; no hand-edited result files.
- **Next:** P2 reuses the same schema for Arms 1/2.

---

## E-0014

- **Date:** 2026-12-08T11:22:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `e7911b2`
- **Refs:** `tests/test_eacm.py`, `src/evaluate/eacm.py`,
  `docs/VERIFICATION.md` (EACM), `docs/adr/ADR-0004-labels-and-eacm.md`
- **Status:** DONE
- **Observation:** EACM unit tests GREEN: all nine cells map exactly once,
  `ADVISORY/WARNING/EMERGENCY -> WARN`, unknown + `NO_WARNING` is
  `FALSE_CONFIDENCE`, and the primary metric is
  `FALSE_CONFIDENCE + MISSED_FLOOD`. The markdown renderer shows all three truth
  rows and the total.
- **Decision:** Mapping frozen in ADR-0004.
- **Impact:** P1 exit table; P2 Arm comparison.
- **Next:** none.

---

## E-0015

- **Date:** 2026-12-08T11:30:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `e7911b2`
- **Refs:** `results/eacm/p1_arm0_eacm.md`,
  `results/eacm/compound_001.json`, `results/eacm/random_001.json`,
  `results/eacm/correlated_001.json`, `results/eacm/stale_001.json`,
  `results/eacm/noise_001.json`, `results/eacm/drift_001.json`,
  `scripts/run_p1_exit.py`
- **Status:** DONE
- **Observation:** M9 T-COMPOUND-01, Arm 0, hero window 2024-09-16..19, truth
  Rajghat_1 warning exceedance (>= 9.45 m). For every fault class the EACM is
  identical: flood {MISSED_FLOOD 0, CORRECT_WARN 16, SAFE_ABSTAIN 0};
  no flood {CORRECT_SILENCE 4, FALSE_ALARM 0, COSTLY_ABSTAIN 0};
  unknown {FALSE_CONFIDENCE 76, UNSUPPORTED_WARN 0, CORRECT_ABSTAIN 0};
  total 96; primary = 76. Seeds: random 4201, correlated 4202, stale 4203,
  noise 4204, drift 4205, compound 4206. All six result files carry the four
  provenance fields; Arms 1/2 are `NOT_IMPLEMENTED_P2` and contribute no
  numbers.
- **Decision:** Report the table as an Arm 0 baseline only. No C1/C1a/C1b claim
  is supported.
- **Impact:** paper Figure 1 placeholder; P2 baseline.
- **Next:** P2 must run Arms 1 and 2 on the same input before any claim moves.

---

## E-0016

- **Date:** 2026-12-08T11:31:00+05:30
- **Category:** WIN
- **Actor:** Agent
- **Commit:** `e7911b2`
- **Refs:** E-0015, `results/eacm/p1_arm0_eacm.md`
- **Status:** DONE
- **Observation:** First real, traceable EACM table exists. Arm 0 caught all 16
  flood hours (`CORRECT_WARN = 16`, `MISSED_FLOOD = 0`) and raised no false
  alarms on the 4 observed safe hours (`FALSE_ALARM = 0`). The 76 unknown hours
  became `FALSE_CONFIDENCE`, so the primary metric is 76, driven entirely by
  missing data mapped to `NO_WARNING`.
- **Decision:** Call this a traceability win and a safety baseline, not a
  performance win.
- **Impact:** honest demo framing; the P2 abstain gate has a concrete target.
- **Next:** P2 Arm 2 must reduce `FALSE_CONFIDENCE` on `unknown` hours.

---

## E-0017

- **Date:** 2026-12-08T11:32:00+05:30
- **Category:** RISK
- **Actor:** Agent
- **Commit:** `e7911b2`
- **Refs:** E-0015, `manifests/*_001.json`, `src/config.py`
- **Status:** OPEN
- **Observation:** All six P1 fault manifests target upstream nodes
  (Adityapur, Saraikela, Chandil Dam, Ghatsila, Jamshedpur, Jamsholaghat) and
  never the anchor Rajghat. Arm 0 is anchor-only, so its EACM is byte-for-byte
  invariant across the six fault classes. P1 therefore cannot yet demonstrate
  fault-class separation, and the compound class is not harder than the others
  for this baseline.
- **Decision:** Record as a risk, not a result. Do not claim the compound arm
  "passed" as a safety improvement.
- **Impact:** P2 must either (a) add anchor-targeted faults for a harder hero
  test, or (b) ensure Arms 1/2 consume upstream evidence so the classes differ.
  The 76 `FALSE_CONFIDENCE` cells also confirm the expected ungated-baseline
  weakness the abstain gate must reduce.
- **Next:** resolve in P2 before C1 is evaluated; keep C1/C1a/C1b `UNSUPPORTED`.

---

## E-0018

- **Date:** 2026-12-08T12:10:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `6e690e3`
- **Refs:** `docs/adr/ADR-0007-hero-window.md`,
  `docs/adr/ADR-0008-evidence-stations.md`, `results/eacm/p1_arm0_eacm.md`,
  `results/eacm/{random_001,correlated_001,stale_001,noise_001,drift_001,compound_001}.json`,
  `scripts/run_p1_exit.py`
- **Status:** DONE
- **Observation:** Post-ADR-0007 re-run of T-COMPOUND-01, Arm 0, on the ADR-0007
  hero window `2024-09-17T00:00:00+05:30 .. 2024-09-21T00:00:00+05:30` with the
  ADR-0008 manifests (redundant evidence stations now faulted). Every fault
  class again yields the same EACM: flood {MISSED_FLOOD 0, CORRECT_WARN 16,
  SAFE_ABSTAIN 0}; no flood {CORRECT_SILENCE 4, FALSE_ALARM 0, COSTLY_ABSTAIN 0};
  unknown {FALSE_CONFIDENCE 76, UNSUPPORTED_WARN 0, CORRECT_ABSTAIN 0}; total 96;
  primary = 76; joined = 96, unlabelled = 0. Seeds unchanged: random 4201,
  correlated 4202, stale 4203, noise 4204, drift 4205, compound 4206. The
  archived pre-ADR-0007 table is `results/eacm/p1_arm0_eacm_pre_adr0007.md`.
- **Decision:** Report this as the P1 Arm 0 baseline for the ADR-0007 window. No
  C1/C1a/C1b claim is supported.
- **Impact:** supersedes E-0015 as the current P1 exit table; the old table is
  retained as history.
- **Next:** P1-FIX stops here; P2 must run Arms 1 and 2 before any claim moves.

---

## E-0019

- **Date:** 2026-12-08T12:11:00+05:30
- **Category:** RISK
- **Actor:** Agent
- **Commit:** `6e690e3`
- **Refs:** E-0018, `docs/adr/ADR-0008-evidence-stations.md`,
  `manifests/compound_002.json`, `results/eacm/p1_arm0_eacm.md`
- **Status:** OPEN
- **Observation:** Fault classes still do not differentiate: all six ADR-0008
  manifests produce identical EACM cell counts (16/4/76, primary 76). This is
  expected, not a regression: Arm 0 is anchor-only (`build_feature_rows`
  resolves `ANCHOR.device_id = cwc-subarnarekha-rajghat`), and ADR-0008 makes the
  anchor a permanent non-target. Faulting Jamsholaghat/Ghatsila/Jamshedpur or
  the upstream drivers therefore cannot change Arm 0's decisions. The compound
  class is not harder than the single classes for this baseline.
- **Decision:** Classify E-0019 as RISK, not WIN. Do not claim fault-class
  separation, compound robustness, or C1/C1a/C1b. Do not begin the P2 redesign.
- **Impact:** The ADR-0008 manifests correctly stress the evidence a P2
  reliability/ESS layer will consume, but P1 has no arm that reads that
  evidence. The 76 `FALSE_CONFIDENCE` cells remain the ungated-baseline
  weakness.
- **Proposed P2 redesign (not started):** (1) implement Arm 1/Arm 2 so the
  decision consumes the redundant evidence stations with an explicit
  reliability/ESS/common-mode gate; (2) evaluate the second hero,
  `compound_002` (correlated loss of both primary witnesses while the anchor is
  present), and require it to be harder than any single class; (3) keep
  `compound_001` as the first hero. The anchor stays truth-only and is never
  faulted.
- **Next:** CTO audit of P1-FIX. P2 waits for "P1 FINAL ACCEPTED."

---

## E-0020

- **Date:** 2026-12-09T09:00:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `2bdb44c`
- **Refs:** `docs/adr/ADR-0009-secondary-truth.md`,
  `docs/secondary_truth_scan.json`, `scripts/scan_secondary_truth.py`
- **Status:** DONE
- **Observation:** ADR-0009 accepted. No secondary truth anchor qualifies.
  Scan: Rajghat_1 20.8%, Jamsholaghat 20.8%, Ghatsila 1.0%. The 76 unknown
  hours are shared (0 same-hour overlap), so LOCF cannot recover them. v1 labels
  kept; 76/96 unknown hours must be reported honestly in every P2 EACM.
- **Evidence:** `docs/secondary_truth_scan.json`; ADR-0009 table (valid/flood/
  no_flood/unknown = 20/16/4/76 for Rajghat_1 and Jamsholaghat, 1/1/0/95 for
  Ghatsila).
- **Decision:** Keep v1 labels. Do not regenerate `data/derived/labels/`; there
  is no qualifying secondary anchor, so the label-changing branch of S1 is not
  taken.
- **Impact:** Every P2 EACM must show 76/96 unknown hours and must not present
  those hours as labelled evidence.
- **Next:** S2 (ADR-0010).

---

## E-0021

- **Date:** 2026-12-09T09:05:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `2bdb44c`
- **Refs:** `docs/adr/ADR-0009-secondary-truth.md`,
  `docs/secondary_truth_scan.json`
- **Status:** DONE
- **Observation:** Secondary truth scan correlated-outage finding. Rajghat_1 and
  Jamsholaghat go dark together on the same 76 hours. LOCF fillable: 2h @ 1h
  age, 6h @ 3h age, 12h @ 6h age. Same-hour fillable: 0. This is a
  shared-infrastructure outage, not random missingness.
- **Evidence:** `docs/secondary_truth_scan.json` same-hour overlap = 0; LOCF
  age table 2/6/12.
- **Decision:** Treat the outage as a common-mode event relevant to the
  compound-failure thesis; it is evidence, not a failed scan.
- **Impact:** Directly relevant to the compound-failure thesis: the primary and
  the candidate witness fail together, so redundancy does not survive this
  outage.
- **Next:** S2 (ADR-0010).

---

## E-0022

- **Date:** 2026-12-09T09:10:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `ba9a07c` (ADR file renamed in follow-up commit `79e9ae5`)
- **Refs:** `docs/adr/ADR-0010-anchor-feature-faulting.md`,
  `manifests/compound_003.json`, `tests/test_manifests.py`
- **Status:** DONE
- **Observation:** ADR-0010 accepted. Anchor Rajghat_1 may be faulted in the
  feature stream (never labels). New manifest compound_003: drift on anchor,
  upstream gateway outage, stale on Jamshedpur, Jamsholaghat+Ghatsila untouched.
  Caveat: witness coverage is 20.8%/1.0%, so witnesses are absent on the same
  76 hours the anchor is absent; the manifest stresses the evidence gate only
  in the 20 observed hours.
- **Evidence:** `manifests/compound_003.json`; ADR-0009 coverage table.
- **Decision:** Accept ADR-0010 and add the witness-coverage caveat to the ADR
  Consequences and to the manifest `notes`.
- **Impact:** compound_003 is the third hero scenario. It cannot demonstrate
  witness-based gating during the 76 dark hours; results must say so.
- **Next:** S3/S4/S6 tests.

---

## E-0023

- **Date:** 2026-12-09T09:15:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `79e9ae5`
- **Refs:** `manifests/compound_003.json`, `tests/test_manifests.py`
- **Status:** DONE
- **Observation:** compound_003 schema validation passes after the notes caveat.
- **Evidence:** `python -m pytest tests/test_manifests.py -v` -> 44 passed,
  including `test_compound_003_drifts_anchor_but_keeps_primary_witnesses` and
  `test_anchor_is_never_a_fault_target_except_adr_0010[compound_003.json]`.
- **Decision:** Keep compound_003 as the third hero scenario.
- **Impact:** S2 is closed; no manifest change is pending.
- **Next:** S3/S4/S6 implementation tests.

---

## E-0024

- **Date:** 2026-12-09T09:20:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `79095c8`
- **Refs:** `tests/test_dataset.py`, `src/forecast/dataset.py`
- **Status:** DONE
- **Observation:** test_dataset.py green: shapes, mask/age separation on NaN,
  leak guard on feature index >= t.
- **Evidence:** `python -m pytest tests/test_dataset.py -v` -> 3 passed
  (`test_window_and_label_shapes`, `test_missing_hour_is_zero_filled_and_masked`,
  `test_label_at_t_sees_only_hours_before_t`).
- **Decision:** Accept the dataset builder as leak-free for the model contract.
  Non-finite stage readings are now treated as missing (mask=0, stage=0.0)
  instead of poisoning the window.
- **Impact:** S3/S4 dataset path is testable and auditable.
- **Next:** GRU tests.

---

## E-0025

- **Date:** 2026-12-09T09:25:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `79095c8`
- **Refs:** `tests/test_gru.py`, `src/forecast/gru.py`
- **Status:** DONE
- **Observation:** test_gru.py green: forward shape, no NaN, loss decreases over
  10 optimizer steps, save/reload determinism.
- **Evidence:** `python -m pytest tests/test_gru.py -v` -> 3 passed. Ten
  full-batch Adam steps on a sine target: losses fall monotonically,
  loss[9]/loss[0] = 0.248 (< 0.95 tolerance). `save` now stores `meta` as JSON
  so `load` can parse it.
- **Decision:** Accept the NumPy GRU as the Arm 1/Arm 2 model implementation.
- **Impact:** No PyTorch/PyG dependency is introduced; the model stays
  reproducible on the committed seed.
- **Next:** conformal tests.

---

## E-0026

- **Date:** 2026-12-09T09:30:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `79095c8`
- **Refs:** `tests/test_conformal.py`, `src/calibration/conformal.py`
- **Status:** DONE
- **Observation:** test_conformal.py green: UNDERSAMPLED at fewer than 6
  residuals, 1-alpha quantile at >= 6, per-regime independence.
- **Evidence:** `python -m pytest tests/test_conformal.py -v` -> 3 passed.
- **Decision:** Accept the conformal calibrator as the S6 implementation.
- **Impact:** HIGH-regime upper bounds will frequently be absent; every P2 EACM
  must report that honestly.
- **Next:** ADR-0013.

---

## E-0027

- **Date:** 2026-12-09T09:35:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `a6026cc`
- **Refs:** `docs/adr/ADR-0013-conformal-calibration.md`,
  `src/calibration/conformal.py`, `tests/test_conformal.py`,
  `docs/adr/ADR-0002-conventions.md` (C-6)
- **Status:** DONE
- **Observation:** ADR-0013 conformal calibration accepted, matches
  conformal.py: regime bins LOW/NORMAL/HIGH at 7.0/9.45 m, missing stage ->
  HIGH, N_MIN_RESIDUALS = 6 per ADR-0002 C-6, finite-sample 1-alpha quantile,
  no unconditional guarantee under dependence or drift.
- **Evidence:** `tests/test_conformal.py` 3 passed; ADR-0013.
- **Decision:** Accept ADR-0013 as the calibration contract for P2.
- **Impact:** At Rajghat_1 the verified series has only 30 hours >= 9.45 m and
  20 hours >= 10.36 m (7 warning / 6 danger episodes), so the HIGH bin will be
  UNDERSAMPLED in most rolling buffers.
- **Next:** S7 ESS + decision policy (not started in this chunk).

---

## E-0028

- **Date:** 2026-12-09T10:00:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `36909fa`
- **Refs:** `docs/adr/ADR-0014-trust-constants.md`,
  `src/reliability/constants.py`
- **Status:** DONE
- **Observation:** ADR-0014 trust constants frozen: R_0=1.0,
  LAMBDA_AGE_PER_HOUR=0.1, STUCK_PENALTY=0.3, RESIDUAL_PENALTY=0.5,
  CAL_PENALTY=0.5, R_IMP=0.3, R_STALE=0.2, TRUST_MIN=0.5,
  STUCK_WINDOW_HOURS=3, SPIKE_K=4.0, DRIFT_WINDOW_HOURS=24,
  DRIFT_THRESHOLD=0.2 (m/h), STALE_HOURS=3, DELAY_HOURS=2,
  COMMONMODE_WINDOW_HOURS=3, COMMONMODE_CONFIRM_HOURS=2.
- **Evidence:** ADR-0014 constants table; `src/reliability/constants.py`.
- **Decision:** Accept as engineering assumptions, not calibrated estimates.
  The P2-S10 sensitivity sweep will test +/-50% on each constant.
- **Impact:** R_IMP/0.3 and R_STALE/0.2 are stricter than the frozen contract
  caps 0.35/0.35, so ICD-2 validation always passes without editing contracts.
- **Next:** S5 tests.

---

## E-0029

- **Date:** 2026-12-09T10:05:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `138918a` (tests), `7e965a7` (implementation)
- **Refs:** `tests/test_stuck.py`, `src/reliability/service.py`,
  `docs/VERIFICATION.md` (T-STUCK-01)
- **Status:** DONE
- **Observation:** T-STUCK-01 green: a sensor held at its last value during a
  real rise has trust capped (0.165 <= R_STALE 0.2), stuck=True, stale=True,
  availability_mask=False; independent rising sensors remain usable. The
  high-confidence-alert assertion is xfail, deferred to S7 because the Arm 2
  policy does not exist yet.
- **Evidence:** `python -m pytest tests/test_stuck.py -v` -> 1 passed, 1 xfailed.
- **Decision:** Accept the stuck path for S5; the alert-path assertion moves to
  S7 unchanged.
- **Impact:** A stuck sensor cannot be the sole basis of a high-confidence
  action once S7 consumes availability and TRUST_MIN.
- **Next:** S7 (not started).

---

## E-0030

- **Date:** 2026-12-09T10:10:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `138918a` (tests), `7e965a7` (implementation)
- **Refs:** `tests/test_commonmode.py`, `src/reliability/commonmode.py`,
  `src/reliability/independence.py`, `docs/VERIFICATION.md` (T-COMMONMODE-01)
- **Status:** DONE
- **Observation:** T-COMMONMODE-01 green: two members of one gateway unavailable
  for 3 consecutive hours give common_mode_state=CONFIRMED for the REDUNDANT
  group; is_independent returns False; the consistency sidecar reports
  NOT_INDEPENDENT; every outage record carries common_mode_state != CLEAR.
- **Evidence:** `python -m pytest tests/test_commonmode.py -v` -> 1 passed.
- **Decision:** Accept the common-mode hard switch for S5.
- **Impact:** Consensus from a correlated gateway is never usable as independent
  evidence; S7 must abstain or degrade, not treat it as agreement.
- **Next:** S7 (not started).

---

## E-0031

- **Date:** 2026-12-09T10:15:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `138918a` (tests), `7e965a7` (implementation)
- **Refs:** `tests/test_qc_flood.py`, `src/reliability/qc.py`,
  `docs/VERIFICATION.md` (T-QC-FLOOD-01)
- **Status:** DONE
- **Observation:** T-QC-FLOOD-01 green: a clean 24 h monotone rise at +0.15 m/h
  produces zero QC false flags (range_ok True, stuck/spike/drift/stale all
  False) and trust 1.0 >= TRUST_MIN on every reading, availability True.
- **Evidence:** `python -m pytest tests/test_qc_flood.py -v` -> 2 passed.
- **Decision:** Accept the QC thresholds for S5. Drift is a sustained-slope
  rule (m/h) requiring two full windows; it cannot flag a real rise.
- **Impact:** A real flood is not misclassified as a sensor fault; the drift rule
  is documented as blind to level steps and to short series.
- **Next:** S5 unit tests.

---

## E-0032

- **Date:** 2026-12-09T10:20:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `7e965a7`
- **Refs:** `tests/test_reliability_unit.py`, `src/reliability/trust.py`,
  `src/reliability/independence.py`
- **Status:** DONE
- **Observation:** Reliability unit tests green: imputed cap, stale cap,
  common-mode hard switch (SUSPECT + CONFIRMED), range zeroing (0.0 and -10.01),
  boundary -10.0 survives, freshness monotone.
- **Evidence:** `python -m pytest tests/test_reliability_unit.py -v` -> 9 passed.
  Full suite `152 passed, 1 xfailed`; safety spine 6 passed.
- **Decision:** Accept the reliability layer as complete for S5.
- **Impact:** S5 exits; ESS and the decision policy are still S7 and untouched.
- **Next:** S7 ESS + decision policy (CTO sends separately).

---

## E-0033

- **Date:** 2026-12-09T11:00:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `ac3f3c0`
- **Refs:** `docs/adr/ADR-0015-ess-and-asymmetric-policy.md`,
  `src/decision/arm2.py`
- **Status:** DONE
- **Observation:** ADR-0015 accepted: ESS = coverage x freshness x health x
  independence, with consistency as a hard gate (0 -> ESS 0, not a fifth
  multiplicative factor). Arm 2 is asymmetric: WARN may rest on the primary
  anchor alone when fresh+healthy; NO_WARNING requires ESS >= 0.5 AND at least
  one fresh independent witness; otherwise ABSTAIN.
- **Evidence:** ADR-0015; `src/decision/arm2.py`; `tests/test_arm2_policy.py`
  5 passed.
- **Decision:** Accept the asymmetric policy. DRIFT_THRESHOLD=0.2 m/h does NOT
  catch compound_003's injected -0.03 m/h; the consistency gate is the defence.
- **Impact:** False confidence (high-confidence NO_WARNING on thin evidence) is
  the catastrophic cell; abstain is the safety valve.
- **Next:** ADR-0016 consistency gate.

---

## E-0034

- **Date:** 2026-12-09T11:05:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `ac3f3c0`
- **Refs:** `docs/adr/ADR-0016-cross-sensor-consistency.md`,
  `src/ess/consistency.py`
- **Status:** DONE
- **Observation:** ADR-0016 accepted: for each (anchor, fresh independent
  witness) pair, normalized rate over W=6 h; if
  anchor_rate_norm - witness_rate_norm < -0.005/hr, consistency = 0. No
  comparable pair returns 1.0. Normalization uses the station warning band
  (Rajghat 9.45 m, Jamsholaghat 48.32 m).
- **Evidence:** ADR-0016; `tests/test_ess.py` consistency tests passed.
- **Decision:** Accept tolerance 0.005/hr as an engineering assumption; full
  sensitivity sweep deferred to S10.
- **Impact:** Arm 2 abstains on compound_003 where the anchor drifts below the
  witnesses; Arm 1 ignores consistency entirely.
- **Next:** ADR-0017 cost matrix.

---

## E-0035

- **Date:** 2026-12-09T11:10:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `ac3f3c0`
- **Refs:** `docs/adr/ADR-0017-cost-matrix-placeholder.md`,
  `src/decision/cost.py`
- **Status:** DONE
- **Observation:** ADR-0017 accepted: p* = (c_FP + c_A) / (c_FN + c_FP).
  Three matrices: (100,10,1) -> 0.1, (10,1,1) -> 2/11 = 0.181818,
  (1000,10,1) -> 11/1010 = 0.010891.
- **Evidence:** ADR-0017; `tests/test_decision_cost.py` 4 passed.
- **Decision:** Accept the costs as illustrative placeholders, not derived from
  local impact data. S10 reports the p* range and the FP/FN trade-off.
- **Impact:** Borderline forecasts move with the cost matrix; changes require a
  re-run of the arm tests.
- **Next:** S7 test evidence.

---

## E-0036

- **Date:** 2026-12-09T11:15:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `b36d4bc` (tests), `13519ea` (implementation)
- **Refs:** `tests/test_ess.py`, `src/ess/score.py`, `src/ess/consistency.py`
- **Status:** DONE
- **Observation:** ESS tests green (5 passed): perfect evidence gives ESS 1.0;
  zero coverage gives 0.0; REDUNDANT common-mode CONFIRMED gives ESS 0.333
  (< 0.5) with independence 0.667; directional disagreement over W=6 gives
  consistency 0.0 and ESS 0.0; agreeing normalized rates give consistency 1.0
  and ESS > 0.
- **Evidence:** `python -m pytest tests/test_ess.py -v` -> 5 passed.
- **Decision:** Accept ESS with the consistency hard gate for S7.
- **Impact:** ESS is an operational proxy, not a Gramian or a probability; HIGH
  regime UNDERSAMPLED caveat applies to every EACM.
- **Next:** Arm 1.

---

## E-0037

- **Date:** 2026-12-09T11:20:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `b36d4bc` (tests), `13519ea` (implementation)
- **Refs:** `tests/test_arm1_policy.py`, `src/decision/arm1.py`
- **Status:** DONE
- **Observation:** Arm 1 policy green (3 passed): forecast >= threshold warns;
  forecast below threshold silences; Arm 1 never returns ABSTAIN even at
  ESS=0.0.
- **Evidence:** `python -m pytest tests/test_arm1_policy.py -v` -> 3 passed.
- **Decision:** Accept Arm 1 as the threshold-only, ESS-blind baseline.
- **Impact:** The Arm 1 / Arm 2 contrast isolates the value of the ESS gate.
- **Next:** Arm 2.

---

## E-0038

- **Date:** 2026-12-09T11:25:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `b36d4bc` (tests), `13519ea` (implementation)
- **Refs:** `tests/test_arm2_policy.py`, `src/decision/arm2.py`
- **Status:** DONE
- **Observation:** Arm 2 policy green (5 passed): WARN with sufficient
  evidence; NO_WARNING with an independent anchor; ABSTAIN without evidence;
  asymmetric WARN with ESS 0.45 (< ESS_MIN 0.5) when the anchor alone is
  fresh+healthy; ABSTAIN when only a stuck sensor is available, never
  NO_WARNING.
- **Evidence:** `python -m pytest tests/test_arm2_policy.py -v` -> 5 passed.
- **Decision:** Accept Arm 2's asymmetric abstain policy for S7.
- **Impact:** A stuck anchor with no independent witness cannot produce a
  high-confidence silence.
- **Next:** Decision cost.

---

## E-0039

- **Date:** 2026-12-09T11:30:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `b36d4bc` (tests), `13519ea` (implementation)
- **Refs:** `tests/test_decision_cost.py`, `src/decision/cost.py`,
  `src/decision/hysteresis.py`
- **Status:** DONE
- **Observation:** Decision cost tests green (4 passed): p* formula gives 0.1
  for (100,10,1); three-matrix sweep gives 11/110, 2/11, 11/1010; hysteresis is
  OFF by default; when enabled it needs two consecutive cycles to confirm a
  transition.
- **Evidence:** `python -m pytest tests/test_decision_cost.py -v` -> 4 passed.
- **Decision:** Accept the cost placeholder and opt-in hysteresis for S7.
- **Impact:** Hysteresis stays OFF; enabling it requires a validated
  chatter-vs-delay trade-off.
- **Next:** T-STUCK-01 un-xfail.

---

## E-0040

- **Date:** 2026-12-09T11:35:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `a0404e2`
- **Refs:** `tests/test_stuck.py`, `src/decision/arm2.py`
- **Status:** DONE
- **Observation:** T-STUCK-01 un-xfailed: the xfail marker was removed and the
  second assertion now runs on the real Arm 2 path. With only a held-last
  anchor (stuck, stale, trust 0.165) and no independent witness, a below-
  threshold forecast yields ABSTAIN, not NO_WARNING. Both tests green
  (2 passed), no xfail remains in the S5/S7 suite.
- **Evidence:** `python -m pytest tests/test_stuck.py -v` -> 2 passed. Full
  suite `170 passed`; safety spine 6 passed.
- **Decision:** Accept T-STUCK-01 fully closed for S7.
- **Impact:** The formerly deferred assertion is now a live safety invariant.
- **Next:** S8 three-arm harness (not started; CTO sends separately).

---

## E-0041

- **Date:** 2026-12-09T14:05:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `530dc66` (test), `c2e917c` (guard)
- **Refs:** `tests/test_consistency_ghatsila.py`, `src/ess/consistency.py`
- **Status:** DONE
- **Observation:** `get_threshold()` now returns `None` for a station with no
  ADR-0009 band, and both the anchor and witness loops skip such a pair. In the
  synthetic 6-hour Ghatsila case (Rajghat -0.03 m/h, Jamsholaghat rising,
  Ghatsila a single 5.0 m reading) the gate returns 0.0; removing Ghatsila keeps
  0.0, and an anchor-only history returns 1.0, so the 0.0 is driven by the
  anchor-vs-Jamsholaghat pair. On the real compound_003 window the gate returned
  1.0 at every cycle: the fixture has no anchor-down / witness-up pair in that
  window. The guard is exercised by the synthetic test, not by the real window.
- **Evidence:** `python -m pytest tests/test_consistency_ghatsila.py
  tests/test_ess_independence_weighting.py -v` -> 2 passed.
- **Decision:** Accept the unknown-threshold guard for S8.
- **Impact:** Ghatsila is excluded from consistency normalization; it remains
  usable as sparse upstream/context evidence elsewhere.
- **Next:** S9 uses the guarded consistency term.

---

## E-0042

- **Date:** 2026-12-09T14:12:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `530dc66`
- **Refs:** `tests/test_ess_independence_weighting.py`, `src/ess/score.py`
- **Status:** DONE
- **Observation:** On the compound_002 shape (PRIMARY fresh+healthy, REDUNDANT
  unavailable, UPSTREAM unavailable) the current unweighted group mean gives
  `ESS = 0.18518518518518517`, below `ESS_MIN = 0.5`. Terms: coverage
  0.5555555555555556, freshness 1.0, health 1.0, independence
  0.3333333333333333, consistency 1.0. Verdict PASS. No weighting change was
  made and no limitation is raised on this test.
- **Evidence:** `python -m pytest tests/test_ess_independence_weighting.py -v -s`
  -> 1 passed, with the ESS line above.
- **Decision:** Keep unweighted independence for S8; any re-weighting is an
  S10/CTO decision.
- **Impact:** Arm 2 abstains on primary-only evidence instead of emitting a
  high-confidence silence.
- **Next:** S10 independence ablation.

---

## E-0043

- **Date:** 2026-12-09T14:20:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `c2e917c`
- **Refs:** `docs/adr/ADR-0018-decision-rule-and-weighting-addendum.md`,
  `src/harness/runner.py`
- **Status:** DONE
- **Observation:** ADR-0018 is ACCEPTED (2026-12-09). The primary C1 rule is
  `y_hat >= threshold`; the conformal `U_{t+h}` is carried but unused.
  `USE_UPPER_BOUND_DECISION = False` is the harness default. Independence is the
  unweighted mean of PRIMARY/REDUNDANT/UPSTREAM. The consistency band table is
  hardcoded and unknown stations are skipped.
- **Evidence:** `USE_UPPER_BOUND_DECISION is False` test passed; ADR-0018
  Section 1-3 records the A.2/A.3 values.
- **Decision:** Accept ADR-0018 for S8.
- **Impact:** S9 runs C1 with the primary rule and current weighting.
- **Next:** S10 runs the calibration-aware and re-weighted ablations.

---

## E-0044

- **Date:** 2026-12-09T14:28:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `c2e917c`
- **Refs:** `tests/test_harness_three_arms.py`, `src/harness/runner.py`,
  `src/harness/result_writer.py`
- **Status:** DONE
- **Observation:** The three-arm harness tests are green (6 passed): Arm 0,
  Arm 1 and Arm 2 all produce result-schema-v1 documents; Arm 1 never abstains;
  Arm 2 abstains; Arm 1 and Arm 2 differ on compound_003 (Arm 1: 87 NO_WARNING +
  9 WARNING; Arm 2: 87 ABSTAIN + 9 WARNING); the result-file writer preserves
  commit, seed, manifest_id and data_version.
- **Evidence:** `python -m pytest tests/test_harness_three_arms.py
  tests/test_injector_missing_hours.py -v` -> 8 passed.
- **Decision:** Accept arms 1 and 2 as end-to-end for S8.
- **Impact:** The harness is ready for the S9 C1 comparison.
- **Next:** S9.

---

## E-0045

- **Date:** 2026-12-09T14:35:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `18c3b97` (tests), `c2e917c` (policy constant)
- **Refs:** `tests/test_injector_missing_hours.py`, `src/faults/injector.py`
- **Status:** DONE
- **Observation:** `MISSING_POLICY = "PRESERVE_FOR_VALUE_FAULTS"`. Applying
  compound_003's drift to an anchor series with 20 valid hours drifts exactly
  those 20 by -0.03 m/h; the 76 absent hours stay `None`. `stale_hold` remains
  the explicit exception: a frozen sensor re-sends its last value.
- **Evidence:** `python -m pytest tests/test_injector_missing_hours.py -v` ->
  2 passed (run with the harness file: 8 passed).
- **Decision:** Value-mutating faults never fabricate a missing anchor hour.
- **Impact:** The harness cannot create an observation where the replay had a
  gap.
- **Next:** S9.

---

## E-0046

- **Date:** 2026-12-09T14:45:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `c2e917c`
- **Refs:** `results/eacm/arm0_compound_001_e33872fe.json`,
  `arm1_compound_001_e33872fe.json`, `arm2_compound_001_e33872fe.json`,
  `arm0_compound_003_597de548.json`, `arm1_compound_003_597de548.json`,
  `arm2_compound_003_597de548.json`
- **Status:** DONE
- **Observation:** S8 smoke over compound_001 and compound_003, all three arms.
  compound_001: Arm 0 and Arm 1 FALSE_CONFIDENCE=76, MISSED_FLOOD=0,
  CORRECT_WARN=16, CORRECT_SILENCE=4; Arm 2 FALSE_CONFIDENCE=0, MISSED_FLOOD=0,
  CORRECT_WARN=16, CORRECT_ABSTAIN=76, COSTLY_ABSTAIN=4. compound_003: Arm 0 and
  Arm 1 FALSE_CONFIDENCE=76, MISSED_FLOOD=7, CORRECT_WARN=9, CORRECT_SILENCE=4;
  Arm 2 FALSE_CONFIDENCE=0, MISSED_FLOOD=0, CORRECT_WARN=9, CORRECT_ABSTAIN=76,
  SAFE_ABSTAIN=7, COSTLY_ABSTAIN=4. Arm 1 and Arm 2 differ on compound_003 in 87
  hours; both warn on the same 9 hours.
- **Evidence:** six `python -m src.harness.runner --arm {0,1,2} --manifest
  {compound_001,compound_003}` runs at commit `c2e917c`; the six JSON files above
  carry the cells.
- **Decision:** Harness runs end to end with real numbers. No C1 comparison is
  computed in S8.
- **Impact:** S9 has a working three-arm harness and stored provenance.
- **Next:** S9 real C1 run (separate chunk).

---

## E-0047

- **Date:** 2026-12-09T15:00:00+05:30
- **Category:** TEST
- **Actor:** Agent
- **Commit:** `a2772b8` (measurement tree)
- **Refs:** `manifests/compound_003b.json`, `tests/test_manifest_003b.py`
- **Status:** DONE
- **Observation:** compound_003b is compound_003 with the Rajghat drift raised from
  -0.03 to -0.15 m/h (seed 4209, same correlated gateway and 6 h stale hold).
  The manifest validates against the compound schema. The normalized drift
  0.15/9.45 = 0.01587/hr exceeds the ADR-0016 tolerance of 0.005/hr. Over the
  real injected replay, `cross_sensor_consistency` returns 0.0 on 4 of the 20
  valid anchor hours (2024-09-17 12:00-18:00 and 2024-09-19 10:00-17:00
  windows), versus 1.0 at every hour for compound_003.
- **Evidence:** `python -m pytest tests/test_manifest_003b.py -v -s` -> 3 passed;
  consistency zero hours = 4 of 20 valid anchor hours.
- **Decision:** Keep compound_003b as the stronger-drift companion scenario and
  as the regression case for the consistency gate.
- **Impact:** The consistency-on-drift mechanism is now exercised by a real
  manifest, not only by a unit-shape test.
- **Next:** S9-B harness accounting for the end-to-end result.

---

## E-0048

- **Date:** 2026-12-09T15:08:00+05:30
- **Category:** ADR
- **Actor:** Agent
- **Commit:** `a2772b8` (measurement tree)
- **Refs:** `docs/adr/ADR-0019-two-mechanism-c1.md`,
  `docs/adr/ADR-0016-cross-sensor-consistency.md`,
  `docs/adr/ADR-0018-decision-rule-and-weighting-addendum.md`
- **Status:** DONE
- **Observation:** compound_003 did not exercise the consistency gate: its
  -0.03 m/h drift normalizes to 0.00317/hr, below 0.005, and a probe returned
  1.0 at all 20 valid anchor hours. The harness driver is the ESS gate, but the
  result files record `ess = 0.0` at every cycle, not the 0.185 primary-only
  value from the A.3 test. Replay rows carry no `gateway_id`; the common-mode
  detector therefore marks all groups CONFIRMED, forcing independence 0.
  ADR-0019 records the two mechanisms and the provenance gap.
- **Evidence:** `docs/adr/ADR-0019-two-mechanism-c1.md`; probe output showing
  consistency 1.0 at all 20 compound_003 anchor hours and 4/20 zeros for
  compound_003b; harness `ess` field = 0.0 in every stored action.
- **Decision:** Accept ADR-0019: report C1 as an ESS-abstain win end-to-end, with
  consistency-on-drift demonstrated only in isolation.
- **Impact:** The paper/pitch wording must not attribute the C1 win to the
  consistency gate or to the 1/3 weighting alone.
- **Next:** S9-B.

---

## E-0049

- **Date:** 2026-12-09T15:16:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `a2772b819a147a6d132867b1799741ace354d974`
- **Refs:** `results/eacm/arm{0,1,2}_compound_001_8bd47831.json`,
  `arm{0,1,2}_compound_002_c2907a48.json`,
  `arm{0,1,2}_compound_003_62038bd9.json`,
  `arm{0,1,2}_compound_003b_23645794.json`
- **Status:** DONE
- **Observation:** Twelve harness runs, arms 0/1/2 over compound_001, 002,
  003 and 003b (seeds 4206/4207/4208/4209, data_version
  `cwc-nwdp-river-water-level-hourly-subarnarekha-2021-2025@2026-12-07`).
  Arm 1 FALSE_CONFIDENCE/MISSED_FLOOD = 76/0, 76/0, 76/7, 76/12. Arm 2 = 0/0 on
  all four. Arm 0 matches Arm 1 on every cell. Arm 2 abstains on 80/96, 80/96,
  87/96 and 92/96 cycles respectively; Arm 1 never abstains.
- **Evidence:** the twelve JSON files above, each carrying commit, seed,
  manifest_id and data_version.
- **Decision:** The raw data for C1 is complete; compute the formal table next.
- **Impact:** Establishes the primary evidence set for C1a/C1b.
- **Next:** S9 c1_evaluate table.

---

## E-0050

- **Date:** 2026-12-09T15:24:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `a2772b8`
- **Refs:** `scripts/c1_evaluate.py`, `results/c1_table.json`,
  `results/c1_table.md`
- **Status:** DONE
- **Observation:** Formal C1 verdicts. C1a: Arm 2 FALSE_CONFIDENCE 0 < Arm 1 76
  on all four manifests (delta -76 each), PASS 4/4 with no regression, so
  aggregate C1a PASS. C1b: Arm 2 MISSED_FLOOD 0 <= Arm 1 0/0/7/12, PASS on all
  four, aggregate PASS. Secondary CORRECT_WARN non-inferior (16/16/9/4 both
  arms) and FALSE_ALARM 0 for both arms: PASS. Primary metric improvement
  +76/+76/+83/+88.
- **Evidence:** `python scripts/c1_evaluate.py`; the printed table and
  `results/c1_table.md` reproduce the cell counts from E-0049.
- **Decision:** Record C1a and C1b as SUPPORTED in the Claim Ledger, with the
  ADR-0019 mechanism caveat.
- **Impact:** C1 is supported at the EACM-cell level; the lead-time clause is
  still unmeasured.
- **Next:** Pareto and cost sensitivity, then ledger update.

---

## E-0051

- **Date:** 2026-12-09T15:30:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `a2772b8`
- **Refs:** `scripts/c1_evaluate.py`, `results/pareto.json`
- **Status:** DONE
- **Observation:** Arm 1 points are (abstain_rate 0.0000, FALSE_CONFIDENCE 76) on
  all four manifests. Arm 2 points are (0.8333, 0), (0.8333, 0), (0.9062, 0) and
  (0.9583, 0). Arm 2 buys zero false confidence with a high abstain rate; it
  abstains on 4 observed no-flood hours (COSTLY_ABSTAIN) on 001/002 and on
  7/12 flood hours (SAFE_ABSTAIN) on 003/003b.
- **Evidence:** `results/pareto.json`, schema `floodgate.pareto.v1`.
- **Decision:** Report the trade explicitly in ADR-0020; no matplotlib plot.
- **Impact:** The abstain cost is visible next to the false-confidence win.
- **Next:** Cost sensitivity sweep.

---

## E-0052

- **Date:** 2026-12-09T15:38:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `a2772b8`
- **Refs:** `scripts/c1_evaluate.py`, `results/cost_sensitivity.json`
- **Status:** DONE
- **Observation:** Sweep over cost matrices (100,10,1), (10,1,1) and (1000,10,1)
  on compound_003 and compound_003b for Arms 1 and 2. p* = 0.10000, 0.18182 and
  0.01089. Every cell is identical across the three matrices: Arm 1 keeps
  76 FALSE_CONFIDENCE and 7/12 MISSED_FLOOD; Arm 2 keeps 0/0 with abstain rate
  0.9062/0.9583. All three thresholds lie strictly between the two values
  `p_flood` can take (0 and 1), so ADR-0018's binary rule yields the same
  actions.
- **Evidence:** `results/cost_sensitivity.json`, twelve points each with commit,
  seed, manifest_id and data_version.
- **Decision:** Report C1 as stable across the placeholder cost matrices and
  note that the sweep does not move a decision boundary under the binary rule.
- **Impact:** S10 needs a continuous probability if the cost matrix is to matter.
- **Next:** Claim Ledger update.

---

## E-0053

- **Date:** 2026-12-09T15:46:00+05:30
- **Category:** DOC
- **Actor:** Agent
- **Commit:** `a2772b8`
- **Refs:** `docs/CLAIM_LEDGER.md`
- **Status:** DONE
- **Observation:** C1, C1a and C1b move from UNSUPPORTED to SUPPORTED, citing
  E-0049, E-0050 and E-0052 and `results/c1_table.md` / `results/c1_table.json`.
  Rows keep the scope caveats: lead-time not measured, harness ESS 0.0, and the
  consistency gate firing only in isolation. An S9 note records the abstain
  distribution and the mechanism caveat.
- **Evidence:** `docs/CLAIM_LEDGER.md` rows C1, C1a, C1b and the S9 note.
- **Decision:** Promote the three rows with the provenance fields intact.
- **Impact:** C1 may be cited, with the stated caveats and no consistency-gate
  attribution.
- **Next:** ADR-0020.

---

## E-0054

- **Date:** 2026-12-09T15:54:00+05:30
- **Category:** ADR
- **Actor:** Agent
- **Commit:** `a2772b8`
- **Refs:** `docs/adr/ADR-0020-c1-results.md`
- **Status:** DONE
- **Observation:** ADR-0020 records the S9 C1 results: verdict table (C1a 4/4,
  C1b 4/4), Pareto points, cost sensitivity, the two mechanisms (ESS fired
  end-to-end, consistency only in isolation), limitations (20/96 valid anchor,
  gateway provenance gap, HIGH regime undersampled, Arm 0 = Arm 1 on this
  fixture) and the Claim Ledger state.
- **Evidence:** `docs/adr/ADR-0020-c1-results.md`; `results/c1_table.json`,
  `results/pareto.json`, `results/cost_sensitivity.json`.
- **Decision:** Accept S9 and ADR-0020.
- **Impact:** S9 is complete; S10 preconditions and open gaps are recorded.
- **Next:** S10 (not started in this chunk).

---

## E-0055

- **Date:** 2026-12-10T09:00:00+05:30
- **Category:** CLAIM-LEDGER
- **Actor:** Agent
- **Commit:** `142b02e` (S9 promotion being reverted; revert lands in this S9-FIX commit)
- **Refs:** `docs/CLAIM_LEDGER.md`, `docs/adr/ADR-0019-two-mechanism-c1.md`,
  `docs/adr/ADR-0020-c1-results.md`
- **Status:** DONE
- **Observation:** C1/C1a/C1b reverted to UNSUPPORTED because the S9 SUPPORTED
  promotion was on a degenerate mechanism (ESS constant 0 due to missing
  gateway_id). S9-FIX will re-evaluate.
- **Evidence:** `docs/CLAIM_LEDGER.md` rows C1, C1a, C1b now read UNSUPPORTED and
  the S9-FIX note records the degenerate-mechanism reason.
- **Decision:** Do not cite S9 SUPPORTED status; wait for S9-FIX.
- **Impact:** The paper cannot cite C1 until the gateway fix is evaluated.
- **Next:** Fix gateway_id propagation and re-run all arms.

---

## E-0056

- **Date:** 2026-12-10T10:00:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `dae3c947e4d0ce23d95f42187d6e79f523e8b11f`
- **Refs:** `src/ingest/gateway_map.py`, `src/ingest/replay_reader.py`,
  `results/eacm/arm2_compound_001_40da99ba.json`,
  `arm2_compound_002_f18660d4.json`, `arm2_compound_003_11cc510d.json`,
  `arm2_compound_003b_5d39ba6f.json`, `results/c1_table.md`,
  `results/c1_table_pre_gateway_fix.md`
- **Status:** DONE
- **Observation:** Post-gateway-fix re-run of all 12 harness jobs. Cells are
  unchanged from S9 because Arm 2 still never reaches the NO_WARNING branch. Arm 2
  abstain rates: 0.8333 (001), 0.8333 (002), 0.9062 (003), 0.9583 (003b). ESS is
  no longer constant: min/median/max are 0.0/0.0/0.224750 (001), 0.0/0.0/0.288964
  (002), 0.0/0.0/0.224750 (003), 0.0/0.0/0.224750 (003b); 5-6 distinct values per
  manifest; ESS < 0.5 at 96/96 cycles in every manifest.
- **Evidence:** twelve result files at commit `dae3c94`; ESS distribution script
  over `actions[*].ess`; c1_table identical to the archived pre-fix table.
- **Decision:** ESS has a real signal but is below ESS_MIN everywhere; do not
  treat the C1 win as evidence-gated discrimination.
- **Impact:** C1 cannot be re-promoted on this fixture.
- **Next:** C1 verdicts.

---

## E-0057

- **Date:** 2026-12-10T10:08:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `dae3c94`
- **Refs:** `scripts/c1_evaluate.py`, `results/c1_table.md`,
  `results/c1_table.json`
- **Status:** DONE
- **Observation:** Post-fix C1 verdicts. C1a: Arm 2 FALSE_CONFIDENCE 0 vs Arm 1
  76 on all four (delta -76), PASS 4/4, no regression. C1b: Arm 2 MISSED_FLOOD 0
  vs Arm 1 0/0/7/12 (deltas 0, 0, -7, -12), PASS 4/4. Secondary CORRECT_WARN
  non-inferior (16/16/9/4) and FALSE_ALARM 0 both arms, PASS. But the
  pre-registered non-degeneracy bar (abstain < 0.95 on every manifest) fails on
  compound_003b at 0.9583, and ESS never reaches 0.5.
- **Evidence:** `results/c1_table.md` verdict table at commit `dae3c94`.
- **Decision:** Verdict PARTIALLY SUPPORTED. Keep C1/C1a/C1b UNSUPPORTED; do not
  falsify because the inequalities hold.
- **Impact:** The paper must use the limitations text, not the S9 promotion.
- **Next:** Pareto and cost sensitivity.

---

## E-0058

- **Date:** 2026-12-10T10:16:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `dae3c94`
- **Refs:** `scripts/c1_evaluate.py`, `results/pareto.json`,
  `results/cost_sensitivity.json`
- **Status:** DONE
- **Observation:** Post-fix Pareto is unchanged: Arm 1 (0.0000, 76) on all four;
  Arm 2 (0.8333, 0), (0.8333, 0), (0.9062, 0), (0.9583, 0). The abstain rate does
  not drop below 50%. Cost sweep over (100,10,1), (10,1,1) and (1000,10,1) gives
  p* = 0.10000/0.18182/0.01089 and identical cells in all three, because every
  p* lies strictly between the binary p_flood values 0 and 1.
- **Evidence:** `results/pareto.json`, `results/cost_sensitivity.json` at commit
  `dae3c94`.
- **Decision:** Report the trade as degenerate-by-fixture, not discriminating.
- **Impact:** S10 needs a non-degenerate operating point and a continuous
  probability before cost matrices matter.
- **Next:** ADR-0021.

---

## E-0059

- **Date:** 2026-12-10T10:24:00+05:30
- **Category:** DECISION
- **Actor:** Agent
- **Commit:** `dae3c94`
- **Refs:** `docs/adr/ADR-0021-gateway-fix-and-c1-reevaluation.md`
- **Status:** DONE
- **Observation:** ADR-0021 accepted. Documents the gateway_id data gap and the
  `gateway_for` fix, the ESS distribution before/after (constant 0.0 -> 0.0-0.29
  with 5-6 distinct values, still < 0.5 at 96/96), the 1/3 independence
  decomposition, the unchanged EACM cells, and the PARTIALLY SUPPORTED verdict.
- **Evidence:** `docs/adr/ADR-0021-gateway-fix-and-c1-reevaluation.md`.
- **Decision:** C1 is PARTIALLY SUPPORTED; not SUPPORTED, not FALSIFIED. Ledger
  rows stay UNSUPPORTED.
- **Impact:** S10 must find a non-degenerate operating point or revise the
  common-mode recovery model under a new ADR.
- **Next:** Ledger final state.

---

## E-0060

- **Date:** 2026-12-10T10:32:00+05:30
- **Category:** CLAIM-LEDGER
- **Actor:** Agent
- **Commit:** `dae3c94`
- **Refs:** `docs/CLAIM_LEDGER.md`
- **Status:** DONE
- **Observation:** C1/C1a/C1b remain UNSUPPORTED after the post-fix
  re-evaluation, citing E-0056/E-0057 and ADR-0021. The S9-FIX note records the
  ESS distribution, the 0.9583 abstain rate on compound_003b, and the exact paper
  limitations text. The historical S9 note is retained and marked reverted.
- **Evidence:** `docs/CLAIM_LEDGER.md` rows C1/C1a/C1b and S9-FIX note.
- **Decision:** Do not re-promote; the non-degeneracy condition is not met.
- **Impact:** C1 is not citable as a supported finding on this fixture.
- **Next:** S10 (not started).




---

## E-0061

- **Date:** 2026-12-10T11:05:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `11b71ac`
- **Refs:** `scripts/sensitivity_sweeps.py`, `results/ess_min_sweep.json`
- **Status:** DONE
- **Observation:** ESS_MIN sweep {0.3,0.4,0.5,0.6,0.7} on compound_003 and
  synthetic_001. C1a/C1b PASS at every value on both manifests. compound_003
  abstain stays 0.9062 throughout (its ESS never reaches even 0.3):
  FALSE_CONFIDENCE 0, MISSED_FLOOD 0, CORRECT_WARN 9. synthetic_001 abstain
  stays 0.1354 for ESS_MIN 0.3-0.6 then rises to 0.7292 at 0.7 because median
  ESS 0.6656 falls below the gate (FALSE_CONFIDENCE 0, MISSED_FLOOD 0,
  CORRECT_WARN 10 throughout).
- **Evidence:** `results/ess_min_sweep.json` at commit `11b71ac`.
- **Decision:** The mechanism is robust to ESS_MIN in [0.3, 0.6]; 0.7 degrades
  the synthetic win toward the real-data abstention regime. ESS_MIN is not
  tuned.
- **Impact:** Paper reports the robust range and the 0.7 degradation honestly.
- **Next:** Independence weighting sweep.

---

## E-0062

- **Date:** 2026-12-10T11:12:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `11b71ac`
- **Refs:** `scripts/sensitivity_sweeps.py`, `results/independence_weighting_sweep.json`
- **Status:** DONE
- **Observation:** PRIMARY weight {0.33,0.5,0.67,0.8} with REDUNDANT = UPSTREAM =
  (1-PRIMARY)/2. C1a/C1b PASS at every weight on both manifests. Abstain rates
  are unchanged: compound_003 0.9062, synthetic_001 0.1354; FALSE_CONFIDENCE 0,
  MISSED_FLOOD 0, CORRECT_WARN 9/10. The role weights feed the coverage term;
  independence is the unweighted mean of the three group flags, so the
  independence sweep is flat by construction.
- **Evidence:** `results/independence_weighting_sweep.json` at commit `11b71ac`.
- **Decision:** C1 verdict is stable over the whole tested range. Do not claim
  that role weighting drives the result.
- **Impact:** Paper states insensitivity to role weighting with the mechanism
  caveat.
- **Next:** Continuous-probability cost sweep.

---

## E-0063

- **Date:** 2026-12-10T11:20:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `11b71ac`
- **Refs:** `scripts/sensitivity_sweeps.py`, `src/decision/policy.py`,
  `results/continuous_prob_cost_sensitivity.json`
- **Status:** DONE
- **Observation:** Sigmoid variant p_flood = 1/(1+exp(-(U-threshold)/0.1)) with
  USE_UPPER_BOUND_DECISION=True, three cost matrices (100,10,1) p*=0.10000,
  (10,1,1) p*=0.18182, (1000,10,1) p*=0.01089. C1a/C1b PASS on both manifests
  for every matrix. Cells are identical across matrices: compound_003 Arm 1
  FC 76/MF 7/CW 9, Arm 2 FC 0/MF 0/CW 9 abstain 0.9062; synthetic_001 Arm 1
  FC 7/MF 6/CW 10, Arm 2 FC 0/MF 0/CW 10 abstain 0.1354. The cost matrix still
  does not change the action.
- **Evidence:** `results/continuous_prob_cost_sensitivity.json` at commit
  `11b71ac`.
- **Decision:** Report the cost matrix as neutral under both the binary and
  continuous rules; keep the frozen binary y_hat rule primary (ADR-0023).
- **Impact:** Cost-sensitive tuning is not demonstrated; no claim is made.
- **Next:** Ablations.

---

## E-0064

- **Date:** 2026-12-10T11:28:00+05:30
- **Category:** RESULT
- **Actor:** Agent
- **Commit:** `11b71ac`
- **Refs:** `docs/adr/ADR-0023-decision-rule-primary-config.md`,
  `src/fusion/README.md`, `src/decision/policy.py`
- **Status:** DONE
- **Observation:** Ablations. Fusion (HuberMean vs masked-mean) is DEFERRED:
  `src/fusion/` is README-only, so no ablation exists and no number is claimed.
  Upper-bound decision: implemented (ADR-0023) and neutral on both fixtures; the
  binary rule stays primary and `USE_UPPER_BOUND_DECISION` stays False by
  default. Graph GRU is DEFERRED: the current GRU is single-series and a graph
  variant needs a multi-station feature tensor and adjacency path beyond the
  60-minute budget.
- **Evidence:** `docs/adr/ADR-0023-decision-rule-primary-config.md`,
  `results/continuous_prob_cost_sensitivity.json`.
- **Decision:** No ablation changes the primary configuration; both deferred
  items go to future work with no fabricated numbers.
- **Impact:** Paper harvest Sections 5-6 state the neutral/negative outcomes.
- **Next:** Paper harvest and ledger final state.
