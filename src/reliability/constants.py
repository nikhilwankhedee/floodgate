"""Frozen reliability constants and station-group mapping (ADR-0014).

These are engineering assumptions, not calibrated estimates. Any change requires
a new ADR and a re-run of the affected acceptance tests.
"""

from __future__ import annotations

from dataclasses import dataclass

PRIMARY = "PRIMARY"
REDUNDANT = "REDUNDANT"
UPSTREAM = "UPSTREAM"
GROUPS: tuple[str, ...] = (PRIMARY, REDUNDANT, UPSTREAM)

# ADR-0008 evidence stations mapped to the three independence groups.
GROUP_BY_DEVICE: dict[str, str] = {
    "cwc-subarnarekha-rajghat": PRIMARY,
    "cwc-subarnarekha-jamsholaghat": REDUNDANT,
    "cwc-subarnarekha-ghatsila": REDUNDANT,
    "cwc-subarnarekha-jamshedpur": REDUNDANT,
    "cwc-subarnarekha-adityapur": UPSTREAM,
    "cwc-subarnarekha-saraikela": UPSTREAM,
    "cwc-subarnarekha-chandil-dam": UPSTREAM,
    # ADR-0022: synthetic non-degenerate fixture roles.  Kept separate from the
    # real ADR-0008 stations so the real evidence set is unchanged.
    "synth-primary": PRIMARY,
    "synth-redundant-01": REDUNDANT,
    "synth-redundant-02": REDUNDANT,
    "synth-upstream-01": UPSTREAM,
    "synth-upstream-02": UPSTREAM,
    "synth-upstream-03": UPSTREAM,
}


def group_for(device_id: str) -> str:
    """Return the independence group for a device_id.

    Unknown devices default to UPSTREAM: an unrecognised gauge is context, never
    independent evidence of the anchor's state.
    """

    return GROUP_BY_DEVICE.get(device_id, UPSTREAM)


@dataclass(frozen=True)
class ReliabilityConstants:
    """ADR-0014 trust/QC constants."""

    R_0: float = 1.0
    LAMBDA_AGE_PER_HOUR: float = 0.1
    STUCK_PENALTY: float = 0.3
    RESIDUAL_PENALTY: float = 0.5
    CAL_PENALTY: float = 0.5
    R_IMP: float = 0.3
    R_STALE: float = 0.2
    TRUST_MIN: float = 0.5
    STUCK_WINDOW_HOURS: int = 3
    SPIKE_K: float = 4.0
    DRIFT_WINDOW_HOURS: int = 24
    DRIFT_THRESHOLD: float = 0.2
    STALE_HOURS: float = 3.0
    DELAY_HOURS: float = 2.0
    COMMONMODE_WINDOW_HOURS: int = 3
    COMMONMODE_CONFIRM_HOURS: int = 2


DEFAULT_CONSTANTS = ReliabilityConstants()

__all__ = [
    "DEFAULT_CONSTANTS",
    "GROUPS",
    "GROUP_BY_DEVICE",
    "PRIMARY",
    "REDUNDANT",
    "ReliabilityConstants",
    "UPSTREAM",
    "group_for",
]
