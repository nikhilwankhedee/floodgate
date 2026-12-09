"""S7 cost-sensitive threshold and hysteresis tests."""

from __future__ import annotations

import pytest

MATRICES = [
    {"c_FN": 100, "c_FP": 10, "c_A": 1},
    {"c_FN": 10, "c_FP": 1, "c_A": 1},
    {"c_FN": 1000, "c_FP": 10, "c_A": 1},
]


def test_cost_threshold_formula() -> None:
    from src.decision.cost import threshold

    assert threshold({"c_FN": 100, "c_FP": 10, "c_A": 1}) == pytest.approx(0.1)


def test_cost_sensitivity_three_matrices() -> None:
    from src.decision.cost import sensitivity_sweep

    sweep = sensitivity_sweep(MATRICES)
    assert [row["p_star"] for row in sweep] == [
        pytest.approx(11 / 110),
        pytest.approx(2 / 11),
        pytest.approx(11 / 1010),
    ]


def test_hysteresis_default_off() -> None:
    from src.decision.hysteresis import HYSTERESIS_ENABLED, Hysteresis

    assert HYSTERESIS_ENABLED is False
    state = Hysteresis()
    assert state.update(True) is True
    assert state.update(True) is True
    assert state.update(False) is False


def test_hysteresis_optional_on() -> None:
    from src.decision.hysteresis import Hysteresis

    state = Hysteresis(enabled=True)
    assert state.update(True) is False
    assert state.update(True) is True
    assert state.update(False) is True
    assert state.update(False) is False
