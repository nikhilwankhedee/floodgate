"""Reliability layer entry point (ICD-2).

``evaluate`` turns raw observations into frozen ``ReliabilityRecord`` rows plus
the independence map and the common-mode map. It imports the contract and never
redefines it. No fusion, no ESS, no decision policy.
"""

from __future__ import annotations

from typing import Any, Iterable

from src.contracts import ReliabilityRecord, TrustTerms
from src.reliability.commonmode import detect_common_mode
from src.reliability.constants import (
    DEFAULT_CONSTANTS,
    GROUPS,
    ReliabilityConstants,
)
from src.reliability.qc import qc_series
from src.reliability.trust import compute_trust


def evaluate(
    observations: Iterable[dict[str, Any]],
    constants: ReliabilityConstants | None = None,
    now: Any | None = None,
) -> tuple[list[ReliabilityRecord], dict[str, bool], dict[str, str]]:
    """Return ``(records, independence_map, common_mode_map)``.

    Records are aligned 1:1 with the input observations, in input order. The
    common-mode map is keyed by PRIMARY/REDUNDANT/UPSTREAM.
    """

    settings = constants or DEFAULT_CONSTANTS
    observation_list = list(observations)
    rows = qc_series(observation_list, constants=settings, now=now)
    common_mode_map = detect_common_mode(rows, constants=settings)

    records: list[ReliabilityRecord] = []
    for observation, row in zip(observation_list, rows):
        trust, terms = compute_trust(row, constants=settings)
        availability = bool(
            row["range_ok"] and not row["stale"] and not row["stuck"]
        )
        records.append(
            ReliabilityRecord(
                seq_id=int(observation["seq_id"]),
                trust=trust,
                trust_terms=TrustTerms(**terms),
                availability_mask=availability,
                age_seconds_monotonic=max(0.0, float(row["age_hours"]) * 3600.0),
                imputed=bool(row["imputed"]),
                stale=bool(row["stale"]),
                common_mode_state=common_mode_map.get(str(row["group"]), "CLEAR"),
            )
        )

    independence_map = {
        group: common_mode_map.get(group, "CLEAR") == "CLEAR" for group in GROUPS
    }
    return records, independence_map, common_mode_map


__all__ = ["evaluate"]
