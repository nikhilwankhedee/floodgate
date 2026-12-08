"""ADR-0001 CWC sentinel value rule.

Rule (frozen in ``docs/adr/ADR-0001-cwc-sentinel-rule.md``):

1. blank / non-numeric / ``"-"`` / ``"NA"`` / ``null`` / unparseable -> MISSING
2. exact ``0.0``                                                    -> MISSING
3. value strictly below ``-10.0 m``                                 -> MISSING/INVALID
4. every other finite numeric value                                 -> VALID

``MISSING`` is never zero and is never imputed.  A missing value is preserved as
``None`` in the event store.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

VALID = "VALID"
MISSING = "MISSING"
INVALID = "INVALID"

ZERO_SENTINEL = 0.0
NEGATIVE_LIMIT_M = -10.0

_NULL_TOKENS = frozenset(
    {"", "-", "na", "n/a", "null", "none", "nan", "n/a", "missing"}
)


@dataclass(frozen=True)
class SentinelResult:
    """Outcome of applying ADR-0001 to one raw stage cell."""

    value: float | None
    status: str
    reason: str

    @property
    def is_valid(self) -> bool:
        return self.status == VALID


def classify_stage(raw: Any) -> SentinelResult:
    """Classify one raw CWC stage value under ADR-0001."""

    if raw is None:
        return SentinelResult(None, MISSING, "NULL")
    if isinstance(raw, bool):
        return SentinelResult(None, MISSING, "BOOLEAN")
    if isinstance(raw, (int, float)):
        value = float(raw)
    else:
        text = str(raw).strip()
        if text.lower() in _NULL_TOKENS:
            return SentinelResult(None, MISSING, "BLANK_OR_NULL_TOKEN")
        try:
            value = float(text)
        except (TypeError, ValueError):
            return SentinelResult(None, MISSING, "NON_NUMERIC")

    if not math.isfinite(value):
        return SentinelResult(None, MISSING, "NON_FINITE")
    if value == ZERO_SENTINEL:
        return SentinelResult(None, MISSING, "ZERO_SENTINEL")
    if value < NEGATIVE_LIMIT_M:
        return SentinelResult(None, INVALID, "BELOW_NEGATIVE_LIMIT")
    return SentinelResult(value, VALID, "VALID")


def apply_sentinel(record: dict[str, Any]) -> tuple[dict[str, Any], SentinelResult]:
    """Return a copy of a sensor record with ADR-0001 applied to ``value``."""

    result = classify_stage(record.get("value"))
    updated = dict(record)
    updated["value"] = result.value
    return updated, result


__all__ = [
    "INVALID",
    "MISSING",
    "NEGATIVE_LIMIT_M",
    "VALID",
    "ZERO_SENTINEL",
    "SentinelResult",
    "apply_sentinel",
    "classify_stage",
]
