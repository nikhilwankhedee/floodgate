"""S6: rolling split-conformal calibrator.

Pins the honest behaviour: a regime below N_MIN_RESIDUALS is UNDERSAMPLED and
returns no upper bound, the radius is the finite-sample 1-alpha quantile, and
each regime is calibrated from its own residuals only.
"""

from __future__ import annotations

import math

from src.calibration.conformal import (
    N_MIN_RESIDUALS,
    ConformalCalibrator,
    conformal_quantile,
)


def test_fewer_than_minimum_residuals_is_undersampled():
    calibrator = ConformalCalibrator(alpha=0.1)
    for residual in (0.1, 0.2, 0.3, 0.4, 0.5):
        calibrator.add(8.0, y_true=8.0 + residual, y_hat=8.0)

    assert N_MIN_RESIDUALS == 6
    assert calibrator.radius(8.0) is None
    assert calibrator.upper_bound(8.0, y_hat=8.0) is None
    summary = calibrator.regime_summary()["NORMAL"]
    assert summary["undersampled"] is True
    assert summary["radius"] is None


def test_radius_is_finite_sample_quantile():
    residuals = [0.05 * rank for rank in range(1, 11)]  # 10 sorted residuals
    calibrator = ConformalCalibrator(alpha=0.1)
    for residual in residuals:
        calibrator.add(8.0, y_true=8.0 + residual, y_hat=8.0)

    # ceil((n + 1) * (1 - alpha)) = ceil(9.9) = 10 -> the conservative maximum.
    rank = math.ceil((len(residuals) + 1) * (1.0 - 0.1))
    expected = sorted(residuals)[rank - 1]

    assert calibrator.radius(8.0) == expected
    assert calibrator.radius(8.0) == max(residuals)
    assert calibrator.upper_bound(8.0, y_hat=8.0) == 8.0 + expected
    assert conformal_quantile(residuals, 0.1) == expected


def test_regimes_are_calibrated_independently():
    calibrator = ConformalCalibrator(alpha=0.1)
    # Exact binary fractions so equality checks do not depend on rounding.
    low = [rank / 64 for rank in range(1, 7)]
    normal = [rank / 8 for rank in range(1, 7)]
    high = [float(rank) for rank in range(1, 7)]

    for residual in low:
        calibrator.add(5.0, y_true=5.0 + residual, y_hat=5.0)
    for residual in normal:
        calibrator.add(8.0, y_true=8.0 + residual, y_hat=8.0)
    for residual in high:
        calibrator.add(10.0, y_true=10.0 + residual, y_hat=10.0)

    assert calibrator.radius(5.0) == max(low)
    assert calibrator.radius(8.0) == max(normal)
    assert calibrator.radius(10.0) == max(high)

    # Adding to one regime must not move another regime's radius.
    before = calibrator.radius(10.0)
    calibrator.add(5.0, y_true=5.0 + 99.0, y_hat=5.0)
    assert calibrator.radius(10.0) == before
    assert calibrator.radius(5.0) == 99.0
