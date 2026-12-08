"""Read and write local NDJSON/JSON replay streams.

No network I/O.  The reader accepts the ICD-1 field names used by
``tests/fixtures/*.jsonl`` and by the derived CWC replay fixture.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable


def read_records(path: str | Path) -> list[dict[str, Any]]:
    """Read a JSONL file (one object per line) or a JSON array of objects."""

    source = Path(path)
    text = source.read_text(encoding="utf-8-sig")
    stripped = text.strip()
    if not stripped:
        return []

    if stripped.startswith("["):
        payload = json.loads(stripped)
        if not isinstance(payload, list) or not all(
            isinstance(item, dict) for item in payload
        ):
            raise ValueError(f"{source}: JSON root must be an array of objects")
        return [dict(item) for item in payload]

    records: list[dict[str, Any]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{source}:{line_number}: invalid JSON: {exc}") from exc
        if not isinstance(record, dict):
            raise ValueError(f"{source}:{line_number}: record must be an object")
        records.append(record)
    return records


def write_records(
    path: str | Path,
    records: Iterable[dict[str, Any]],
    *,
    sort_keys: bool = False,
) -> int:
    """Write records as NDJSON with LF endings; return the record count."""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(
                json.dumps(record, separators=(",", ":"), sort_keys=sort_keys) + "\n"
            )
            count += 1
    return count


__all__ = ["read_records", "write_records"]
