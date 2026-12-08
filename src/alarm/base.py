"""Alarm protocol and result status."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

ALARM_OK = "ALARM_OK"
ALARM_FAILED = "ALARM_FAILED"


@dataclass(frozen=True)
class AlarmResult:
    status: str
    alarm: str
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == ALARM_OK


@runtime_checkable
class Alarm(Protocol):
    def trigger(self, alert: Any) -> AlarmResult: ...
