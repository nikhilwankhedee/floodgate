# FloodGate — Data Feasibility Report (P0)

**Status:** P0 deliverable T6.
**Basis:** P0 HTTP probes against public source endpoints. Machine-readable
evidence is frozen in `docs/data_feasibility_evidence.json`; this document is
the human-readable record required by `docs/SCOPE_FREEZE.md` D1/D2.
**Frozen inputs:** this report does not modify `SCOPE_FREEZE.md`,
`ARCHITECTURE.md`, `VERIFICATION.md`, or `FAULT_MANIFEST_SCHEMA.md`.

---

## 1. Frozen decisions recorded here

### RESOLUTION_DECISION

> Stage = hourly (CWC telemetry). Rainfall = daily (INDOFLOODS event
> accumulations; IMD daily grid not directly verified). Event labels = hourly
> threshold-exceedance derived from CWC stage, cross-checked against INDOFLOODS
> daily historical events.

### EVENT_DEFINITION

> Flood = at least one hourly CWC stage reading >= the gauge warning level.
> Severe flood = at least one hourly reading >= the gauge danger level. For
> Rajghat_1: warning 9.45 m, danger 10.36 m. Episode = maximal run of consecutive
> hourly readings above threshold; a gap of one or more readings below threshold
> closes the episode.

### PIVOT_DECISION

PIVOT_DECISION: NORMAL (sub-daily)

**Justification.** D1's fallback condition did not occur. A confirmed,
downloadable, hourly CWC/NWDP stage series exists for the named catchment and was
verified: 71,737,418 bytes, 421,469 data rows, 22 stations,
2021-01-01 00:00 .. 2025-12-31 14:00 (CWC local timestamps; the range is the
observed minimum and maximum, not file order — the file is not guaranteed to be
time-sorted). The project therefore does **not** pivot to the rainfall +
INDOFLOODS demonstrator.

Under D2, sub-daily claims are limited to what was verified: hourly stage and
hourly derived threshold events. No minute-scale flash-flood claim is made,
because sub-daily rainfall and sub-daily event labels were **not** both verified.
That is a claim restriction, not a pivot: the stage series itself is sub-daily and
supports the NORMAL (sub-daily) decision.

---

## 2. Catchment lock

| Field | Value |
|---|---|
| Catchment | Lower Subarnarekha at Rajghat |
| River / basin | Subarnarekha |
| States | Jharkhand, Odisha, West Bengal |
| Anchor gauge (CWC) | `Rajghat_1` |
| Anchor gauge (INDOFLOODS) | `INDOFLOODS-gauge-731` (Rajghat) |
| Anchor coordinates | 21.7678 N, 87.1642 E |
| Warning level | 9.45 m |
| Danger level | 10.36 m |

Upstream chain used for the multi-gauge story (CWC station names, slugged to
`device_id` as `cwc-subarnarekha-<station>`):

`chandil-dam` -> `adityapur` -> `saraikela` -> `jamshedpur` -> `ghatsila` ->
`jamsholaghat` -> `fekoghat` -> `mathani` -> **`rajghat` (anchor)**.

Rajghat_1 was chosen as the timer because it is the one Subarnarekha station in
the verified file whose values are physically plausible and internally
consistent across the full window (3.80 m .. 11.05 m, zero zero-sentinels, no
negative sentinels). See section 6.

---

## 3. Event count and minimum N

Declared minimum event count: **6** (danger-level episodes).

| Gauge | Threshold | Hours >= threshold | Episodes | Years |
|---|---|---|---|---|
| Rajghat_1 | warning 9.45 m | 30 | 7 | 2021–2025 |
| Rajghat_1 | danger 10.36 m | 20 | 6 | 2021–2025 |
| Jamsholaghat | warning 48.32 m | 38 | 8 | 2021–2025 |
| Jamshedpur | warning 122.5 m | 3,202* | 634* | 2021–2025 |

\* Jamshedpur counts are not usable as event evidence: the series contains
impossible negative values and long flat plateaus at 127.58/128.6 m, so the
threshold counts are sentinel artefacts. They are reported for completeness and
excluded from the event-count basis.

**Basis:** 6 danger-level episodes at the clean anchor (7 warning-level
episodes). This satisfies "event count >= minimum N declared". Row count is not
used as a substitute for event count.

