"""Local alarm abstraction.  No network, no silent failure.

Every implementation returns an :class:`AlarmResult` and records either
``ALARM_OK`` or ``ALARM_FAILED``.  ``UsbAlarm`` is intentionally a P3 stub: with
no hardware attached it must report ``ALARM_FAILED``, never a fake success.
"""

from __future__ import annotations

from .base import ALARM_FAILED, ALARM_OK, Alarm, AlarmResult
from .console import ConsoleAlarm
from .null import NullAlarm
from .usb import UsbAlarm

__all__ = [
    "ALARM_FAILED",
    "ALARM_OK",
    "Alarm",
    "AlarmResult",
    "ConsoleAlarm",
    "NullAlarm",
    "UsbAlarm",
    "make_alarm",
]


def make_alarm(name: str, **kwargs: object) -> Alarm:
    key = name.strip().lower()
    if key in {"null", "none"}:
        return NullAlarm()
    if key in {"console", "log"}:
        return ConsoleAlarm(**kwargs)  # type: ignore[arg-type]
    if key in {"usb", "hardware"}:
        return UsbAlarm(**kwargs)  # type: ignore[arg-type]
    raise ValueError(f"unknown alarm: {name!r}")
