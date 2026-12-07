# ADR-0002 — Frozen P0 Conventions (C-3, C-5, C-6, C-7, C-8, C-9)

- **Status:** ACCEPTED
- **Date:** 2026-12-07
- **Scope:** P0 conventions that downstream modules and the paper will depend on.
- **Related:** `docs/SCOPE_FREEZE.md` (D1–D12), `docs/DATA_FEASIBILITY.md`,
  `docs/VERIFICATION.md`, `manifests/*.json`.

## Context

The P0 data-feasibility report recorded six conventions as prose assumptions.
Left in a status report they are not frozen: P1 (ingest, QC, fusion, ESS,
decision) and P2 (paper, EACM) would each re-derive them silently and diverge.
This ADR promotes them to dated decisions with explicit evidence and a stated
trigger for a future ADR.

These conventions do **not** change D1–D12. They operationalize choices the
frozen documents leave open.

---

## C-3 — `device_id` scheme

**Decision.** A CWC station `device_id` is
`cwc-subarnarekha-<station-slug>`, where `<station-slug>` is the lowercase,
ASCII, hyphen-separated form of the CWC `Station` name. The anchor is
`cwc-subarnarekha-rajghat` for CWC `Rajghat_1`.

**Rationale.** Stable identifiers are required for append-only sequences,
manifest node lists, and cross-run joins. A renamed slug orphans `seq_id`
sequences and silently breaks replay equivalence.

**Evidence.** The verified CWC file exposes 22 Subarnarekha `Station` values;
the anchor `Rajghat_1` and upstream chain (`Chandil Dam`, `Adityapur`,
`Saraikela Rd. Bridge`, `Jamshedpur`, `Ghatsila`, `Jamsholaghat`, `Fekoghat`,
`Mathani Road Bridge`) are all present and were slugged consistently in the six
manifests.

**Downstream dependencies.** `src/ingest`, `src/store` (`seq_id` continuity),
`manifests/*.json` node lists, replay hashes, EACM per-node reporting.

**New ADR trigger.** A second catchment is added (the prefix needs a
catchment/basin token); or CWC renames a station in a way that changes the slug
for an already-seeded sequence.

---

## C-5 — Episode definition

**Decision.** An **episode** is a maximal run of consecutive hourly readings
above a threshold. A single reading below the threshold closes the episode; a
new run starts only after a reading at or below threshold. A missing hour does
not by itself close an episode, but a missing hour is never counted as an
above-threshold hour.

**Rationale.** The episode definition *is* the EACM truth-label generator.
Changing the gap rule or the closing rule recomputes every truth label and
therefore every EACM cell.

**Evidence.** Under this rule the verified CWC 2021–2025 series yields 7
warning-level episodes (9.45 m) and 6 danger-level episodes (10.36 m) at
Rajghat_1, including the 2024-09-17 and 2024-09-19 crossings (peaks 10.64 m and
10.87 m) and the 2025-07-27 peak (11.05 m). The hero manifest window
2024-09-16..2024-09-20 contains two of those crossings.

**Downstream dependencies.** EACM truth rows, T-COMPOUND-01, T-CAL-01 event
counts, lead-time and missed-flood metrics, `docs/DATA_FEASIBILITY.md` §3 and §7.

**New ADR trigger.** Labels move to a different source or resolution; the gap
policy changes; or a future dataset supplies sub-daily event labels that make
the hourly threshold construction obsolete.

---

## C-6 — Minimum event count N = 6

**Decision.** The declared minimum event count for calibration claims is
**N = 6 danger-level episodes** at the anchor gauge over the verified window.

**Rationale.** This drives the `UNDERSAMPLED` flag. If N moves, bins that were
declared undersampled become citable (or vice versa), and the calibration
claims move with it.

**Evidence.** Rajghat_1 has exactly 6 danger-level episodes (20 hourly readings
at or above 10.36 m) across 2021-01-01..2025-12-31. It also has 7 warning-level
episodes. Row count (20,019) is not used as a substitute for event count.

**Downstream dependencies.** `src/calibration` (`UNDERSAMPLED` decision),
T-CAL-01, T-COMPOUND-01 event budget, paper calibration section.

**New ADR trigger.** Additional clean data raises the count; a QC decision
removes an episode; or the anchor gauge changes.

---

## C-7 — Label window and label source

**Decision.** Historical INDOFLOODS labels are used only for the joint window
**2019-06-12 .. 2020-05-27**. The modelling window **2021–2025** is labelled from
CWC threshold exceedance (C-5), because INDOFLOODS cannot label it.

**Rationale.** This is the ground truth for the paper. Mixing a label source
silently across periods would make the EACM incomparable across years and would
misstate the label resolution.

**Evidence.** INDOFLOODS level/event coverage for the three Subarnarekha gauges
ends **2020-05-27**. The CWC resource named "1991 - 2020" actually contains only
**2019-06-12 .. 2020-12-31** (a coverage defect recorded in
`docs/DATA_FEASIBILITY.md` §4.1). The recent CWC resource starts **2021-01-01**,
so there is **no overlap** between INDOFLOODS labels and the 2021–2025 stage
series. Within the joint 2019-06-12..2020-05-27 window, INDOFLOODS gauge-308
(Jamshedpur) has **no** event. INDOFLOODS is therefore retained only as
historical validation of threshold semantics, not as a 2021–2025 label source.

**Downstream dependencies.** EACM truth generation, T-COMPOUND-01, paper claims,
any statement about label quality or event resolution.

**New ADR trigger.** INDOFLOODS publishes post-2020 labels; a sub-daily labelled
dataset is verified; or the CWC window is extended backwards to create a longer
jointly labelled period.

---

## C-8 — `data_version` format

**Decision.** `data_version` is
`cwc-nwdp-river-water-level-hourly-subarnarekha-2021-2025@<fetch-date>`, with the
fetch date in ISO-8601 `YYYY-MM-DD`. The P0 value is
`cwc-nwdp-river-water-level-hourly-subarnarekha-2021-2025@2026-12-07`.

**Rationale.** Every result file cites `data_version` for T-CLAIM-01. If the
format drifts, result files cannot be joined to a dataset snapshot and the
reproducibility chain breaks.

**Evidence.** All six manifests carry this exact string; the feasibility
evidence JSON records the same source, row count (421,469), station count (22),
and observed range (2021-01-01 .. 2025-12-31).

**Downstream dependencies.** Every result file, T-CLAIM-01, `docs/PROVENANCE.md`,
the paper's data statement.

**New ADR trigger.** The source or resource changes; a re-fetch changes the
snapshot date; or a second data source is added.

---

## C-9 — Timestamps in IST (+05:30)

**Decision.** All event and arrival timestamps carry an explicit `+05:30`
offset. Naive datetimes are not permitted at an ICD boundary.

**Rationale.** ICD-1 requires an explicit offset, and replay determinism depends
on a single, unambiguous time base. CWC `Data Acquisition Time` values are IST.

**Evidence.** The verified CWC timestamps are local Indian time; every manifest
window (`2024-09-16T00:00:00+05:30` .. `2024-09-20T00:00:00+05:30`) and every
feasibility table uses `+05:30`. The `event_time`/`arrival_time` split is
preserved.

**Downstream dependencies.** `src/contracts.py` (`SensorRecord`,
`ForecastRecord`), `src/store`, replay hashing, T-REPLAY-01, T-LEAK-01.

**New ADR trigger.** A catchment outside IST is added, or a source that supplies
UTC is introduced without converting at the ingest boundary.