---

## 4. Verified sources

### 4.1 CWC River Water Level (Telemetry - Hourly), NWDP — VERIFIED

- Dataset page: `https://nwdp.nwic.gov.in/dataset/river-water-level-telemetry-hourly-central-water-commission-cwc`
- API: `https://nwdp.nwic.gov.in/api/3/action/package_show?id=river-water-level-telemetry-hourly-central-water-commission-cwc`
- Title, licence: "River Water Level (Telemetry - Hourly), Central Water Commission
  (CWC)"; licence "Other (Open)"; 58 resources.
- HTTP status on probe: 200.

Resources actually inspected:

| Resource label | Bytes | Rows | Stations | Observed coverage |
|---|---|---|---|---|
| Subernarekha (2021 - 2025) | 71,737,418 | 421,469 | 22 | 2021-01-01 00:00 .. 2025-12-31 14:00 (min..max; file order is not time-sorted) |
| Subernarekha (1991 - 2020) | 30,080,205 | 177,696 | 21 | 2019-06-12 05:30 .. 2020-12-31 13:30 |
| Subernarekha (1961 - 1990) | 3,627 | 20 | — | tiny historical slice; not sufficient alone |

**Coverage defect (recorded, not hidden):** the resource labelled "1991 - 2020"
contains only 2019-06-12 .. 2020-12-31. It is not a 30-year series. Any downstream
claim must use the observed coverage, never the filename. The 2021–2025 file is
also not time-sorted: its last row by file order is not its latest event time, so
coverage is always computed as `min(event_time)`/`max(event_time)`. The Rajghat_1
anchor itself spans 2021-01-01 05:30 .. 2025-12-29 14:30.

Station columns: `Station`, `Agency`, `State`, `District`, `River`, `Basin`,
`Latitude`, `Longitude`, `RL_of_zeroGauge`, `Data Acquisition Time`,
`River Water Level Telemetry Hourly (meter)`.

Subarnarekha station names available for `device_id`: Adityapur, Balimundali,
Bara Ghagara, Baripada, Basantpur, Chandanpur, Chandil Dam, Fekoghat, Galudih
Barrage, Getalsud Reservoir, Ghatsila, Jamshedpur, Jamsholaghat, Jeypore, Kanke
Rd. Bridge, Karkari Road Bridge, Mathani Road Bridge, Muri, Paradih, Rajghat_1,
Rd.Bridge D/S of Chandil Dam, Saraikela Rd. Bridge.

### 4.2 INDOFLOODS — VERIFIED (historical labels only)

- Record: `https://zenodo.org/records/14584655`
- DOI: `10.5281/zenodo.14584655`
- Title: "INDOFLOODS: A Comprehensive Database for Flood Events in India Enhanced
  with Catchment Attributes"
- Publication date 2025-01-24; version 1.0; licence CC-BY-4.0.
- Files verified: `floodevents_indofloods.csv` (4,548 events),
  `precipitation_variables_indofloods.csv` (T1d..T10d daily accumulations, 4,548
  rows), `metadata_indofloods.csv` (214 gauges),
  `catchment_characteristics_indofloods.csv` (155 gauges),
  `catchments_shapefiles_indofloods.zip`, `variables_description_indofloods.pdf`.

Subarnarekha gauges in INDOFLOODS:

| Gauge ID | Station | Lat, Lon | Warning | Danger | Level coverage |
|---|---|---|---|---|---|
| INDOFLOODS-gauge-308 | Jamshedpur | 22.8156, 86.2161 | 122.5 | 123.5 | 1972-02-01 .. 2020-05-27 |
| INDOFLOODS-gauge-727 | Jamsholaghat | 22.2197, 86.7167 | 48.32 | 49.16 | 2004-06-17 .. 2020-05-27 |
| INDOFLOODS-gauge-731 | Rajghat | 21.7678, 87.1642 | 9.45 | 10.36 | 2017-01-01 .. 2020-05-27 |

Subarnarekha event total: 49 (25 "Severe Flood", 24 "Flood").

**Label overlap constraint (binding):** INDOFLOODS level/event coverage ends
2020-05-27. The CWC "1991-2020" file starts 2019-06-12, so the joint labelled
window is 2019-06-12 .. 2020-05-27. **No gauge-308 event falls inside that
window.** Therefore the 2021–2025 CWC series is *unlabelled* by INDOFLOODS, and
event labels for the modelling window must be derived from CWC warning/danger
exceedance (section 1). INDOFLOODS is retained only as historical
cross-validation of the threshold semantics, not as a 2021–2025 label source.

