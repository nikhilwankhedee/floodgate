# ADR-0001 — CWC Sentinel Value Rule

- **Status:** ACCEPTED
- **Date:** 2026-12-07
- **Supersedes:** the informal P0 assumption "0.0 and large negatives are
  missing" that was previously only recorded in a status report.
- **Related:** `docs/DATA_FEASIBILITY.md` §6, CWC/NWDP hourly stage source.

## Context

CWC telemetry stage series are machine-generated. A telemetry dropout, a unit
fault, or a decoding error can appear as an out-of-band number rather than as an
empty cell. If such a number is accepted as a real stage, it can corrupt the
rate-of-rise, the event labels, and the Evidence Sufficiency Score (ESS). The
danger is asymmetric: a false **valid** value can create false confidence, while
a false **missing** value can only push the system toward degradation or
abstention.

During P0 the verified Subarnarekha 2021–2025 resource was streamed in full
(421,469 data rows, 22 stations, observed range 2021-01-01 00:00 ..
2025-12-31 14:00). The observed facts are:

- **0** literal `0.0` stage values.
- **0** blank/non-numeric stage cells.
- **31** negative stage values across 7 stations, all isolated single readings,
  with magnitudes from 13.42 m to 852.52 m.
- The Rajghat_1 anchor is clean: 20,019 rows, 0 zeros, 0 negatives,
  min 3.80 m, max 11.05 m.

This means the earlier P0 statement that "empty stage cells = 0 in this file"
was **not supported by the file** and is withdrawn. The `0.0` clause below is a
defensive contract for other CWC resources and future ingests, not an observed
property of this file. The negative clause *is* directly evidenced.

## Decision

The canonical classification rule for a raw CWC stage value is:

1. A blank, non-numeric, `"-"`, `"NA"`, `null`, or otherwise unparseable value is
   **MISSING**.
2. An exact `0.0` is **MISSING** (telemetry null sentinel).
3. A value **strictly less than `-10.0` m** is **MISSING/INVALID**.
4. Every other numeric value is **VALID**, including small negatives such as
   `-0.01` and legitimate near-zero positives such as `0.02`.

The negative limit is **X = 10.0 m**, i.e. the rule rejects only values `< -10.0`.

`MISSING` is not zero. A missing value must never be imputed to zero or used as
evidence of low flow.

## Evidence

Source: `River Water Level CWC Subernarekha (2021 - 2025) Telemetry Hourly`,
streamed in full on 2026-12-07. The 31 negative observations:

| Station | Event time (IST) | Value (m) |
|---|---|---|
| Chandanpur | 2024-07-11 05:30 | -302.95 |
| Chandanpur | 2024-07-14 07:30 | -557.99 |
| Chandanpur | 2024-07-24 12:30 | -676.64 |
| Chandanpur | 2024-07-30 16:30 | -286.42 |
| Chandanpur | 2025-01-02 13:00 | -852.52 |
| Chandanpur | 2025-07-05 10:30 | -73.80 |
| Chandanpur | 2025-11-25 18:30 | -790.70 |
| Fekoghat | 2024-07-22 12:30 | -806.67 |
| Fekoghat | 2024-07-24 23:30 | -117.62 |
| Galudih Barrage | 2025-05-03 05:30 | -700.01 |
| Getalsud Reservoir | 2024-07-15 23:30 | -231.03 |
| Getalsud Reservoir | 2024-10-19 01:30 | -267.75 |
| Getalsud Reservoir | 2024-11-27 02:30 | -227.50 |
| Jamshedpur | 2024-07-26 22:30 | -487.40 |
| Jamshedpur | 2025-05-21 08:30 | -448.42 |
| Jamshedpur | 2025-12-01 15:00 | -26.74 |
| Jamsholaghat | 2024-07-04 19:30 | -36.42 |
| Jamsholaghat | 2025-05-23 14:30 | -596.92 |
| Jamsholaghat | 2025-12-28 05:30 | -414.72 |
| Jamsholaghat | 2025-12-31 14:00 | -340.94 |
| Jeypore | 2024-04-18 03:30 | -44.40 |
| Jeypore | 2024-04-30 14:30 | -28.40 |
| Jeypore | 2024-07-05 13:30 | -13.42 |
| Jeypore | 2024-07-06 04:30 | -541.42 |
| Jeypore | 2024-07-07 08:30 | -157.42 |
| Jeypore | 2024-07-14 11:30 | -773.42 |
| Jeypore | 2024-07-23 10:30 | -412.42 |
| Jeypore | 2025-04-26 06:30 | -349.56 |
| Jeypore | 2025-06-25 16:30 | -36.40 |
| Jeypore | 2025-11-10 15:00 | -292.41 |

