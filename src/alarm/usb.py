"""USB buzzer stub.

Deferred to P3 with hardware.  The P1 contract requires the abstraction and an
honest status: with no device attached this returns ``ALARM_FAILED`` so the UI
and log never claim the buzzer succeeded (T-ALARM-01 semantics).
"""

from __future__ import annotations

from typing import Any

from .base import ALARM_FAILED, ALARM_OK, AlarmResult


class UsbAlarm:
    name = "usb"

    def __init__(self, present: bool = False) -> None:
        self.present = present

    def trigger(self, alert: Any) -> AlarmResult:
        if self.present:
            return AlarmResult(ALARM_OK, self.name, "simulated USB buzzer fired")
        return AlarmResult(
            ALARM_FAILED,
            self.name,
            "hardware not present; USB buzzer deferred to P3",
        )
