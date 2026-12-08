"""No-op alarm, the default in CI."""

from __future__ import annotations

from typing import Any

from .base import ALARM_OK, AlarmResult


class NullAlarm:
    name = "null"

    def trigger(self, alert: Any) -> AlarmResult:
        alert_id = _alert_id(alert)
        return AlarmResult(ALARM_OK, self.name, f"no-op for {alert_id}")


def _alert_id(alert: Any) -> str:
    if isinstance(alert, dict):
        return str(alert.get("alert_id", "?"))
    return str(getattr(alert, "alert_id", "?"))
