"""S5 reliability unit tests: caps, hard switch, range boundary, freshness."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
START = datetime(2024, 9, 17, 0, 0, tzinfo=IST)

ANCHOR = "cwc-subarnarekha-rajghat"


def _row(
    *,
    value: float = 6.0,
    age_hours: float = 0.0,
    stale: bool = False,
    imputed: bool = False,
    stuck: bool = False,
    residual_ok: bool = True,
    calibration_ok: bool = True,
) -> dict[str, object]:
    from src.reliability.qc import range_ok

    return {
        "value": value,
        "range_ok": range_ok(value),
        "stuck": stuck,
        "spike": False,
        "drift": False,
        "stale": stale,
        "age_hours": age_hours,
        "imputed": imputed,
        "residual_ok": residual_ok,
        "calibration_ok": calibration_ok,
    }


def _qc_one(value: float | None) -> dict[str, object]:
    from src.reliability.qc import qc_series

    return qc_series(
        [
            {
                "seq_id": 1,
                "device_id": ANCHOR,
                "gateway_id": "gw-primary-01",
                "value": value,
                "event_time": START,
                "arrival_time": START,
            }
        ]
    )[0]


def test_imputed_cap() -> None:
    from src.reliability.constants import DEFAULT_CONSTANTS
    from src.reliability.trust import compute_trust

    trust, _terms = compute_trust(_row(imputed=True))
    assert trust <= DEFAULT_CONSTANTS.R_IMP


def test_stale_cap() -> None:
    from src.reliability.constants import DEFAULT_CONSTANTS
    from src.reliability.trust import compute_trust

    trust, _terms = compute_trust(_row(stale=True))
    assert trust <= DEFAULT_CONSTANTS.R_STALE


def test_commonmode_hard_switch_confirmed() -> None:
    from src.reliability.independence import is_independent

    assert is_independent("REDUNDANT", START, {"REDUNDANT": "CONFIRMED"}) is False


def test_commonmode_hard_switch_suspect() -> None:
    from src.reliability.independence import is_independent

    assert is_independent("REDUNDANT", START, {"REDUNDANT": "SUSPECT"}) is False


def test_commonmode_clear_returns_true() -> None:
    from src.reliability.independence import is_independent

    assert is_independent("REDUNDANT", START, {"REDUNDANT": "CLEAR"}) is True


def test_range_violation_zeroes_trust() -> None:
    from src.reliability.trust import compute_trust

    row = _qc_one(0.0)
    assert row["range_ok"] is False
    trust, _terms = compute_trust(row)
    assert trust == 0.0


def test_range_violation_negative_zeroes_trust() -> None:
    from src.reliability.trust import compute_trust

    row = _qc_one(-10.01)
    assert row["range_ok"] is False
    trust, _terms = compute_trust(row)
    assert trust == 0.0


def test_negative_boundary_survives() -> None:
    from src.reliability.trust import compute_trust

    row = _qc_one(-10.0)
    assert row["range_ok"] is True
    trust, _terms = compute_trust(row)
    assert trust > 0.0


def test_freshness_monotone() -> None:
    from src.reliability.trust import compute_trust

    # stale is held False to isolate the freshness factor; the stale cap is
    # covered separately by test_stale_cap.
    at_one, _ = compute_trust(_row(age_hours=1.0, stale=False))
    at_five, _ = compute_trust(_row(age_hours=5.0, stale=False))
    at_ten, _ = compute_trust(_row(age_hours=10.0, stale=False))
    assert at_one > at_five > at_ten
