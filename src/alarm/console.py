"""Console/file alarm used by tests and local runs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .base import ALARM_OK, AlarmResult


class ConsoleAlarm:
    name = "console"

    def __init__(self, log_path: str | Path | None = None) -> None:
        self.log_path = Path(log_path) if log_path is not None else None
        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def trigger(self, alert: Any) -> AlarmResult:
        if isinstance(alert, dict):
            payload = dict(alert)
        else:
            payload = alert.model_dump(mode="json")  # type: ignore[union-attr]
        payload = {
            "alarm": self.name,
            "status": ALARM_OK,
            "alert_id": payload.get("alert_id"),
            "action": payload.get("action"),
            "issued_at": payload.get("issued_at"),
        }
        line = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        if self.log_path is not None:
            with self.log_path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line + "\n")
                handle.flush()
        else:  # pragma: no cover - manual runs
            print(f"ALARM {line}")
        return AlarmResult(ALARM_OK, self.name, f"logged {payload.get('alert_id')}")
