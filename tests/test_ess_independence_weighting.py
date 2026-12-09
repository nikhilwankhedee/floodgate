"""S8 A.3: independence weighting on the compound_002 shape.

PRIMARY is fresh and healthy; REDUNDANT and UPSTREAM are entirely unavailable.
The frozen current weighting is the unweighted mean of the three group flags.
This test records whether that still keeps ESS below ESS_MIN so Arm 2 abstains.
"""

from __future__ import annotations

from src.contracts import ReliabilityRecord, TrustTerms
from src.ess.constants import ESS_MIN

ANCHOR = "cwc-subarnarekha-rajghat"
REDUNDANT = "cwc-subarnarekha-jamsholaghat"
UPSTREAM = "cwc-subarnarekha-adityapur"

ROLE_MAP = {
    ANCHOR: "PRIMARY",
    REDUNDANT: "REDUNDANT",
    UPSTREAM: "UPSTREAM",
}


def _record(seq_id: int, *, available: bool) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=seq_id,
        trust=1.0 if available else 0.0,
        trust_terms=TrustTerms(
            freshness=1.0 if available else 0.0,
            range_ok=True,
            stuck=False,
            residual_ok=True,
            calibration_ok=True,
        ),
        availability_mask=available,
        age_seconds_monotonic=0.0,
        imputed=False,
        stale=False,
        common_mode_state="CLEAR",
    )


def test_primary_only_evidence_is_below_ess_min() -> None:
    from src.ess.score import compute_ess

    records = {
        ANCHOR: _record(1, available=True),
        REDUNDANT: _record(2, available=False),
        UPSTREAM: _record(3, available=False),
    }
    independence = {"PRIMARY": True, "REDUNDANT": False, "UPSTREAM": False}

    ess, terms = compute_ess(records, independence, 1.0, ROLE_MAP)

    print(f"ESS={ess!r} ESS_MIN={ESS_MIN!r} terms={terms!r}")
    assert ess < ESS_MIN
    assert terms["independence"] < 1.0
