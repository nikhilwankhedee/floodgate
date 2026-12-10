#!/usr/bin/env python3
"""Verify docs/PAPER_HARVEST.md against docs/CLAIM_LEDGER.md (S10 Part D.2).

Checks, and fails loudly on any violation:

1. all nine required sections are present;
2. every Claim Ledger row appears in the harvest's Section 1 claim table;
3. the harvest's status for each claim equals the ledger status;
4. the harvest introduces no claim that is absent from the ledger;
5. every FALSIFIED/REFUTED claim is stated plainly in the harvest;
6. no sentence in the harvest assigns a different status to a claim.

The check is intentionally strict. Fix the harvest or the ledger; never weaken
this script to make it pass.

Run:
    python scripts/verify_paper_harvest.py \
        --harvest docs/PAPER_HARVEST.md --ledger docs/CLAIM_LEDGER.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

STATUS_TOKENS = ("UNSUPPORTED", "SUPPORTED", "FALSIFIED", "REFUTED", "RETIRED")
STATUS_RE = re.compile(r"\b(" + "|".join(STATUS_TOKENS) + r")\b")
CLAIM_RE = re.compile(r"^\|\s*\*\*(C\d+[a-z]?)\*\*\s*\|")
SECTION_TITLES = (
    "## 1. Claim Ledger final state",
    "## 2. The two-fixture framing",
    "## 3. EACM tables",
    "## 4. Pareto curves",
    "## 5. Sensitivity summary",
    "## 6. Negative results",
    "## 7. Limitations section",
    "## 8. Abstract draft",
    "## 9. Contributions",
)
HONEST_STATUSES = ("FALSIFIED", "REFUTED")


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _ledger_claims(path: Path) -> dict[str, str]:
    claims: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = CLAIM_RE.match(line)
        if not match:
            continue
        claim = match.group(1)
        cells = _cells(line)
        status_cell = cells[3] if len(cells) > 3 else ""
        found = STATUS_RE.search(status_cell)
        if found is None:
            raise SystemExit(f"ledger row {claim!r} has no status token")
        claims[claim] = found.group(1)
    if not claims:
        raise SystemExit("no claims parsed from the ledger")
    return claims


def _section(text: str, title: str) -> str:
    start = text.find(title)
    if start < 0:
        return ""
    rest = text[start + len(title):]
    next_heading = re.search(r"^## \d+\. ", rest, flags=re.MULTILINE)
    return rest[: next_heading.start()] if next_heading else rest


def _harvest_table(text: str) -> dict[str, str]:
    section = _section(text, SECTION_TITLES[0])
    claims: dict[str, str] = {}
    for line in section.splitlines():
        match = CLAIM_RE.match(line)
        if not match:
            continue
        claim = match.group(1)
        cells = _cells(line)
        status_cell = cells[1] if len(cells) > 1 else ""
        found = STATUS_RE.search(status_cell)
        if found is None:
            raise SystemExit(f"harvest row {claim!r} has no status token")
        claims[claim] = found.group(1)
    return claims


def _claim_pattern(claim: str) -> re.Pattern[str]:
    # C1 must not match C1a/C1b; C1a must not match C1ab.
    return re.compile(
        rf"(?<![A-Za-z0-9]){re.escape(claim)}(?![A-Za-z0-9])"
        rf"[^.;\n]{{0,40}}?\b({'|'.join(STATUS_TOKENS)})\b"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harvest", default="docs/PAPER_HARVEST.md")
    parser.add_argument("--ledger", default="docs/CLAIM_LEDGER.md")
    args = parser.parse_args(argv)

    harvest_path = Path(args.harvest)
    ledger_path = Path(args.ledger)
    text = harvest_path.read_text(encoding="utf-8")
    ledger = _ledger_claims(ledger_path)

    problems: list[str] = []

    for title in SECTION_TITLES:
        if title not in text:
            problems.append(f"missing section: {title!r}")

    table = _harvest_table(text)
    for claim, status in ledger.items():
        if claim not in table:
            problems.append(f"ledger claim {claim} missing from harvest table")
        elif table[claim] != status:
            problems.append(
                f"claim {claim}: harvest says {table[claim]}, ledger says {status}"
            )
    for claim, status in table.items():
        if claim not in ledger:
            problems.append(
                f"harvest introduces claim {claim} ({status}) absent from ledger"
            )

    for claim, status in ledger.items():
        if status not in HONEST_STATUSES:
            continue
        if claim not in text or not re.search(
            rf"(?<![A-Za-z0-9]){re.escape(claim)}(?![A-Za-z0-9])", text
        ):
            problems.append(f"{status} claim {claim} is not stated in the harvest")
        elif status not in text:
            problems.append(f"{claim} is {status} in the ledger but not stated as such")

    for claim, status in ledger.items():
        pattern = _claim_pattern(claim)
        found = {match.group(1) for match in pattern.finditer(text)}
        conflicting = sorted(found - {status})
        if conflicting:
            problems.append(
                f"claim {claim} is {status} in the ledger but the harvest also "
                f"calls it {', '.join(conflicting)}"
            )

    print(f"harvest : {harvest_path}")
    print(f"ledger  : {ledger_path}")
    print(f"claims  : {', '.join(f'{c}={s}' for c, s in sorted(ledger.items()))}")
    print(f"sections: {len(SECTION_TITLES)} required")
    if problems:
        print()
        print("RESULT: FAIL")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print()
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
