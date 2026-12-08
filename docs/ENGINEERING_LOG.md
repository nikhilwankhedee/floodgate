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
