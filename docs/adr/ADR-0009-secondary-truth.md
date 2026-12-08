# ADR-0009 — Secondary truth source: no qualifying station, keep v1 labels

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** EACM truth labels for P2 and later; does **not** change the P1 label
  files or ADR-0001..0008.
- **Related:** `docs/adr/ADR-0004-labels-and-eacm.md`,
  `docs/adr/ADR-0002-conventions.md` (C-5/C-7),
  `docs/DATA_FEASIBILITY.md` §6/§7,
  `scripts/scan_secondary_truth.py`,
  `docs/secondary_truth_scan.json`.

## Context

The P2 plan asked whether a secondary gauge could label hours where the primary
anchor `Rajghat_1` is missing. The proposed fallback was Jamsholaghat at its
warning level 48.32 m. A secondary source is only useful if it is present on the
hours the primary is missing, and only acceptable if it has enough coverage to be
treated as a truth source rather than an imputation.

## Evidence

`scripts/scan_secondary_truth.py` reads the SHA-256-pinned CWC source and scans
the ADR-0007 hero window `2024-09-17T00:00:00+05:30 .. 2024-09-21T00:00:00+05:30`
(96 clock hours). Coverage = valid hours / 96.

| Station | valid | flood | no_flood | unknown | coverage | >= 80%? |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Rajghat_1 (primary) | 20 | 16 | 4 | 76 | 20.8% | no |
| Jamsholaghat (candidate) | 20 | 16 | 4 | 76 | 20.8% | **no** |
| Ghatsila (candidate) | 1 | 1 | 0 | 95 | 1.0% | **no** |

The missingness is **shared**: on the 76 Rajghat_1-unknown hours, Jamsholaghat
has a same-hour reading **0** times. Last-observation-carry-forward can fill only
2 / 6 / 12 hours at 1 / 3 / 6 hours of age, and those are stale observations, not
fresh independent truth.

Ghatsila has only one valid hero-window hour in the entire verified set
(2024-04-04 .. 2024-11-10), so it cannot be a truth source.

## Decision

1. **No secondary truth anchor qualifies.** Keep the v1 truth definition frozen
   in ADR-0004: truth = Rajghat_1 warning exceedance; missing Rajghat_1 hour =
   `unknown`. No labels v2 are generated and `data/derived/labels/` is unchanged.
2. **Do not impute truth.** A carried-forward or cross-station estimate may be an
   *evidence* input in P2, but it is never a truth label. Missing remains
   `unknown`.
3. The proposed primary-plus-secondary rule (fall back to Jamsholaghat at
   48.32 m when Rajghat_1 is missing and Jamsholaghat is fresh) is **not
   adopted** because the precondition `fresh` is almost never satisfied on the
   missing hours.
4. Report the 76/96 unknown hours honestly in every P2 EACM. The abstain gate is
   expected to convert those cells to `CORRECT_ABSTAIN`; that is a policy
   result, not a labels change.

## Consequences

- P2 three-arm tables use the v1 labels and are directly comparable with P1.
- `unknown` remains a large row (79% of the hero window); no calibration or
  policy claim may treat those hours as observed.
- A future ADR may adopt a secondary truth source only after a verified gauge
  with >= 80% coverage **on the primary's missing hours** exists. The trigger is
  new data, not a re-interpretation of the current file.
