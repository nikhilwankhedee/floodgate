# ADR-0007 — Hero window: retire 2024-09-16..19 and adopt 2024-09-17..20

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** P1 T-COMPOUND-01 hero window, the derived replay fixture, and every
  fault manifest used by the P1 exit run.
- **Supersedes:** the hero-window choice recorded in
  `docs/DATA_FEASIBILITY.md` §7 and referenced in
  `docs/adr/ADR-0006-arm0-thresholds.md`. It does **not** change the Arm 0
  thresholds or any frozen document.
- **Evidence:** `scripts/investigate_hero_window.py`,
  `docs/hero_window_scan.json`,
  `results/eacm/p1_arm0_eacm_pre_adr0007.md`.

## Context

P1-FIX ISSUE 1 found that the P0 hero window
`2024-09-16T00:00:00+05:30 .. 2024-09-20T00:00:00+05:30` has only 20 valid
Rajghat_1 hours out of 96: **79% of the window is missing**. A table computed on
that window is technically traceable but scientifically weak, so the window was
re-investigated before any model work begins.

## Evidence

`scripts/investigate_hero_window.py` reads the SHA-256-pinned CWC source from
`data/manifest.json` and never downloads. It classifies every missing
Rajghat_1 clock hour into exactly one ADR-0001 reason and scans every 4-, 5-,
6- and 7-day day-aligned window in 2021-2025.

### Missing-reason audit

| window | expected | valid | flood | no_flood | unknown | coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| retired 2024-09-16..19 | 96 | 20 | 16 | 4 | 76 | 20.8% |
| ADR-0007 2024-09-17..20 | 96 | 20 | 16 | 4 | 76 | 20.8% |

| missing reason | retired count | ADR-0007 count | sample |
| --- | ---: | ---: | --- |
| sentinel `0.0` | 0 | 0 | none — Rajghat_1 has no literal zeros |
| sentinel `< -10.0 m` | 0 | 0 | none — Rajghat_1 has no impossible negatives |
| blank / non-numeric cell | 0 | 0 | none — every present Rajghat_1 row is numeric |
| timestamp absent | 76 | 76 | `2024-09-16T00:00:00+05:30` (retired) / `2024-09-17T00:00:00+05:30` (ADR-0007): no CSV row |

The 79% gap is therefore **not** a sentinel-handling bug. It is a real telemetry
gap: the Rajghat_1 gauge has no rows on 2024-09-16, 2024-09-18 or 2024-09-20,
and only 11 and 9 hourly rows on the two flood days (2024-09-17 and 2024-09-19).
This is exactly the failure mode the project exists to expose; it is not
something to impute away.

### Candidate-window scan

Ranking is `flood_hours * coverage`, where
`coverage = (flood + no_flood) / window_hours`. Missing or invalid hours are
`unknown` and remain in the denominator.

Raw top 5 (all are overlapping shifts of the same September 2024 flood event):

| rank | start | end | days | flood | no_flood | unknown | coverage |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 2024-09-16 | 2024-09-20 | 4 | 16 | 4 | 76 | 20.8% |
| 2 | 2024-09-17 | 2024-09-21 | 4 | 16 | 4 | 76 | 20.8% |
| 3 | 2024-09-15 | 2024-09-20 | 5 | 16 | 4 | 100 | 16.7% |
| 4 | 2024-09-16 | 2024-09-21 | 5 | 16 | 4 | 100 | 16.7% |
| 5 | 2024-09-17 | 2024-09-22 | 5 | 16 | 4 | 100 | 16.7% |

Distinct non-overlapping flood events across 2021-2025:

| start | end | days | flood | no_flood | unknown | coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2024-09-16 | 2024-09-20 | 4 | 16 | 4 | 76 | 20.8% |
| 2025-07-25 | 2025-07-29 | 4 | 10 | 5 | 81 | 15.6% |
| 2025-06-20 | 2025-06-26 | 6 | 2 | 18 | 124 | 13.9% |
| 2025-06-27 | 2025-07-03 | 6 | 2 | 5 | 137 | 4.9% |

There are only four distinct flood-bearing windows in the whole dataset. The
best achievable coverage with at least one flood hour is **20.8%**. A 100%
coverage window exists only when there is no flood (for example,
2021-01-02..2021-01-06). **No 4-7 day flood-bearing window reaches the 80%
target.**

## Decision

1. **Retire** `2024-09-16T00:00:00+05:30 .. 2024-09-20T00:00:00+05:30` as the
   hero window.
2. **Adopt** `2024-09-17T00:00:00+05:30 .. 2024-09-21T00:00:00+05:30`
   (half-open) as the ADR-0007 hero window. The rank-1 scan entry
   (`2024-09-16 .. 2024-09-20`) *is* the retired P0 window, so it is
   ineligible by the decision above. Rank 2 is the highest-ranked eligible
   window: it starts on the first observed flood day, includes both flood
   pulses (2024-09-17 and 2024-09-19), and has the same 16 flood / 4 no-flood
   / 76 unknown hours. Its 20.8% coverage is the dataset maximum for any
   non-retired flood-bearing 4-7 day window.
3. **Document the compromise.** The missing 76 hours stay `unknown`; they are
   never zero-filled, interpolated, or re-labelled `no_flood`. Arm 0 will emit
   `NO_WARNING` on them and therefore `FALSE_CONFIDENCE` in the EACM. The P1
   table is an honest ungated baseline, not a performance claim, and the P2
   abstain gate has a concrete target.
4. The 2025-07-25..29 window is retained as a secondary flood window for P2
   robustness checks, but it is not the P1 hero window because it has only 10
   flood hours and 15.6% coverage.

## Consequences

- Every `manifests/*_001.json` and `manifests/compound_002.json` uses the
  ADR-0007 window; a manifest/window mismatch is a validation failure.
- `tests/fixtures/compound_replay.jsonl` is regenerated for the new window by
  `scripts/build_replay.py` (672 rows: 7 stations × 96 hours).
- The pre-ADR-0007 table is archived at
  `results/eacm/p1_arm0_eacm_pre_adr0007.md`. Its per-manifest JSONs were
  overwritten by the ADR-0007 re-run; recover them from commit `c75244c`.
- `docs/DATA_FEASIBILITY.md` and `docs/adr/ADR-0006-arm0-thresholds.md` keep
  their historical text. This ADR supersedes only their hero-window reference,
  not their data findings or thresholds.
- Changing the window again requires a new ADR and a re-run of every arm; P1 and
  P2 tables must never be compared across different windows.
