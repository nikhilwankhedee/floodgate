"""ADR-0023: continuous-probability decision variant (USE_UPPER_BOUND_DECISION)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.contracts import ESSTerms, ForecastRecord, ReliabilityRecord, TrustTerms

ANCHOR = "cwc-subarnarekha-rajghat"
WITNESS = "cwc-subarnarekha-jamsholaghat"
COSTS = {"c_FN": 100, "c_FP": 10, "c_A": 1}
THRESHOLDS = {ANCHOR: 9.45}
ISSUED_AT = datetime(2024, 9, 17, 0, 0, tzinfo=timezone.utc)
ALL_INDEPENDENT = {"PRIMARY": True, "REDUNDANT": True, "UPSTREAM": True}


def _forecast(y_hat: float, upper: float | None, ess: float = 1.0) -> ForecastRecord:
    return ForecastRecord(
        issue_time=ISSUED_AT,
        target_node=ANCHOR,
        horizon_steps=1,
        y_hat=y_hat,
        upper_bound_U=upper,
        alpha=0.1,
        calibration_regime="NORMAL",
        ess=ess,
        ess_terms=ESSTerms(
            coverage=ess, freshness=1.0, health=1.0, independence=1.0
        ),
        evidence_state="SUFFICIENT",
        model_id="plain-gru",
        model_version="p2",
    )


def _record(seq_id: int) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=seq_id,
        trust=1.0,
        trust_terms=TrustTerms(
            freshness=1.0,
            range_ok=True,
            stuck=False,
            residual_ok=True,
            calibration_ok=True,
        ),
        availability_mask=True,
        age_seconds_monotonic=0.0,
        imputed=False,
        stale=False,
        common_mode_state="CLEAR",
    )


def test_flood_probability_is_half_at_threshold() -> None:
    from src.decision.policy import flood_probability

    assert flood_probability(9.45, 9.45, 0.1) == pytest.approx(0.5)
    assert flood_probability(9.45 + 0.1, 9.45, 0.1) > 0.5
    assert flood_probability(9.45 - 0.1, 9.45, 0.1) < 0.5


def test_flood_probability_none_when_upper_bound_missing() -> None:
    from src.decision.policy import flood_probability

    assert flood_probability(None, 9.45, 0.1) is None


def test_arm1_continuous_warns_when_upper_bound_crosses_threshold() -> None:
    from src.decision.arm1 import decide

    forecast = _forecast(9.30, 9.60)
    assert decide(forecast, COSTS, THRESHOLDS).action == "NO_WARNING"
    assert (
        decide(forecast, COSTS, THRESHOLDS, use_upper_bound_decision=True).action
        == "WARNING"
    )


def test_arm2_continuous_warns_when_upper_bound_crosses_threshold() -> None:
    from src.decision.arm2 import decide

    forecast = _forecast(9.30, 9.60)
    records = {ANCHOR: _record(1), WITNESS: _record(2)}
    ess = (1.0, {"coverage": 1.0, "freshness": 1.0, "health": 1.0, "independence": 1.0})
    binary = decide(forecast, ess, records, ALL_INDEPENDENT, COSTS, THRESHOLDS)
    continuous = decide(
        forecast,
        ess,
        records,
        ALL_INDEPENDENT,
        COSTS,
        THRESHOLDS,
        use_upper_bound_decision=True,
    )
    assert binary.action == "NO_WARNING"
    assert continuous.action == "WARNING"


def test_continuous_variant_falls_back_when_upper_bound_missing() -> None:
    from src.decision.arm1 import decide

    forecast = _forecast(9.50, None)
    assert decide(forecast, COSTS, THRESHOLDS).action == "WARNING"
    assert (
        decide(forecast, COSTS, THRESHOLDS, use_upper_bound_decision=True).action
        == "WARNING"
    )
