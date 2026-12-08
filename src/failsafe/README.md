# src/failsafe

**Single responsibility:** the Arm 0 hard rule and its log-first alert service.

- `rule.py` — threshold OR rate-of-rise, stdlib only, no `src.forecast` import.
  Missing evidence can never trigger and is reported as
  `HARD_RULE_NO_EVIDENCE`.
- `service.py` — build an ICD-4 `AlertRecord`, append it to the store, then fire
  the local alarm. Never the reverse.

This package is the safety spine: it must keep working when the forecast stack
is disabled (T-FAILSAFE-01).

**P1 status:** implemented. No model, no fusion, no ESS, no abstain.
