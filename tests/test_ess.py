"""S7 ESS tests: coverage x freshness x health x independence, consistency gate."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.contracts import ReliabilityRecord, TrustTerms

IST = timezone(timedelta(hours=5, minutes=30))
START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)

ANCHOR = "cwc-subarnarekha-rajghat"
WITNESS = "cwc-subarnarekha-jamsholaghat"
SECOND = "cwc-subarnarekha-ghatsila"
ROLE_MAP = {ANCHOR: "PRIMARY", WITNESS: "REDUNDANT", SECOND: "REDUNDANT"}
INDEPENDENT = {"PRIMARY": True, "REDUNDANT": True, "UPSTREAM": True}


def _record(
    seq_id: int,
    *,
    trust: float = 1.0,
    mask: bool = True,
    freshness: float = 1.0,
    stuck: bool = False,
    residual_ok: bool = True,
    calibration_ok: bool = True,
    common_mode_state: str = "CLEAR",
) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=seq_id,
        trust=trust,
        trust_terms=TrustTerms(
            freshness=freshness,
            range_ok=True,
            stuck=stuck,
            residual_ok=residual_ok,
            calibration_ok=calibration_ok,
        ),
        availability_mask=mask,
        age_seconds_monotonic=0.0,
        imputed=False,
        stale=False,
        common_mode_state=common_mode_state,
    )


def _perfect() -> dict[str, ReliabilityRecord]:
    return {
        ANCHOR: _record(1),
        WITNESS: _record(2),
        SECOND: _record(3),
    }


def test_ess_perfect_evidence_returns_one() -> None:
    from src.ess.score import compute_ess

    ess, terms = compute_ess(_perfect(), INDEPENDENT, 1.0, ROLE_MAP)
    assert ess == 1.0
    assert terms["coverage"] == 1.0
    assert terms["freshness"] == 1.0
    assert terms["health"] == 1.0
    assert terms["independence"] == 1.0
    assert terms["consistency"] == 1.0


def test_ess_zero_coverage_returns_zero() -> None:
    from src.ess.score import compute_ess

    records = {
        ANCHOR: _record(1, mask=False),
        WITNESS: _record(2, mask=False),
        SECOND: _record(3, mask=False),
    }
    ess, terms = compute_ess(records, INDEPENDENT, 1.0, ROLE_MAP)
    assert ess == 0.0
    assert terms["coverage"] == 0.0


def test_ess_common_mode_collapses_independence() -> None:
    from src.ess.score import compute_ess

    # Correlated gateway loss: both redundant witnesses unavailable and their
    # group confirmed common-mode.
    records = {
        ANCHOR: _record(1),
        WITNESS: _record(2, mask=False, common_mode_state="CONFIRMED"),
        SECOND: _record(3, mask=False, common_mode_state="CONFIRMED"),
    }
    independence = {"PRIMARY": True, "REDUNDANT": False, "UPSTREAM": True}
    ess, terms = compute_ess(records, independence, 1.0, ROLE_MAP)
    assert ess < 0.5
    assert terms["independence"] < 1.0


def test_ess_consistency_gate_collapses_on_disagreement() -> None:
    from src.ess.consistency import cross_sensor_consistency
    from src.ess.score import compute_ess

    anchor_base = 10.0
    witness_base = 30.0
    stage_history = {
        ANCHOR: [anchor_base] * 6 + [anchor_base - 0.01 * 9.45 * 6],
        WITNESS: [witness_base] * 6 + [witness_base + 0.01 * 48.32 * 6],
    }
    consistency = cross_sensor_consistency(
        _perfect(), stage_history, ROLE_MAP, window_hours=6, tolerance=0.005
    )
    assert consistency == 0.0

    ess, terms = compute_ess(_perfect(), INDEPENDENT, consistency, ROLE_MAP)
    assert ess == 0.0
    assert terms["consistency"] == 0.0


def test_ess_consistency_clear_when_agreeing() -> None:
    from src.ess.consistency import cross_sensor_consistency
    from src.ess.score import compute_ess

    anchor_base = 10.0
    witness_base = 30.0
    stage_history = {
        ANCHOR: [anchor_base] * 6 + [anchor_base + 0.01 * 9.45 * 6],
        WITNESS: [witness_base] * 6 + [witness_base + 0.01 * 48.32 * 6],
    }
    consistency = cross_sensor_consistency(
        _perfect(), stage_history, ROLE_MAP, window_hours=6, tolerance=0.005
    )
    assert consistency == 1.0
    ess, _terms = compute_ess(_perfect(), INDEPENDENT, consistency, ROLE_MAP)
    assert ess > 0.0
