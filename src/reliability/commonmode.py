"""Gateway common-mode detection (T-COMMONMODE-01).

Two or more members of one gateway unavailable in the same hour is a suspect
common-mode event. An episode that spans at least ``COMMONMODE_CONFIRM_HOURS``
suspect hours (clustered within ``COMMONMODE_WINDOW_HOURS``) is CONFIRMED. The
state is a hard switch: anything other than CLEAR makes cross-sensor consistency
unusable as independent evidence (ICD-2).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from src.reliability.constants import (
    DEFAULT_CONSTANTS,
    GROUPS,
    ReliabilityConstants,
)

_RANK = {"CLEAR": 0, "SUSPECT": 1, "CONFIRMED": 2}


def _hour_key(moment: datetime) -> datetime:
    return moment.replace(minute=0, second=0, microsecond=0)


def _hours_between(later: datetime, earlier: datetime) -> float:
    return (later - earlier).total_seconds() / 3600.0


def detect_common_mode(
    rows: list[dict[str, Any]], constants: ReliabilityConstants | None = None
) -> dict[str, str]:
    """Return ``{PRIMARY|REDUNDANT|UPSTREAM: CLEAR|SUSPECT|CONFIRMED}``."""

    settings = constants or DEFAULT_CONSTANTS
    gateway_groups: dict[str, set[str]] = {}
    unavailable: dict[str, dict[datetime, set[str]]] = {}

    for row in rows:
        gateway = str(row.get("gateway_id", ""))
        gateway_groups.setdefault(gateway, set()).add(str(row["group"]))
        if (not row["range_ok"]) or row["stale"]:
            hour = _hour_key(row["event_time"])
            unavailable.setdefault(gateway, {}).setdefault(hour, set()).add(
                str(row["device_id"])
            )

    states = {group: "CLEAR" for group in GROUPS}

    for gateway, per_hour in unavailable.items():
        suspect_hours = sorted(
            hour for hour, devices in per_hour.items() if len(devices) >= 2
        )
        if not suspect_hours:
            continue

        episode_lengths: list[int] = []
        current = 1
        for previous, hour in zip(suspect_hours, suspect_hours[1:]):
            if _hours_between(hour, previous) <= settings.COMMONMODE_WINDOW_HOURS:
                current += 1
            else:
                episode_lengths.append(current)
                current = 1
        episode_lengths.append(current)

        longest = max(episode_lengths)
        state = "CONFIRMED" if longest >= settings.COMMONMODE_CONFIRM_HOURS else "SUSPECT"
        for group in gateway_groups.get(gateway, set()):
            if _RANK[state] > _RANK[states[group]]:
                states[group] = state

    return states


__all__ = ["detect_common_mode"]
