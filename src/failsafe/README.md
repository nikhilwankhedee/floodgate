# src/failsafe

**Single responsibility:** Run the threshold + rate-of-rise hard rule and drive
the local buzzer. This path must not import, call, or wait for the forecast,
calibration, ESS, or decision modules. It can escalate independently.

**ICD boundary:** reads raw/fused observations and emits a hard-rule decision and
`AlertRecord` with `hard_rule_fired=true`, `reason=HARD_RULE_TRIGGERED`.

**Failure states:** `IDLE | TRIGGERED`.

**P0 status:** README only. No implementation.