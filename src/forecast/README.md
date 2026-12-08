# src/forecast

**Single responsibility (P1):** build leak-free feature rows for Arm 0.

- `features.py` — one row per observation with `event_time` and `issue_time`;
  `event_time <= issue_time` is enforced by clamping malformed arrival times;
  missing values stay `None`; features are current stage, previous stage,
  delta and rate-of-rise over the configured window.

**P1 status:** features only. There is no model, no training, and no import of
`torch`, `sklearn`, `xgboost` or any model dependency. The GRU lives here in P2
behind the same issue-time contract.
