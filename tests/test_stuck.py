"""T-STUCK-01: one sensor frozen during a real rise.

VERIFICATION.md: pass = trust <= r_stale/r_imp cap; fusion continues with
independent evidence; no high-confidence alert based solely on the stuck sensor.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)

ANCHOR = "cwc-subarnarekha-rajghat"
WITNESS = "cwc-subarnarekha-jamsholaghat"
FROZEN = "cwc-subarnarekha-ghatsila"


def _series() -> list[dict[str, object]]:
    """12 hours. The frozen sensor holds its hour-5 value and is re-delivered
    with its event_time pinned to hour 5 while arrival_time keeps advancing.
    """

    observations: list[dict[str, object]] = []
    seq: dict[str, int] = {}

    def add(device: str, gateway: str, value: float, event_hour: int, arrival_hour: int) -> None:
        seq[device] = seq.get(device, 0) + 1
        observations.append(
            {
                "seq_id": seq[device],
                "device_id": device,
                "gateway_id": gateway,
                "value": value,
                "event_time": START + timedelta(hours=event_hour),
                "arrival_time": START + timedelta(hours=arrival_hour),
            }
        )

    for hour in range(12):
        add(ANCHOR, "gw-primary-01", 5.0 + 0.15 * hour, hour, hour)
        add(WITNESS, "gw-jamsholaghat-01", 5.0 + 0.15 * hour, hour, hour)
        if hour <= 5:
            add(FROZEN, "gw-ghatsila-01", 5.0 + 0.15 * hour, hour, hour)
        else:
            add(FROZEN, "gw-ghatsila-01", 5.0 + 0.15 * 5, 5, hour)
    return observations


def test_stuck_sensor_trust_capped_and_unavailable() -> None:
    from src.reliability.constants import DEFAULT_CONSTANTS
    from src.reliability.service import evaluate

    observations = _series()
    records, _independence_map, _common_mode_map = evaluate(observations)

    frozen = [
        (record, observation)
        for record, observation in zip(records, observations)
        if observation["device_id"] == FROZEN
    ]
    last_record, last_observation = frozen[-1]
    assert last_observation["arrival_time"] == START + timedelta(hours=11)

    assert last_record.trust <= DEFAULT_CONSTANTS.R_STALE
    assert last_record.trust_terms.stuck is True
    assert last_record.stale is True
    assert (not last_record.availability_mask) or (
        last_record.trust < DEFAULT_CONSTANTS.TRUST_MIN
    )

    # The rising sensors keep working: the layer does not lose independent
    # evidence just because one sensor froze.
    healthy = [
        record
        for record, observation in zip(records, observations)
        if observation["device_id"] != FROZEN
    ]
    assert any(
        record.trust >= DEFAULT_CONSTANTS.TRUST_MIN and record.availability_mask
        for record in healthy
    )


def test_no_high_confidence_alert_built_solely_from_stuck_sensor() -> None:
    from src.contracts import ESSTerms, ForecastRecord
    from src.decision.arm2 import decide
    from src.ess.score import compute_ess
    from src.reliability.service import evaluate

    # Only the anchor is present; it is held-last (arrival advances, event_time
    # pinned to hour 5) and therefore both stuck and stale by hour 11.
    observations: list[dict[str, object]] = []
    for hour in range(12):
        observations.append(
            {
                "seq_id": hour + 1,
                "device_id": ANCHOR,
                "gateway_id": "gw-primary-01",
                "value": 5.0 + 0.15 * min(hour, 5),
                "event_time": START + timedelta(hours=min(hour, 5)),
                "arrival_time": START + timedelta(hours=hour),
            }
        )

    records, independence_map, _common_mode_map = evaluate(observations)
    last = records[-1]
    assert last.trust_terms.stuck is True
    assert last.stale is True

    ess, terms = compute_ess(
        {ANCHOR: last},
        independence_map,
        1.0,
        {ANCHOR: "PRIMARY"},
    )

    forecast = ForecastRecord(
        issue_time=START + timedelta(hours=11),
        target_node=ANCHOR,
        horizon_steps=1,
        y_hat=8.0,
        upper_bound_U=9.0,
        alpha=0.1,
        calibration_regime="NORMAL",
        ess=ess,
        ess_terms=ESSTerms(
            coverage=terms["coverage"],
            freshness=terms["freshness"],
            health=terms["health"],
            independence=terms["independence"],
        ),
        evidence_state="INSUFFICIENT",
        model_id="plain-gru",
        model_version="p2",
    )

    alert = decide(
        forecast,
        (ess, terms),
        {ANCHOR: last},
        independence_map,
        {"c_FN": 100, "c_FP": 10, "c_A": 1},
        {ANCHOR: 9.45},
    )
    assert alert.action == "ABSTAIN"
    assert alert.action != "NO_WARNING"
