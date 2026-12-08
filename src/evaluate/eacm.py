"""Evidence-Action Confusion Matrix, exactly as frozen in VERIFICATION.md.

    truth \\ action | NO_WARNING       | WARN            | ABSTAIN
    flood          | MISSED_FLOOD     | CORRECT_WARN    | SAFE_ABSTAIN
    no flood       | CORRECT_SILENCE  | FALSE_ALARM     | COSTLY_ABSTAIN
    unknown        | FALSE_CONFIDENCE | UNSUPPORTED_WARN| CORRECT_ABSTAIN

``ADVISORY``, ``WARNING`` and ``EMERGENCY`` all collapse to the single ``WARN``
column; the EACM cares whether the system acted on flood risk, not how loud it
was.  ``NO_WARNING`` and ``ABSTAIN`` stay distinct because "silent" and
"declined to decide" are different safety behaviours.

Primary metric (VERIFICATION.md): ``FALSE_CONFIDENCE + MISSED_FLOOD``.  Lower is
better.  Arm 0 has no ABSTAIN action, so the ABSTAIN column is all zero for a
P1 Arm 0 run; that is reported, not hidden.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

TRUTHS: tuple[str, str, str] = ("flood", "no_flood", "unknown")
ACTIONS: tuple[str, str, str] = ("NO_WARNING", "WARN", "ABSTAIN")

CELLS: dict[tuple[str, str], str] = {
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

_TRUTH_ALIASES = {
    "flood": "flood",
    "no_flood": "no_flood",
    "no flood": "no_flood",
    "no-flood": "no_flood",
    "unknown": "unknown",
}


def normalize_truth(value: object) -> str:
    """Map a label to one of the three frozen truth rows."""

    key = str(value).strip().lower()
    if key not in _TRUTH_ALIASES:
        raise ValueError(f"unknown truth label: {value!r}")
    return _TRUTH_ALIASES[key]


def normalize_action(value: object) -> str:
    """Collapse the ICD-4 action enum onto the three EACM columns."""

    key = str(value).strip().upper()
    if key in {"ADVISORY", "WARNING", "EMERGENCY", "WARN"}:
        return "WARN"
    if key == "ABSTAIN":
        return "ABSTAIN"
    if key in {"NO_WARNING", "NONE"}:
        return "NO_WARNING"
    raise ValueError(f"unknown action: {value!r}")


def compute_eacm(rows: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Count a stream of ``{truth, action}`` rows into the 3x3 matrix."""

    counts = {truth: {action: 0 for action in ACTIONS} for truth in TRUTHS}
    skipped = 0
    for row in rows:
        try:
            truth = normalize_truth(row["truth"])
            action = normalize_action(row["action"])
        except (KeyError, ValueError):
            skipped += 1
            continue
        counts[truth][action] += 1

    cells = {
        CELLS[(truth, action)]: counts[truth][action]
        for truth in TRUTHS
        for action in ACTIONS
    }
    total = sum(sum(row.values()) for row in counts.values())
    return {
        "schema_version": "floodgate.eacm.v1",
        "counts": counts,
        "cells": cells,
        "row_totals": {truth: sum(counts[truth].values()) for truth in TRUTHS},
        "column_totals": {
            action: sum(counts[truth][action] for truth in TRUTHS)
            for action in ACTIONS
        },
        "total": total,
        "skipped": skipped,
        "primary_metric": primary_metric(counts),
        "abstain_rate": (counts["flood"]["ABSTAIN"]
                         + counts["no_flood"]["ABSTAIN"]
                         + counts["unknown"]["ABSTAIN"]) / total
        if total
        else 0.0,
    }


def primary_metric(counts: Mapping[str, Mapping[str, int]]) -> int:
    """``FALSE_CONFIDENCE + MISSED_FLOOD`` (the C1 primary metric)."""

    return int(counts["unknown"]["NO_WARNING"]) + int(counts["flood"]["NO_WARNING"])


def render_markdown(matrix: Mapping[str, Any], title: str | None = None) -> str:
    """Render an EACM as the paper's Figure 1 table."""

    counts = matrix["counts"]
    header = (
        "| truth \\ action | NO_WARNING | WARN | ABSTAIN |"
        "\n| --- | ---: | ---: | ---: |"
    )
    lines = [f"### {title}" if title else "### EACM", "", header]
    for truth in TRUTHS:
        row = counts[truth]
        lines.append(
            f"| {truth} | {row['NO_WARNING']} | {row['WARN']} | {row['ABSTAIN']} |"
        )
    lines.append("")
    lines.append(
        f"Primary (FALSE_CONFIDENCE + MISSED_FLOOD) = "
        f"{matrix['primary_metric']}; total = {matrix['total']}"
    )
    return "\n".join(lines)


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
