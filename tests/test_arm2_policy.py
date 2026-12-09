"""S7 Arm 2 policy: ESS gate, abstain, and the asymmetric rule."""

from __future__ import annotations

from datetime import datetime, timezone

from src.contracts import ESSTerms, ForecastRecord, ReliabilityRecord, TrustTerms

ANCHOR = "cwc-subarnarekha-rajghat"
WITNESS = "cwc-subarnarekha-jamsholaghat"
COSTS = {"c_FN": 100, "c_FP": 10, "c_A": 1}
THRESHOLDS = {ANCHOR: 9.45}
ISSUED_AT = datetime(2024, 9, 17, 0, 0, tzinfo=timezone.utc)
ALL_INDEPENDENT = {"PRIMARY": True, "REDUNDANT": True, "UPSTREAM": True}


def _forecast(y_hat: float, ess: float) -> ForecastRecord:
    return ForecastRecord(
        issue_time=ISSUED_AT,
        target_node=ANCHOR,
        horizon_steps=1,
        y_hat=y_hat,
        upper_bound_U=y_hat + 1.0,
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


def _record(
    seq_id: int,
    *,
    trust: float = 1.0,
    mask: bool = True,
    stale: bool = False,
    stuck: bool = False,
) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=seq_id,
        trust=trust,
        trust_terms=TrustTerms(
            freshness=1.0,
            range_ok=True,
            stuck=stuck,
            residual_ok=True,
            calibration_ok=True,
        ),
        availability_mask=mask,
        age_seconds_monotonic=0.0,
        imputed=False,
        stale=stale,
        common_mode_state="CLEAR",
    )


def _ess(value: float) -> tuple[float, dict[str, float]]:
    return (
        value,
        {
            "coverage": value,
            "freshness": 1.0,
            "health": 1.0,
            "independence": 1.0,
            "consistency": 1.0,
        },
    )


def _decide(y_hat, ess, records, independence=None):
    from src.decision.arm2 import decide

    return decide(
        _forecast(y_hat, ess),
        _ess(ess),
        records,
        independence or ALL_INDEPENDENT,
        COSTS,
        THRESHOLDS,
    )


def test_arm2_warns_when_evidence_sufficient() -> None:
    alert = _decide(9.5, 1.0, {ANCHOR: _record(1)})
    assert alert.action == "WARNING"


def test_arm2_silences_only_when_independent_anchor_present() -> None:
    alert = _decide(
        9.0,
        1.0,
        {ANCHOR: _record(1), WITNESS: _record(2)},
    )
    assert alert.action == "NO_WARNING"


def test_arm2_abstains_when_no_independent_anchor() -> None:
    alert = _decide(9.0, 0.3, {ANCHOR: _record(1)})
    assert alert.action == "ABSTAIN"
    assert alert.action != "NO_WARNING"


def test_arm2_asymmetric_warn_rule() -> None:
    # Primary alone is fresh and healthy, ESS is below ESS_MIN: WARN is still
    # permitted because action does not require redundant evidence.
    alert = _decide(9.5, 0.45, {ANCHOR: _record(1)})
    assert alert.action == "WARNING"


def test_arm2_never_high_confidence_no_warning_from_stuck_sensor_alone() -> None:
    anchor = _record(1, trust=0.16, mask=False, stale=True, stuck=True)
    alert = _decide(9.0, 0.0, {ANCHOR: anchor})
    assert alert.action == "ABSTAIN"
