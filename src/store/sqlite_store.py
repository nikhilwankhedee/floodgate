"""SQLite WAL append-only event store.

Implements the P1 module contract literally: WAL journal mode, schema mirroring
ICD-1, per-device monotonic ``seq_id``, and ``BEFORE UPDATE`` / ``BEFORE DELETE``
triggers that abort.  ``synchronous=FULL`` plus an explicit ``fsync`` is used
before ``append`` returns success.

The line-oriented ``JsonlEventStore`` remains the log of record for replay
because ICD-1/ICD-4 and T-DURABLE-01 are NDJSON; this class is the queryable
backend.  See ``docs/adr/ADR-0003-event-store-backend.md``.
"""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterator, Mapping

from src.contracts import AlertRecord, SensorRecord

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sensor_events (
    seq_id          INTEGER NOT NULL,
    device_id       TEXT    NOT NULL,
    source_version  TEXT    NOT NULL,
    variable        TEXT    NOT NULL,
    unit            TEXT    NOT NULL,
    value           REAL,
    event_time      TEXT    NOT NULL,
    arrival_time    TEXT    NOT NULL,
    ingest_time     TEXT    NOT NULL,
    clock_quality   TEXT    NOT NULL,
    schema_version  TEXT    NOT NULL,
    PRIMARY KEY (device_id, seq_id)
);

CREATE TABLE IF NOT EXISTS alerts (
    alert_id   TEXT PRIMARY KEY,
    issued_at  TEXT NOT NULL,
    action     TEXT NOT NULL,
    raw_json   TEXT NOT NULL
);

CREATE TRIGGER IF NOT EXISTS sensor_events_no_update
BEFORE UPDATE ON sensor_events
BEGIN
    SELECT RAISE(ABORT, 'append-only: sensor_events may not be updated');
END;

CREATE TRIGGER IF NOT EXISTS sensor_events_no_delete
BEFORE DELETE ON sensor_events
BEGIN
    SELECT RAISE(ABORT, 'append-only: sensor_events may not be deleted');
END;

CREATE TRIGGER IF NOT EXISTS alerts_no_update
BEFORE UPDATE ON alerts
BEGIN
    SELECT RAISE(ABORT, 'append-only: alerts may not be updated');
END;

CREATE TRIGGER IF NOT EXISTS alerts_no_delete
BEFORE DELETE ON alerts
BEGIN
    SELECT RAISE(ABORT, 'append-only: alerts may not be deleted');
END;
"""


def _to_mapping(record: Mapping[str, Any] | SensorRecord | AlertRecord) -> dict[str, Any]:
    if isinstance(record, (SensorRecord, AlertRecord)):
        return record.model_dump(mode="json")
    if isinstance(record, Mapping):
        return dict(record)
    raise TypeError(f"unsupported record type: {type(record)!r}")


class SqliteEventStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.recovery: dict[str, Any] = {
            "backend": "sqlite-wal",
            "partial_tail_bytes": 0,
            "complete_records": 0,
            "repaired": False,
            "journal_mode": None,
        }
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        mode = self._conn.execute("PRAGMA journal_mode").fetchone()
        self.recovery["journal_mode"] = mode[0] if mode else None
        self.recovery["complete_records"] = self._count()

    def _count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM sensor_events").fetchone()
        return int(row[0]) if row else 0

    def _fsync(self) -> None:
        self._conn.execute("PRAGMA wal_checkpoint(FULL)")
        self._conn.commit()
        with self.path.open("r+b") as handle:
            os.fsync(handle.fileno())

    def append(
        self,
        record: Mapping[str, Any] | SensorRecord | AlertRecord,
        *,
        fsync: bool = True,
    ) -> dict[str, Any]:
        payload = _to_mapping(record)
        with self._lock:
            if "alert_id" in payload:
                self._conn.execute(
                    "INSERT INTO alerts (alert_id, issued_at, action, raw_json) "
                    "VALUES (?, ?, ?, ?)",
                    (
                        str(payload["alert_id"]),
                        str(payload.get("issued_at")),
                        str(payload.get("action")),
                        json.dumps(payload, separators=(",", ":"), sort_keys=True),
                    ),
                )
            else:
                self._conn.execute(
                    "INSERT INTO sensor_events (seq_id, device_id, source_version, "
                    "variable, unit, value, event_time, arrival_time, ingest_time, "
                    "clock_quality, schema_version) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        int(payload["seq_id"]),
                        payload["device_id"],
                        payload["source_version"],
                        payload["variable"],
                        payload["unit"],
                        payload.get("value"),
                        str(payload["event_time"]),
                        str(payload["arrival_time"]),
                        str(payload["ingest_time"]),
                        payload["clock_quality"],
                        payload["schema_version"],
                    ),
                )
            self._conn.commit()
            if fsync:
                self._fsync()
            self.recovery["complete_records"] = self._count()
        return payload

    def append_alert(self, record: AlertRecord) -> None:
        self.append(record)

    def read_all(self) -> Iterator[dict[str, Any]]:
        cursor = self._conn.execute(
            "SELECT seq_id, device_id, source_version, variable, unit, value, "
            "event_time, arrival_time, ingest_time, clock_quality, schema_version "
            "FROM sensor_events ORDER BY device_id, seq_id"
        )
        for row in cursor:
            yield {
                "seq_id": row[0],
                "device_id": row[1],
                "source_version": row[2],
                "variable": row[3],
                "unit": row[4],
                "value": row[5],
                "event_time": row[6],
                "arrival_time": row[7],
                "ingest_time": row[8],
                "clock_quality": row[9],
                "schema_version": row[10],
            }

    def read_alerts(self) -> Iterator[dict[str, Any]]:
        for (raw_json,) in self._conn.execute("SELECT raw_json FROM alerts"):
            yield json.loads(raw_json)

    def read_sensors(self) -> Iterator[dict[str, Any]]:
        yield from self.read_all()

    def last_seq(self, device_id: str) -> int | None:
        row = self._conn.execute(
            "SELECT MAX(seq_id) FROM sensor_events WHERE device_id = ?", (device_id,)
        ).fetchone()
        return int(row[0]) if row and row[0] is not None else None

    def has_alert(self, alert_id: str) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM alerts WHERE alert_id = ?", (str(alert_id),)
        ).fetchone()
        return row is not None

    def alert_ids(self) -> set[str]:
        return {row[0] for row in self._conn.execute("SELECT alert_id FROM alerts")}

    def seq_gaps(self) -> dict[str, list[tuple[int, int]]]:
        gaps: dict[str, list[tuple[int, int]]] = {}
        for device_id, low, high in self._conn.execute(
            "SELECT device_id, MIN(seq_id), MAX(seq_id) FROM sensor_events "
            "GROUP BY device_id"
        ):
            ordered = [
                row[0]
                for row in self._conn.execute(
                    "SELECT seq_id FROM sensor_events WHERE device_id = ? ORDER BY seq_id",
                    (device_id,),
                )
            ]
            missing: list[tuple[int, int]] = []
            for left, right in zip(ordered, ordered[1:]):
                if right > left + 1:
                    missing.append((left + 1, right - 1))
            if missing:
                gaps[device_id] = missing
        return gaps

    def close(self) -> None:
        self._conn.close()


__all__ = ["SqliteEventStore"]
