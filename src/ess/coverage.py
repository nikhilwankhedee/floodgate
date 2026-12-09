"""Risk-weighted evidence coverage.

The anchor counts more than a redundant witness, and a witness more than an
upstream driver (ADR-0008 roles). Coverage is the trust-weighted fraction of the
configured role weight that is actually available.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from src.contracts import ReliabilityRecord
from src.ess.constants import ROLE_WEIGHTS


def coverage_score(
    reliability_records: Mapping[str, ReliabilityRecord],
    role_map: Mapping[str, str],
) -> float:
    denominator = sum(ROLE_WEIGHTS.get(role, 0.0) for role in role_map.values())
    if denominator <= 0.0:
        return 0.0
    numerator = 0.0
    for device_id, role in role_map.items():
        record = reliability_records.get(device_id)
        if record is None or not record.availability_mask:
            continue
        numerator += ROLE_WEIGHTS.get(role, 0.0) * record.trust
    return min(max(numerator / denominator, 0.0), 1.0)


__all__ = ["coverage_score"]
