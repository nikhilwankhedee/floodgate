"""Transparent multiplicative trust score (ADR-0014).

``trust`` is a heuristic weight in [0, 1], not a probability. Every factor is
reported in ``trust_terms`` so a run can be audited. Hard caps are applied last:
imputed -> ``R_IMP``, stale -> ``R_STALE``.
"""

from __future__ import annotations

import math
from typing import Any

from src.reliability.constants import DEFAULT_CONSTANTS, ReliabilityConstants


def compute_trust(
    row: dict[str, Any], constants: ReliabilityConstants | None = None
) -> tuple[float, dict[str, Any]]:
    """Return ``(trust, trust_terms)`` for one QC row."""

    settings = constants or DEFAULT_CONSTANTS
    age_hours = max(0.0, float(row.get("age_hours", 0.0)))
    freshness = math.exp(-settings.LAMBDA_AGE_PER_HOUR * age_hours)

    raw = settings.R_0 * freshness
    if not row["range_ok"]:
        raw = 0.0
    if row["stuck"]:
        raw *= settings.STUCK_PENALTY
    if not row.get("residual_ok", True):
        raw *= settings.RESIDUAL_PENALTY
    if not row.get("calibration_ok", True):
        raw *= settings.CAL_PENALTY
    trust = min(max(raw, 0.0), 1.0)

    if row.get("imputed", False):
        trust = min(trust, settings.R_IMP)
    if row.get("stale", False):
        trust = min(trust, settings.R_STALE)

    terms = {
        "freshness": min(max(freshness, 0.0), 1.0),
        "range_ok": bool(row["range_ok"]),
        "stuck": bool(row["stuck"]),
        "residual_ok": bool(row.get("residual_ok", True)),
        "calibration_ok": bool(row.get("calibration_ok", True)),
    }
    return trust, terms


__all__ = ["compute_trust"]
