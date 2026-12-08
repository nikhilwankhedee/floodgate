# src/evaluate

**Single responsibility:** compute the frozen Evidence-Action Confusion Matrix
(EACM) from `{truth, action}` rows.

- Truth rows: `flood | no_flood | unknown`.
- Action columns: `NO_WARNING | WARN | ABSTAIN`; `ADVISORY`, `WARNING` and
  `EMERGENCY` collapse to `WARN`.
- Cells are named exactly as in `docs/VERIFICATION.md`.
- Primary metric: `FALSE_CONFIDENCE + MISSED_FLOOD`.

**P1 status:** implemented and unit-tested. It contains no model and no policy;
it only counts what another module decided.
