"""Decision cost matrix and cost-sensitive probability threshold (ADR-0017).

The threshold form is the textbook Bayes rule for a two-action problem with a
third abstain cost:

    p* = (c_FP + c_A) / (c_FN + c_FP)

These costs are illustrative placeholders, not derived from local impact data;
S10 reports the sensitivity sweep.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping


def threshold(cost_matrix: Mapping[str, float]) -> float:
    """Return the cost-sensitive warning probability threshold ``p*``."""

    c_fn = float(cost_matrix["c_FN"])
    c_fp = float(cost_matrix["c_FP"])
    c_a = float(cost_matrix["c_A"])
    denominator = c_fn + c_fp
    if denominator <= 0.0:
        raise ValueError("c_FN + c_FP must be positive")
    return (c_fp + c_a) / denominator


def sensitivity_sweep(
    cost_matrices: Iterable[Mapping[str, float]],
) -> list[dict[str, Any]]:
    """Return one row per cost matrix with its ``p_star``."""

    sweep: list[dict[str, Any]] = []
    for matrix in cost_matrices:
        row: dict[str, Any] = {key: float(matrix[key]) for key in ("c_FN", "c_FP", "c_A")}
        row["p_star"] = threshold(matrix)
        sweep.append(row)
    return sweep


__all__ = ["sensitivity_sweep", "threshold"]
