"""S7 Arm 1 policy: threshold only, no ESS gate, never abstains."""

from __future__ import annotations

from datetime import datetime, timezone

from src.contracts import ESSTerms, ForecastRecord

ANCHOR = "cwc-subarnarekha-rajghat"
COSTS = {"c_FN": 100, "c_FP": 10, "c_A": 1}
THRESHOLDS = {ANCHOR: 9.45}
ISSUED_AT = datetime(2024, 9, 17, 0, 0, tzinfo=timezone.utc)


def _forecast(y_hat: float, ess: float = 1.0) -> ForecastRecord:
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


def test_arm1_warns_on_threshold_exceedance() -> None:
    from src.decision.arm1 import decide

    alert = decide(_forecast(9.5), COSTS, THRESHOLDS)
    assert alert.action == "WARNING"


def test_arm1_silences_below_threshold() -> None:
    from src.decision.arm1 import decide

    alert = decide(_forecast(9.0), COSTS, THRESHOLDS)
    assert alert.action == "NO_WARNING"


def test_arm1_has_no_abstain() -> None:
    from src.decision.arm1 import decide

    for y_hat in (8.0, 9.0, 9.5):
        alert = decide(_forecast(y_hat, ess=0.0), COSTS, THRESHOLDS)
        assert alert.action in {"WARNING", "NO_WARNING"}
        assert alert.action != "ABSTAIN"
