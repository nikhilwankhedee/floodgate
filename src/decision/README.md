# src/decision

**Single responsibility:** Arm 0 policy, the local alert path, and deterministic
replay.

- `policy.py` — Arm 0 action/reason: trigger + danger → `EMERGENCY`, trigger →
  `WARNING`, otherwise `NO_WARNING`. No cost policy, no abstain, no hysteresis.
- `engine.py` — the one sequencing of features → hard rule → ICD-4 → alert log →
  alarm → UI state; writes `cycles.ndjson` for EACM joins.
- `alert_path.py` — T-OFFLINE-01 path; no socket imports.
- `replay.py` — T-REPLAY-01 path; deterministic seeded identifiers, no wall
  clock in the alert log.

**P1 status:** implemented. Arm 1/2 decision policy is P2 and must not be
smuggled in here.
