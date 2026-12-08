# src/alarm

**Single responsibility:** the local buzzer abstraction. Every implementation
returns `ALARM_OK` or `ALARM_FAILED` and records the status; the alert log write
must happen first.

- `NullAlarm` — no-op, default in CI.
- `ConsoleAlarm` — writes to a local log, default in tests.
- `UsbAlarm` — P3 hardware stub; with no device it reports `ALARM_FAILED`.

**P1 status:** implemented. No network, no SMS, no silent success.