---

## 5. Gated or failed sources

| Item | Status | Finding |
|---|---|---|
| IMD Pune 0.25° gridded rainfall NetCDF | GATED | Landing page returns HTTP 200 (14,141 bytes) but contains only HTML/CSS/JS links and no data-download link. Sibling `Rainfall_25_Bin.html` returns 200 (14,159 bytes) with no file links; `Rainfall_1_Bin.html` returns 404; `griddata.html` raises HTTPError. No NetCDF file was downloaded or verified at P0. P1 must verify a direct endpoint before IMD rainfall is used. |
| Sub-daily rainfall | GATED | No verified sub-daily source. IMD is daily; INDOFLOODS precipitation is daily cumulative (T1d..T10d). D2 therefore prohibits minute-scale flash-flood claims. |
| Joint INDOFLOODS labels with 2021–2025 CWC stage | GATED | INDOFLOODS ends 2020-05-27; recent CWC file starts 2021-01-01; no overlap. |
| Historical CWC 1991–2020 full series | FAILED_AS_LABELLED | Resource named "1991 - 2020" actually contains only 2019-06-12 .. 2020-12-31. |
| Git commit hash provenance | RESOLVED | Git 2.56.1 installed and the repo initialised; the frozen P0 commit is tagged `p0-frozen`. Hash and tracked/ignored inventory are in `docs/PROVENANCE.md`. |

### 5.1 Rainfall forcing resolution

| Field | Value |
|---|---|
| Source used | IMD Pune 0.25° gridded **daily** rainfall is the intended source but is **GATED** (no direct download verified). INDOFLOODS daily event accumulations (`T1d..T10d`) are **VERIFIED** but historical only. No IMERG or other 30-min source was used. For the 2021–2025 window the only rainfall forcing is the declared cached scenario, which is an input, not a measured field. |
| Temporal resolution | **Daily** (24-hour accumulations). No hourly or 30-min rainfall was verified. |
| Spatial resolution | IMD 0.25° (~25 km) grid (GATED); INDOFLOODS event/catchment-scale accumulations (VERIFIED). |
| Date range covered | INDOFLOODS events 1973–2019, with level/event coverage to 2020-05-27; joint labelled overlap with CWC is 2019-06-12 .. 2020-05-27. IMD date range unknown while GATED. **No observed rainfall is verified for 2021–2025.** |
| License | INDOFLOODS CC-BY-4.0 (verified); IMD licence not confirmed at P0. |
| Download status | INDOFLOODS **SUCCESS** (Zenodo record 14584655 verified); IMD 0.25° **GATED**. |

> Claim: sub-daily stage forecasting with daily rainfall forcing. This does NOT support convective flash-flood nowcasting; the paper abstract and pitch must state this explicitly.

Until the IMD row is resolved, rainfall features are limited to INDOFLOODS daily
event accumulations plus the cached rain scenarios named in the fault manifests
(`none`, `light_cached`, `heavy_cached`, `nowcast_hold`). A cached scenario is an
explicitly labelled input, not a fabricated observation.

---

## 6. Data-quality findings (the reason for the anchor choice)

| Station | Rows | 0.0 values | Negatives | Min (m) | Max (m) | Assessment |
|---|---|---|---|---|---|---|
| Rajghat_1 | 20,019 | 0 | 0 | 3.80 | 11.05 | CLEAN. Physically plausible. Usable anchor. |
| Jamshedpur | 20,304 | 0 | 3 | -487.4 | 128.6 | CONTAMINATED. Impossible negatives and long flat plateaus at 127.58/128.6 m. Must be QC-flagged, never trusted as evidence. |
| Jamsholaghat | 16,135 | 0 | 4 | -596.92 | 58.22 | CONTAMINATED. Impossible negatives. QC required. |
| Chandil Dam | 18,735 | 0 | 0 | 174.91 | 802.49 | RESERVOIR DATUM. Not a river-stage threshold gauge. Treat as a reservoir node, not a rain/flood stage. |

