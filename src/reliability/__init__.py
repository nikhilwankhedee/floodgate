"""Reliability layer (P2 S5): QC -> trust -> availability -> common mode.

Implements ICD-2 only. No fusion, no ESS, no decision policy.
"""

from __future__ import annotations

from src.reliability.commonmode import detect_common_mode
from src.reliability.constants import (
    DEFAULT_CONSTANTS,
    GROUPS,
    ReliabilityConstants,
    group_for,
)
from src.reliability.independence import (
    consistency_sidecar,
    cross_sensor_consistency,
    is_independent,
)
from src.reliability.qc import qc_series, range_ok
from src.reliability.service import evaluate
from src.reliability.trust import compute_trust

__all__ = [
    "DEFAULT_CONSTANTS",
    "GROUPS",
    "ReliabilityConstants",
    "compute_trust",
    "consistency_sidecar",
    "cross_sensor_consistency",
    "detect_common_mode",
    "evaluate",
    "group_for",
    "is_independent",
    "qc_series",
    "range_ok",
]
