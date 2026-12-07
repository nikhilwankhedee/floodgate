# src/decision

**Single responsibility:** Apply the cost-sensitive policy and abstain rule and
emit exactly one action per cycle: `NO_WARNING | ADVISORY | WARNING | EMERGENCY |
ABSTAIN`. Hysteresis is default off. Every alert is written to the append-only
log before any UI, SMS, or buzzer action.

**ICD boundary:** ICD-4 — `AlertRecord` -> alert log, sync queue, UI, and local
alarm. `alert_id` is stable forever; dedupe is by `(device_id, seq_id)`.

**Failure states:** emits exactly one action every cycle; log-first is mandatory.

**P0 status:** README only. No implementation.