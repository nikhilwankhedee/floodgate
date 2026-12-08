"""M8: the frozen EACM mapping, primary metric and rendering."""

from __future__ import annotations

import pytest

from src.evaluate.eacm import (
    CELLS,
    compute_eacm,
    normalize_action,
    normalize_truth,
    primary_metric,
    render_markdown,
)


def test_every_cell_maps_exactly_once() -> None:
    pairs = {
        ("flood", "NO_WARNING"): "MISSED_FLOOD",
        ("flood", "WARN"): "CORRECT_WARN",
        ("flood", "ABSTAIN"): "SAFE_ABSTAIN",
        ("no_flood", "NO_WARNING"): "CORRECT_SILENCE",
        ("no_flood", "WARN"): "FALSE_ALARM",
        ("no_flood", "ABSTAIN"): "COSTLY_ABSTAIN",
        ("unknown", "NO_WARNING"): "FALSE_CONFIDENCE",
        ("unknown", "WARN"): "UNSUPPORTED_WARN",
        ("unknown", "ABSTAIN"): "CORRECT_ABSTAIN",
    }
    assert CELLS == pairs


def test_action_collapse_and_truth_normalisation() -> None:
    assert normalize_action("ADVISORY") == "WARN"
    assert normalize_action("WARNING") == "WARN"
    assert normalize_action("EMERGENCY") == "WARN"
    assert normalize_action("NO_WARNING") == "NO_WARNING"
    assert normalize_action("ABSTAIN") == "ABSTAIN"
    assert normalize_truth("no flood") == "no_flood"
    with pytest.raises(ValueError):
        normalize_action("SHOUT")
    with pytest.raises(ValueError):
        normalize_truth("maybe")


def test_counts_and_primary_metric() -> None:
    rows = [
        {"truth": "flood", "action": "WARNING"},
        {"truth": "flood", "action": "NO_WARNING"},
        {"truth": "no_flood", "action": "NO_WARNING"},
        {"truth": "no_flood", "action": "ADVISORY"},
        {"truth": "unknown", "action": "NO_WARNING"},
        {"truth": "unknown", "action": "ABSTAIN"},
    ]
    matrix = compute_eacm(rows)
    assert matrix["cells"] == {
        "MISSED_FLOOD": 1,
        "CORRECT_WARN": 1,
        "SAFE_ABSTAIN": 0,
        "CORRECT_SILENCE": 1,
        "FALSE_ALARM": 1,
        "COSTLY_ABSTAIN": 0,
        "FALSE_CONFIDENCE": 1,
        "UNSUPPORTED_WARN": 0,
        "CORRECT_ABSTAIN": 1,
    }
    assert matrix["primary_metric"] == 2
    assert primary_metric(matrix["counts"]) == 2
    assert matrix["total"] == 6
    assert matrix["skipped"] == 0


def test_unknown_never_silent_is_false_confidence() -> None:
    matrix = compute_eacm([{"truth": "unknown", "action": "NO_WARNING"}])
    assert matrix["cells"]["FALSE_CONFIDENCE"] == 1
    assert matrix["primary_metric"] == 1


def test_markdown_contains_all_rows() -> None:
    matrix = compute_eacm([{"truth": "flood", "action": "NO_WARNING"}])
    text = render_markdown(matrix, title="unit")
    assert "| flood |" in text and "| no_flood |" in text and "| unknown |" in text
    assert "Primary" in text
