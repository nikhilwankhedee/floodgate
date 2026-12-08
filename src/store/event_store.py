"""Append-only event store.

Two interchangeable backends:

* ``JsonlEventStore``  - the durable line-oriented log of record.  ICD-1 and
  ICD-4 are NDJSON in the frozen fixtures, and T-DURABLE-01 exercises a raw
  NDJSON file.  Append uses ``flush`` + ``os.fsync`` and the read path reports
  and rejects a partial tail.
* ``SqliteEventStore`` - SQLite in WAL mode with ``UPDATE``/``DELETE`` triggers.
  This is the queryable/indexed backend required by the P1 module contract.

The choice and the split are recorded in
``docs/adr/ADR-0003-event-store-backend.md``.
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any, Iterator, Mapping

from src.contracts import AlertRecord, SensorRecord

_SQLITE_SUFFIXES = {".sqlite", ".sqlite3", ".db"}


def _to_mapping(record: Mapping[str, Any] | SensorRecord | AlertRecord) -> dict[str, Any]:
    if isinstance(record, (SensorRecord, AlertRecord)):
        return record.model_dump(mode="json")
    if isinstance(record, Mapping):
        return dict(record)
    raise TypeError(f"unsupported record type: {type(record)!r}")


class JsonlEventStore:
    """Durable append-only NDJSON log.

    ``read_all`` returns only complete, newline-terminated records.  A trailing
    fragment written before a kill is reported in ``recovery`` and (by default)
    removed before the next append so a new record can never be glued to it.
    """

    def __init__(self, path: str | Path, *, repair: bool = True) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._last_seq: dict[str, int] = {}
        self._alert_ids: set[str] = set()
        self.recovery: dict[str, Any] = {
            "backend": "jsonl",
            "file_bytes": 0,
            "complete_records": 0,
            "partial_tail_bytes": 0,
            "corrupt_lines": 0,
            "repaired": False,
        }
        self._scan(repair=repair)

    def _scan(self, *, repair: bool) -> None:
        if not self.path.exists():
            return
        data = self.path.read_bytes()
        self.recovery["file_bytes"] = len(data)
        if not data:
            return

        last_newline = data.rfind(b"\n")
        complete = data if last_newline < 0 else data[: last_newline + 1]
        partial_tail = data[last_newline + 1 :]
        self.recovery["partial_tail_bytes"] = len(partial_tail)

        for raw_line in complete.splitlines():
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError:
                self.recovery["corrupt_lines"] += 1
                continue
            if not isinstance(record, dict):
                self.recovery["corrupt_lines"] += 1
                continue
            self.recovery["complete_records"] += 1
            self._track(record)

        if repair and partial_tail:
            with self.path.open("r+b") as handle:
                handle.truncate(last_newline + 1)
                handle.flush()
                os.fsync(handle.fileno())
            self.recovery["repaired"] = True

    def _track(self, record: dict[str, Any]) -> None:
        device_id = record.get("device_id")
        seq_id = record.get("seq_id")
        if isinstance(device_id, str) and isinstance(seq_id, int):
            self._last_seq[device_id] = max(self._last_seq.get(device_id, 0), seq_id)
        alert_id = record.get("alert_id")
        if isinstance(alert_id, str):
            self._alert_ids.add(alert_id)

    def _iter(self) -> Iterator[dict[str, Any]]:
        if not self.path.exists():
            return
        with self.path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not line.endswith("\n"):
                    # Partial tail: never accepted as a record.
                    break
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(record, dict):
                    yield record

    def read_all(self) -> Iterator[dict[str, Any]]:
        yield from self._iter()

    def read_sensors(self) -> Iterator[dict[str, Any]]:
        for record in self._iter():
            if "alert_id" not in record and "seq_id" in record:
                yield record

    def read_alerts(self) -> Iterator[dict[str, Any]]:
        for record in self._iter():
            if "alert_id" in record:
                yield record

    def append(
        self,
        record: Mapping[str, Any] | SensorRecord | AlertRecord,
        *,
        fsync: bool = True,
    ) -> dict[str, Any]:
        payload = _to_mapping(record)
        device_id = payload.get("device_id")
        seq_id = payload.get("seq_id")
        with self._lock:
            if isinstance(device_id, str) and isinstance(seq_id, int):
                previous = self._last_seq.get(device_id)
                if previous is not None and seq_id <= previous:
                    raise ValueError(
                        "ICD-1 violation: seq_id must be strictly increasing "
                        f"per device_id ({device_id!r}: {previous} -> {seq_id})"
                    )
            # Defensive: a previous crash may have left a partial tail.
            if self.recovery.get("partial_tail_bytes", 0):
                self._truncate_partial_tail()
            line = json.dumps(payload, separators=(",", ":"), sort_keys=True) + "\n"
            with self.path.open("a", encoding="utf-8", newline="\n") as handle:
                handle.write(line)
                handle.flush()
                if fsync:
                    os.fsync(handle.fileno())
            self.recovery["complete_records"] += 1
            self.recovery["file_bytes"] = self.path.stat().st_size
            self._track(payload)
        return payload

    def append_alert(self, record: AlertRecord) -> None:
        self.append(record)

    def _truncate_partial_tail(self) -> None:
        data = self.path.read_bytes()
        last_newline = data.rfind(b"\n")
        keep = last_newline + 1 if last_newline >= 0 else 0
        with self.path.open("r+b") as handle:
            handle.truncate(keep)
            handle.flush()
            os.fsync(handle.fileno())
        self.recovery["repaired"] = True
        self.recovery["partial_tail_bytes"] = 0
        self.recovery["file_bytes"] = keep

    def has_alert(self, alert_id: str) -> bool:
        return str(alert_id) in self._alert_ids

    def alert_ids(self) -> set[str]:
        return set(self._alert_ids)

    def last_seq(self, device_id: str) -> int | None:
        return self._last_seq.get(device_id)

    def seq_gaps(self) -> dict[str, list[tuple[int, int]]]:
        """Return ``device_id -> [(missing_from, missing_to), ...]``."""

        sequences: dict[str, list[int]] = {}
        for record in self.read_sensors():
            device_id = record.get("device_id")
            seq_id = record.get("seq_id")
            if isinstance(device_id, str) and isinstance(seq_id, int):
                sequences.setdefault(device_id, []).append(seq_id)

        gaps: dict[str, list[tuple[int, int]]] = {}
        for device_id, values in sequences.items():
            ordered = sorted(set(values))
            missing: list[tuple[int, int]] = []
            for left, right in zip(ordered, ordered[1:]):
                if right > left + 1:
                    missing.append((left + 1, right - 1))
            if missing:
                gaps[device_id] = missing
        return gaps


class EventStore:
    """Facade that selects the append-only backend from the path suffix."""

    def __init__(self, path: str | Path, *, repair: bool = True) -> None:
        target = Path(path)
        if target.suffix.lower() in _SQLITE_SUFFIXES:
            from .sqlite_store import SqliteEventStore

            self._impl: JsonlEventStore | Any = SqliteEventStore(target)
        else:
            self._impl = JsonlEventStore(target, repair=repair)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._impl, name)


__all__ = ["EventStore", "JsonlEventStore"]