**Sentinel rule (frozen in `docs/adr/ADR-0001-cwc-sentinel-rule.md`):** exact
`0.0` is missing; a value strictly less than `-10.0 m` is missing/invalid; every
other numeric value is valid, including `0.02 m` and `-0.01 m`. Across the full
421,469-row file there are **0** literal `0.0` values, **0** blank stage cells,
and **31** negative values across 7 stations (magnitudes 13.42–852.52 m, all
isolated readings). The anchor Rajghat_1 has 0 zeros and 0 negatives.
*Missing is not zero.* A coerced value is recorded with provenance and can only
reduce confidence; it must never create high-confidence evidence. The earlier P0
claim that CWC encodes gaps as `0.0` was not supported by this file and is
withdrawn; the `0.0` branch is a defensive contract for other CWC resources.

This is the empirical justification for the project's central safety rule: the
failure modes that matter are present in the real public data, not invented for
the demo.

---

## 7. Verified 2021–2025 warning episodes

### Rajghat_1, threshold 9.45 m (7 episodes)

| Start | End | Peak (m) | Hours |
|---|---|---|---|
| 2024-09-17 10:30 | 2024-09-17 12:30 | 10.23 | 3 |
| 2024-09-17 14:30 | 2024-09-17 16:30 | 10.44 | 3 |
| 2024-09-17 18:30 | 2024-09-17 19:30 | 10.64 | 2 |
| 2024-09-19 10:30 | 2024-09-19 17:30 | 10.87 | 8 |
| 2025-06-20 22:30 | 2025-06-22 23:30 | 10.61 | 2 |
| 2025-07-01 04:30 | 2025-07-02 09:30 | 10.44 | 2 |
| 2025-07-27 12:30 | 2025-07-27 21:30 | 11.05 | 10 |

### Jamsholaghat, threshold 48.32 m (8 episodes)

| Start | End | Peak (m) | Hours |
|---|---|---|---|
| 2024-05-15 16:30 | 2024-05-15 17:30 | 58.22 | 2 |
| 2024-09-17 10:30 | 2024-09-17 13:30 | 51.03 | 4 |
| 2024-09-17 15:30 | 2024-09-17 17:30 | 51.32 | 3 |
| 2024-09-17 19:30 | 2024-09-17 19:30 | 51.44 | 1 |
| 2024-09-19 10:30 | 2024-09-19 17:30 | 49.90 | 8 |
| 2025-06-20 00:30 | 2025-06-20 22:30 | 52.05 | 5 |
| 2025-07-08 15:30 | 2025-07-09 05:30 | 49.46 | 3 |
| 2025-07-27 10:30 | 2025-07-27 21:30 | 52.19 | 12 |

### Hero window used by all six fault manifests

**2024-09-16 00:00 .. 2024-09-20 00:00 (+05:30).** This is a real multi-gauge
flood cluster: Rajghat_1 crosses warning on 2024-09-17 and 2024-09-19 (peak
10.87 m), and Jamsholaghat crosses warning on 2024-09-17 and 2024-09-19. Every
manifest reuses this window so the fault class is the only changing variable.

---

## 8. What this report does *not* claim

- It does not claim minute-scale flash-flood prediction (D2 restriction).
- It does not claim IMD gridded rainfall is available (GATED).
- It does not claim a 30-year Subarnarekha history exists (FAILED_AS_LABELLED).
- It does not claim INDOFLOODS labels the 2021–2025 series (GATED).
- It does not claim Jamshedpur/Jamsholaghat/Chandil values are trustworthy
  (CONTAMINATED / RESERVOIR DATUM).
- It does not claim a P1 result-file commit hash; the P0 provenance commit and
  tag exist, but every future result file must cite its own real commit hash.

## 9. P1 entry conditions implied by this report

1. Feature pipeline must encode the ADR-0001 sentinel rule (exact `0.0` missing;
   value `< -10.0 m` missing/invalid; all else valid) and prove it on the
   Rajghat_1 anchor before any model is trained.
2. The 2021–2025 label source is CWC threshold exceedance; INDOFLOODS is used
   only for historical threshold validation.
3. Rainfall inputs are limited to the four declared cached scenarios until IMD
   is verified.
4. Every result file carries a real `commit`, `seed`, `manifest_id`, and
   `data_version`; `uncommitted` is no longer an acceptable commit value.
