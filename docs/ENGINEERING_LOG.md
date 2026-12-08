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
