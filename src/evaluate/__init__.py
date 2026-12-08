"""Evaluation: the frozen Evidence-Action Confusion Matrix (EACM)."""

from __future__ import annotations

from .eacm import (
    ACTIONS,
    CELLS,
    TRUTHS,
    compute_eacm,
    normalize_action,
    normalize_truth,
    primary_metric,
    render_markdown,
)

__all__ = [
    "ACTIONS",
    "CELLS",
    "TRUTHS",
    "compute_eacm",
    "normalize_action",
    "normalize_truth",
    "primary_metric",
    "render_markdown",
]
