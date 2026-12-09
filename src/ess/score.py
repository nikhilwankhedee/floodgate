"""Evidence Sufficiency Score (ADR-0015).

ESS = coverage x freshness x health x independence, with cross-sensor
consistency as a HARD GATE. ESS is an operational proxy, NOT a Gramian and not a
probability. It feeds Arm 2's abstain gate only.
"""

from __future__ import annotations

from typing import Mapping

from src.contracts import ReliabilityRecord
from src.ess.coverage import coverage_score
from src.reliability.constants import GROUPS


def _clip(value: float) -> float:
    return min(max(value, 0.0), 1.0)


def compute_ess(
    reliability_records: Mapping[str, ReliabilityRecord],
    independence_map: Mapping[str, bool],
    consistency_value: float,
    role_map: Mapping[str, str],
) -> tuple[float, dict[str, float]]:
    """Return ``(ess, ess_terms)``.

    ``health`` uses the ICD-2 trust terms. Drift is a QC transient that is not
    persisted on ReliabilityRecord (the schema is frozen), so the health penalty
    covers stuck, residual_bad and calibration_bad.
    """

    available = [
        record for record in reliability_records.values() if record.availability_mask
    ]
    coverage = coverage_score(reliability_records, role_map)

    if available:
        freshness = sum(record.trust_terms.freshness for record in available) / len(
            available
        )
        health = sum(
            _clip(
                1.0
                - 0.5
                * (
                    float(record.trust_terms.stuck)
                    + (0.0 if record.trust_terms.residual_ok else 1.0)
                    + (0.0 if record.trust_terms.calibration_ok else 1.0)
                )
            )
            for record in available
        ) / len(available)
    else:
        freshness = 0.0
        health = 0.0

    independence = sum(
        1.0 if independence_map.get(group, True) else 0.0 for group in GROUPS
    ) / len(GROUPS)

    ess_base = coverage * freshness * health * independence
    ess = ess_base if consistency_value > 0.0 else 0.0

    terms = {
        "coverage": _clip(coverage),
        "freshness": _clip(freshness),
        "health": _clip(health),
        "independence": _clip(independence),
        "consistency": _clip(consistency_value),
    }
    return ess, terms


__all__ = ["compute_ess"]
