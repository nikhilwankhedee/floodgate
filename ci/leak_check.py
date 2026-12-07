#!/usr/bin/env python3
"""T-LEAK-01: fail if any feature row uses an observation from the future.

A feature row is leak-free iff every feature event_time is <= the row's
issue_time. Missing timestamps are treated as a failure (fail-safe): a row that
cannot prove its cut-off must not pass CI.

Usage:
    python ci/leak_check.py --input path/to/features.jsonl
    python ci/leak_check.py --input path/to/feature_dir

Supports JSONL, JSON (object or array), and CSV. Standard library only.
Exit codes:
    0  all rows leak-free
    1  at least one leak or row-schema violation
    2  usage / unreadable input
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Iterator

SUPPORTED_SUFFIXES = {".jsonl", ".ndjson", ".json", ".csv"}


class LeakError(Exception):
    """A row cannot be proven leak-free."""


def _parse_time(value: Any, *, field: str, where: str) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        text = value.strip().replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError as exc:
            raise LeakError(f"{where}: {field}={value!r} is not ISO-8601: {exc}") from exc
    else:
        raise LeakError(f"{where}: missing or non-string {field}={value!r}")

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise LeakError(
            f"{where}: {field}={value!r} has no UTC offset; cannot prove cut-off"
        )
    return parsed


def _event_times(row: dict[str, Any], where: str) -> list[tuple[str, Any]]:
    """Collect every feature event_time in a row, with a human label."""
    found: list[tuple[str, Any]] = []

    if "event_time" in row:
        found.append(("event_time", row["event_time"]))
    if "feature_event_time" in row:
        found.append(("feature_event_time", row["feature_event_time"]))
    if "feature_times" in row:
        times = row["feature_times"]
        if not isinstance(times, list):
            raise LeakError(f"{where}: feature_times must be a list")
        found.extend((f"feature_times[{i}]", value) for i, value in enumerate(times))

    feature = row.get("feature")
    if isinstance(feature, dict):
        if "event_time" in feature:
            found.append(("feature.event_time", feature["event_time"]))
        elif "timestamp" in feature:
            found.append(("feature.timestamp", feature["timestamp"]))
    elif feature is not None:
        found.append(("feature", feature))

    features = row.get("features")
    if isinstance(features, list):
        for index, item in enumerate(features):
            label = f"features[{index}]"
            if isinstance(item, dict):
                if "event_time" not in item:
                    raise LeakError(f"{where}: {label} has no event_time")
                found.append((f"{label}.event_time", item["event_time"]))
            else:
                found.append((label, item))
    elif isinstance(features, dict):
        for name, item in features.items():
            label = f"features[{name!r}]"
            if isinstance(item, dict):
                if "event_time" not in item:
                    raise LeakError(f"{where}: {label} has no event_time")
                found.append((f"{label}.event_time", item["event_time"]))
            else:
                found.append((label, item))
    elif features is not None:
        raise LeakError(f"{where}: features must be a list or object")

    if not found:
        raise LeakError(f"{where}: no feature event_time found")
    return found


def _iter_jsonl(path: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise LeakError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
            if not isinstance(row, dict):
                raise LeakError(f"{path}:{line_number}: row must be a JSON object")
            yield f"{path}:{line_number}", row


def _iter_json(path: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise LeakError(f"{path}: invalid JSON: {exc}") from exc

    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = payload.get("rows", [payload])
    else:
        raise LeakError(f"{path}: JSON root must be an object or array")

    if not isinstance(rows, list):
        raise LeakError(f"{path}: 'rows' must be a list")
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise LeakError(f"{path}: rows[{index}] must be a JSON object")
        yield f"{path}:rows[{index}]", row


def _iter_csv(path: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise LeakError(f"{path}: CSV has no header")
        for row_number, row in enumerate(reader, start=2):
            yield f"{path}:{row_number}", dict(row)


def iter_rows(path: Path) -> Iterator[tuple[str, dict[str, Any]]]:
    suffix = path.suffix.lower()
    if suffix in {".jsonl", ".ndjson"}:
        yield from _iter_jsonl(path)
    elif suffix == ".json":
        yield from _iter_json(path)
    elif suffix == ".csv":
        yield from _iter_csv(path)
    else:
        raise LeakError(f"{path}: unsupported file type {suffix!r}")


def iter_inputs(inputs: Iterable[Path]) -> Iterator[Path]:
    for item in inputs:
        if item.is_dir():
            for path in sorted(item.rglob("*")):
                if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES:
                    yield path
        elif item.is_file():
            yield item
        else:
            raise LeakError(f"{item}: input does not exist")


def check_file(path: Path) -> list[str]:
    violations: list[str] = []
    for where, row in iter_rows(path):
        try:
            if "issue_time" not in row:
                raise LeakError(f"{where}: no issue_time found")
            issue_time = _parse_time(row["issue_time"], field="issue_time", where=where)
            for label, value in _event_times(row, where):
                event_time = _parse_time(value, field=label, where=where)
                if event_time > issue_time:
                    violations.append(
                        f"{where}: LEAK {label}={value!r} > "
                        f"issue_time={row['issue_time']!r}"
                    )
        except LeakError as exc:
            violations.append(str(exc))
    return violations


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-LEAK-01 feature cut-off gate")
    parser.add_argument(
        "--input",
        action="append",
        required=True,
        type=Path,
        help="feature file or directory; repeatable",
    )
    args = parser.parse_args(argv)

    violations: list[str] = []
    files_checked = 0
    try:
        for path in iter_inputs(args.input):
            files_checked += 1
            violations.extend(check_file(path))
    except LeakError as exc:
        print(f"T-LEAK-01: {exc}", file=sys.stderr)
        return 2

    if violations:
        print(
            f"T-LEAK-01 FAILED: {len(violations)} violation(s) in {files_checked} file(s)",
            file=sys.stderr,
        )
        for violation in violations:
            print(f"  {violation}", file=sys.stderr)
        return 1

    print(f"T-LEAK-01 PASS: {files_checked} file(s) checked; no future features")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
