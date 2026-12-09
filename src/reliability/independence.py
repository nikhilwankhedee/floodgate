"""Independence term: the common-mode hard switch.

Groups are PRIMARY (the anchor), REDUNDANT (witnesses), and UPSTREAM (drivers).
A group is independent only when its common-mode state is CLEAR. SUSPECT and
CONFIRMED both return False: the frozen ICD-2 invariant is "anything other than
CLEAR is unusable as independent evidence".
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from src.reliability.constants import GROUPS


def is_independent(
    group: str,
    timestamp: datetime | None,
    common_mode_map: dict[str, str],
) -> bool:
    """Return False when the group's common-mode state is not CLEAR.

    ``timestamp`` is accepted for the S7 call shape; independence is a hard
    switch, not a time-decaying term.
    """

    return common_mode_map.get(group, "CLEAR") == "CLEAR"


def cross_sensor_consistency(group: str, common_mode_map: dict[str, str]) -> str:
    """Report whether a group's consensus may be used as independent evidence."""

    return "INDEPENDENT" if is_independent(group, None, common_mode_map) else "NOT_INDEPENDENT"


def consistency_sidecar(common_mode_map: dict[str, str]) -> dict[str, str]:
    """Sidecar dict so the non-frozen flag can travel beside the ICD-2 records."""

    return {group: cross_sensor_consistency(group, common_mode_map) for group in GROUPS}


__all__ = ["consistency_sidecar", "cross_sensor_consistency", "is_independent"]
