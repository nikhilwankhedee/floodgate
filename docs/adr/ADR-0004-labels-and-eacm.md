# ADR-0004 — Truth labels and EACM convention

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** P1 labels, Arm 0 evaluation, all EACM tables.
- **Related:** `docs/VERIFICATION.md` §"Evidence-Action Confusion Matrix",
  `docs/adr/ADR-0002-conventions.md` C-5/C-7/C-8,
  `src/labels/episodes.py`, `src/evaluate/eacm.py`,
  `data/derived/labels/`.

## Context

VERIFICATION.md freezes the EACM shape but leaves three operational choices to
P1: what "flood" means per hour, how a missing anchor reading is labelled, and
how the five ICD-4 actions map onto three columns. Different choices would make
P1 and P2 tables incomparable.

## Decision

1. **Flood truth = warning exceedance.** An hour is `flood` when the reference
   gauge (`Rajghat_1`, `cwc-subarnarekha-rajghat`) has a valid stage
   `>= 9.45 m`. `no_flood` is a valid stage `< 9.45 m`. Danger-level episodes
   (`>= 10.36 m`) are reported separately and do not change the truth row.
   This is consistent with ADR-0002 C-7 (2021–2025 labelled from CWC
   exceedance).
2. **Missing is `unknown`, never `no_flood`.** A missing/invalid hour is the
   declared `unknown` row; the label generator enumerates unknown periods rather
   than silently filling or dropping them. This is the "missing != safe" rule.
3. **Action collapse.** `ADVISORY`, `WARNING` and `EMERGENCY` → `WARN`;
   `ABSTAIN` → `ABSTAIN`; `NO_WARNING` → `NO_WARNING`. Loudness is not the
   question; acting vs abstaining vs staying silent is.
4. **Arm 0 has no ABSTAIN.** Its ABSTAIN column is reported as zeros, not
   omitted, so the P1 table is directly comparable with P2 Arms 1/2.
5. **Primary metric** is exactly `FALSE_CONFIDENCE + MISSED_FLOOD`, counted per
   fault class and per arm. Totals, per-row and per-column counts are always
   reported alongside it so a table cannot hide its denominator.
6. **One label per clock hour.** A reading at `HH:30` labels hour `HH:00`;
   this prevents the 30-minute sampling offset from creating phantom gaps.

## Consequences

- Rajghat_1 yields 7 warning and 6 danger episodes over 2021–2025 (ADR-0002
  C-6 witness); the hero window 2024-09-16..19 has 16 `flood`, 4 `no_flood`
  and 76 `unknown` hours.
- Unknown hours dominate the P1 hero window. Arm 0 emits `NO_WARNING` on
  unknown, so its primary metric is dominated by `FALSE_CONFIDENCE`; that is an
  honest property of an ungated baseline, not a defect in the matrix.
- P2 must keep this mapping unchanged to compare arms; any change requires a
  new ADR and a re-run of both arms.
