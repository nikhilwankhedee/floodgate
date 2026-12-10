"""Cross-sensor consistency gate (ADR-0016).

S5 detects stuck/common-mode/range faults. It does not detect a healthy-looking
anchor moving the wrong way while a healthy-looking witness moves the right way.
This module compares normalized rates of change over CONSISTENCY_WINDOW_HOURS and
returns 0.0 on disagreement. The ESS layer treats 0.0 as a hard gate.
"""

from __future__ import annotations

from typing import Mapping, Sequence

from src.contracts import ReliabilityRecord
from src.ess.constants import CONSISTENCY_TOLERANCE, CONSISTENCY_WINDOW_HOURS
from src.reliability.constants import DEFAULT_CONSTANTS

# Warning-level stage thresholds used to normalize metres per hour into a
# comparable fraction of each station's own alert band. Anchor 9.45 m is
# ADR-0002 C-5; Jamsholaghat 48.32 m is ADR-0009. Unknown stations fall back to
# the anchor band, which is conservative for witnesses.
STATION_THRESHOLDS: dict[str, float] = {
    "cwc-subarnarekha-rajghat": 9.45,
    "cwc-subarnarekha-jamsholaghat": 48.32,
    # ADR-0022: the synthetic fixture is a single-band catchment; every station
    # shares the 9.45 m threshold so normalized rates are directly comparable.
    "synth-primary": 9.45,
    "synth-redundant-01": 9.45,
    "synth-redundant-02": 9.45,
    "synth-upstream-01": 9.45,
    "synth-upstream-02": 9.45,
    "synth-upstream-03": 9.45,
}
DEFAULT_THRESHOLD = 9.45


def get_threshold(
    device_id: str, thresholds: Mapping[str, float] | None = None
) -> float | None:
    """Return the station warning band, or ``None`` when it is unknown.

    Unknown stations must not be normalized by another station's band: Ghatsila
    has 1.0% hero-window coverage and no ADR-0009 threshold, so it cannot be a
    full consistency witness.
    """

    bands = STATION_THRESHOLDS if thresholds is None else thresholds
    if device_id not in bands:
        return None
    value = float(bands[device_id])
    return value if value > 0.0 else None


def _normalized_rate(
    series: Sequence[float | None], window_hours: int, threshold: float
) -> float | None:
    if window_hours <= 0 or len(series) < window_hours + 1:
        return None
    latest = series[-1]
    earlier = series[-1 - window_hours]
    if latest is None or earlier is None:
        return None
    return (float(latest) - float(earlier)) / threshold / float(window_hours)


def cross_sensor_consistency(
    reliability_records: Mapping[str, ReliabilityRecord],
    stage_history: Mapping[str, Sequence[float | None]],
    group_map: Mapping[str, str],
    window_hours: int = CONSISTENCY_WINDOW_HOURS,
    tolerance: float = CONSISTENCY_TOLERANCE,
    thresholds: Mapping[str, float] | None = None,
) -> float:
    """Return 0.0 if the anchor falls while a fresh independent witness rises.

    Only pairs with a fresh (available, trust >= TRUST_MIN, common-mode CLEAR)
    witness are compared. No comparable pair means consistency cannot be
    contradicted, so it returns 1.0.
    """

    bands = thresholds if thresholds is not None else STATION_THRESHOLDS
    anchors = [
        device
        for device, group in group_map.items()
        if group == "PRIMARY" and device in reliability_records
    ]
    if not anchors:
        return 1.0

    for anchor in anchors:
        anchor_series = stage_history.get(anchor)
        if anchor_series is None:
            continue
        anchor_threshold = get_threshold(anchor, bands)
        if anchor_threshold is None:
            continue
        anchor_rate = _normalized_rate(anchor_series, window_hours, anchor_threshold)
        if anchor_rate is None:
            continue
        for witness, group in group_map.items():
            if group == "PRIMARY":
                continue
            record = reliability_records.get(witness)
            if record is None or not record.availability_mask:
                continue
            if record.trust < DEFAULT_CONSTANTS.TRUST_MIN:
                continue
            if record.common_mode_state != "CLEAR":
                continue
            witness_series = stage_history.get(witness)
            if witness_series is None:
                continue
            witness_threshold = get_threshold(witness, bands)
            if witness_threshold is None:
                continue
            witness_rate = _normalized_rate(
                witness_series, window_hours, witness_threshold
            )
            if witness_rate is None:
                continue
            if anchor_rate - witness_rate < -tolerance:
                return 0.0
    return 1.0


__all__ = [
    "DEFAULT_THRESHOLD",
    "STATION_THRESHOLDS",
    "cross_sensor_consistency",
    "get_threshold",
]
