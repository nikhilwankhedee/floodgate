"""Small rolling split-conformal calibrator (ADR-0013).

The calibrator stores one-sided absolute residuals ``|y - y_hat|`` per stage
regime and returns the ``1 - alpha`` conformal radius.  A regime with fewer than
``N_MIN_RESIDUALS`` residuals is explicitly ``UNDERSAMPLED`` and returns no upper
bound; it never fabricates a radius from too few events.

No MAPIE, no cloud, no model.  Standard library + NumPy only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable

N_MIN_RESIDUALS = 6  # ADR-0002 C-6: declared minimum event count N = 6
REGIMES = ("LOW", "NORMAL", "HIGH")

# Fixed, documented regime bins.  They are stage levels, not learned clusters.
LOW_BELOW_M = 7.0
HIGH_AT_OR_ABOVE_M = 9.45


def regime_for(stage: float | None) -> str:
    if stage is None:
        return "HIGH"
    if stage < LOW_BELOW_M:
        return "LOW"
    if stage < HIGH_AT_OR_ABOVE_M:
        return "NORMAL"
    return "HIGH"


def conformal_quantile(residuals: Iterable[float], alpha: float) -> float | None:
    """Finite-sample split-conformal quantile, or ``None`` if too few samples."""

    values = sorted(float(value) for value in residuals)
    n = len(values)
    if n < N_MIN_RESIDUALS:
        return None
    rank = math.ceil((n + 1) * (1.0 - alpha))
    index = min(max(rank - 1, 0), n - 1)
    return values[index]


@dataclass
class ConformalCalibrator:
    alpha: float = 0.10
    residuals: dict[str, list[float]] = field(
        default_factory=lambda: {regime: [] for regime in REGIMES}
    )

    def fit(self, observations: Iterable[tuple[float | None, float, float]]) -> None:
        """Fit from ``(stage, y, y_hat)`` triples."""

        for stage, y_true, y_hat in observations:
            self.add(stage, y_true, y_hat)

    def add(self, stage: float | None, y_true: float, y_hat: float) -> None:
        self.residuals[regime_for(stage)].append(abs(float(y_true) - float(y_hat)))

    def radius(self, stage: float | None, alpha: float | None = None) -> float | None:
        return conformal_quantile(
            self.residuals[regime_for(stage)], self.alpha if alpha is None else alpha
        )

    def upper_bound(
        self, stage: float | None, y_hat: float, alpha: float | None = None
    ) -> float | None:
        radius = self.radius(stage, alpha)
        return None if radius is None else float(y_hat) + radius

    def regime_summary(self) -> dict[str, dict[str, object]]:
        summary: dict[str, dict[str, object]] = {}
        for regime in REGIMES:
            values = sorted(self.residuals[regime])
            n = len(values)
            summary[regime] = {
                "count": n,
                "undersampled": n < N_MIN_RESIDUALS,
                "radius": conformal_quantile(values, self.alpha),
                "p90_empirical": values[min(n - 1, int(0.9 * n))] if n else None,
            }
        return summary

    def as_dict(self) -> dict[str, object]:
        return {
            "alpha": self.alpha,
            "n_min": N_MIN_RESIDUALS,
            "bins": {"low_below_m": LOW_BELOW_M, "high_at_or_above_m": HIGH_AT_OR_ABOVE_M},
            "regimes": self.regime_summary(),
            "residuals": {regime: list(values) for regime, values in self.residuals.items()},
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> "ConformalCalibrator":
        calibrator = cls(alpha=float(payload.get("alpha", 0.10)))
        residuals = payload.get("residuals", {})
        for regime in REGIMES:
            calibrator.residuals[regime] = [
                float(value) for value in residuals.get(regime, [])  # type: ignore[union-attr]
            ]
        return calibrator


@dataclass
class RollingConformal:
    """Streaming variant: keep the most recent ``maxlen`` residuals per regime."""

    alpha: float = 0.10
    maxlen: int = 240
    residuals: dict[str, list[float]] = field(
        default_factory=lambda: {regime: [] for regime in REGIMES}
    )

    def add(self, stage: float | None, residual: float) -> None:
        bucket = self.residuals[regime_for(stage)]
        bucket.append(abs(float(residual)))
        if len(bucket) > self.maxlen:
            del bucket[0 : len(bucket) - self.maxlen]

    def radius(self, stage: float | None, alpha: float | None = None) -> float | None:
        return conformal_quantile(
            self.residuals[regime_for(stage)], self.alpha if alpha is None else alpha
        )

    def upper_bound(
        self, stage: float | None, y_hat: float, alpha: float | None = None
    ) -> float | None:
        radius = self.radius(stage, alpha)
        return None if radius is None else float(y_hat) + radius


__all__ = [
    "ConformalCalibrator",
    "HIGH_AT_OR_ABOVE_M",
    "LOW_BELOW_M",
    "N_MIN_RESIDUALS",
    "REGIMES",
    "RollingConformal",
    "conformal_quantile",
    "regime_for",
]
