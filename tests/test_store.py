"""M1: append-only event store (JSONL and SQLite WAL backends)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

BASE = datetime(2026, 6, 15, tzinfo=timezone.utc)


def _record(seq: int, device: str = "dev-a", value: float | None = 1.0) -> dict:
    moment = (BASE + timedelta(minutes=5 * seq)).isoformat()
    return {
        "seq_id": seq,
        "device_id": device,
        "source_version": "test-v1",
        "variable": "stage",
        "unit": "m",
        "value": value,
        "event_time": moment,
        "arrival_time": moment,
        "ingest_time": moment,
        "clock_quality": "GOOD",
        "schema_version": "1.0",
    }


def test_jsonl_append_read_and_seq_gap(tmp_path) -> None:
    from src.store import EventStore

    store = EventStore(tmp_path / "events.jsonl")
    store.append(_record(1))
    store.append(_record(3))
    assert [row["seq_id"] for row in store.read_all()] == [1, 3]
    assert store.seq_gaps() == {"dev-a": [(2, 2)]}
    with pytest.raises(ValueError):
        store.append(_record(3))


def test_sqlite_wal_backend_is_append_only(tmp_path) -> None:
    from src.store import EventStore

    store = EventStore(tmp_path / "events.sqlite")
    store.append(_record(1))
    store.append(_record(2, value=None))
    assert store.recovery["journal_mode"].lower() == "wal"
    assert [row["seq_id"] for row in store.read_all()] == [1, 2]
    assert [row["value"] for row in store.read_all()] == [1.0, None]

    with pytest.raises(sqlite3.DatabaseError):
        store._conn.execute("UPDATE sensor_events SET value = 9.9")
    with pytest.raises(sqlite3.DatabaseError):
        store._conn.execute("DELETE FROM sensor_events")
    store.close()


def test_alert_log_is_separate_from_sensor_stream(tmp_path) -> None:
    from src.store import EventStore

    store = EventStore(tmp_path / "alerts.jsonl")
    store.append({"alert_id": "00000000-0000-4000-8000-000000000001", "action": "WARNING"})
    store.append(_record(1))
    assert [row["seq_id"] for row in store.read_sensors()] == [1]
    assert len(list(store.read_alerts())) == 1
    assert store.has_alert("00000000-0000-4000-8000-000000000001")