Thirty of the 31 are `<= -26.74 m`; the smallest magnitude is `-13.42 m`, which
is still far below any physically plausible stage at these gauges (the smallest
positive non-anchor minimum in the file is 4.26 m). `X = 10.0 m` therefore
catches every observed artifact while leaving 10 m of headroom for a legitimate
below-datum reading.

The rule is implemented as a contract in `tests/test_sentinel_rule.py` against
`tests/fixtures/sentinel_cases.jsonl`, and is intentionally GREEN: it tests the
definition, not an unimplemented module.

## Risk

A legitimate near-zero or below-datum stage could be coerced. The two coercion
branches carry different risks:

- **Exact `0.0`:** a genuine stage of exactly `0.00 m` would be treated as
  missing. The verified anchor never reaches 0.00 m (min 3.80 m), so this is a
  theoretical risk in the current data.
- **Negative limit:** a legitimate stage below `-10.0 m` would be treated as
  invalid. No such value was observed at any gauge.

In both cases the coerced value becomes `MISSING`, which can lower ESS and push
the decision policy toward `DEGRADED`/`ABSTAIN`. The system could therefore
abstain during a real event whose only downstream evidence was a legitimate
near-zero reading. This is the safety-relevant failure mode: coercion removes
evidence, and the loss of evidence must never be silently converted into
`NO_WARNING`.

## Mitigation

1. `X = 10.0 m` is deliberately conservative: it is an order of magnitude larger
   than any plausible near-zero fluctuation and below every observed artifact.
2. `0.0` is treated as missing, but any coercion is written to the QC rejection
   log with station, event_time, raw value, reason, and rule id (`ADR-0001`).
3. Missing values are never imputed to zero and never enter the fusion or ESS
   numerator as low-stage evidence.
4. The decision policy treats a coerced anchor value as reduced evidence, not as
   evidence of "no flood"; failing safe means `DEGRADED`/`ABSTAIN`, not
   `NO_WARNING`.
5. Per-station refinement (a gauge-specific `X`) is explicitly deferred to a
   future ADR if the rejection log shows legitimate values being coerced.

## Consequences

Downstream modules that must import this rule or its classification:

- `src/ingest` — applies the rule at parse time.
- `src/qc` — records coercions in the rejection log.
- `src/reliability` — degrades trust for coerced rows.
- `src/fusion` — excludes coerced values from fusion.
- `src/ess` — treats coerced rows as missing evidence.
- `src/decision` — must not read missing as low flow.
- Event labeling in `docs/DATA_FEASIBILITY.md` — coerced rows do not count as
  sub-threshold "closing" readings.

## Alternatives considered

- **Treat `0.0` as a valid stage.** Rejected: `0.0` is a standard telemetry
  null; accepting it creates a false low-stage point, can fabricate a recession,
  and can suppress a real rise.
- **Treat every negative value as valid.** Rejected: values such as `-487.40 m`
  are physically impossible for these gauges and would corrupt rate-of-rise,
  labels, and ESS.
- **Treat every negative value as missing (no threshold).** Rejected: it would
  coerce a legitimate small below-datum reading and increase abstention without
  evidence that small negatives are faults. The conservative `-10.0 m` limit
  separates observed artifacts from plausible readings.
- **Rolling z-score outlier detection.** Deferred: it needs per-station
  statistics and a frozen baseline that do not exist at P0; a future ADR may
  replace the fixed limit.
