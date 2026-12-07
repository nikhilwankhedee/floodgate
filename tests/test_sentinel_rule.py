"""ADR-0001 contract test: the CWC sentinel-value classification rule.

This tests the *definition* frozen in docs/adr/ADR-0001-cwc-sentinel-rule.md,
not any unimplemented module. It is intentionally GREEN at P0.

The critical safety property: a legitimate near-zero (0.02 m) and a legitimate
small negative (-0.01 m) must survive. Only exact 0.0 and values strictly below
-10.0 m may be coerced to MISSING.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "tests" / "fixtures" / "sentinel_cases.jsonl"

ZERO_SENTINEL = 0.0
NEGATIVE_LIMIT_M = -10.0
UNPARSEABLE = {"", "-", "NA", "N/A", "null", "None"}


def classify(raw: Any) -> str:
    """Return 'valid' or 'missing' exactly as ADR-0001 specifies."""
    if raw is None:
        return "missing"
    if isinstance(raw, str):
        text = raw.strip()
        if text in UNPARSEABLE:
            return "missing"
        try:
            value = float(text)
        except ValueError:
            return "missing"
    else:
        value = float(raw)

    if value == ZERO_SENTINEL:
        return "missing"
    if value < NEGATIVE_LIMIT_M:
        return "missing"
    return "valid"


def load_cases() -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in CASES.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


@pytest.mark.parametrize("case", load_cases(), ids=lambda c: c["case_id"])
def test_fixture_case_matches_rule(case: dict[str, Any]) -> None:
    assert classify(case["raw_value"]) == case["expected"], case["reason"]


def test_fixture_contains_the_four_mandatory_cases() -> None:
    ids = {case["case_id"] for case in load_cases()}
    assert {"legit_near_zero", "literal_zero", "large_negative", "small_negative"} <= ids


def test_legitimate_near_zero_survives() -> None:
    assert classify(0.02) == "valid"


def test_exact_zero_is_missing() -> None:
    assert classify(0.0) == "missing"


def test_large_negative_is_missing() -> None:
    assert classify(-9999.0) == "missing"


def test_small_negative_is_not_coerced() -> None:
    # ADR-0001 decision: small negatives are VALID; only values < -10.0 are faulted.
    assert classify(-0.01) == "valid"


def test_negative_limit_is_strict() -> None:
    assert classify(-10.0) == "valid"
    assert classify(-10.01) == "missing"


def test_clean_anchor_values_stay_valid() -> None:
    assert classify(3.8) == "valid"   # observed Rajghat minimum
    assert classify(11.05) == "valid"  # observed Rajghat flood peak


def test_unparseable_is_missing() -> None:
    for raw in ("", "-", "NA", "null"):
        assert classify(raw) == "missing"
