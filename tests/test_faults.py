"""M0b: deterministic, manifest-driven fault injection."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPLAY = ROOT / "tests" / "fixtures" / "compound_replay.jsonl"
# ADR-0022: synthetic_001 declares faults over synth-* stations and a 2025
# fixture, not the 2024 compound replay.  It is covered by
# tests/test_synthetic_fixture.py and the manifest validation instead.
MANIFESTS = sorted(
    path
    for path in (ROOT / "manifests").glob("*_001.json")
    if path.stem != "synthetic_001"
)


def _read(path: Path) -> list[dict[str, object]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


@pytest.mark.parametrize("manifest_path", MANIFESTS, ids=lambda p: p.stem)
def test_injection_is_deterministic_and_logged(manifest_path: Path, tmp_path) -> None:
    from src.faults import apply_manifest, write_injections

    records = _read(REPLAY)
    first, events_a = apply_manifest(records, manifest_path)
    second, events_b = apply_manifest(records, manifest_path)

    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert [event.as_dict() for event in events_a] == [
        event.as_dict() for event in events_b
    ]

    manifest_id = json.loads(manifest_path.read_text(encoding="utf-8"))["manifest_id"]
    assert events_a
    assert all(event.manifest_id == manifest_id for event in events_a)
    per_fault = [event for event in events_a if event.fault_index >= 0]
    assert per_fault, "no per-fault injection events were logged"
    assert all(event.event_time for event in per_fault)

    log = tmp_path / "injections.ndjson"
    count = write_injections(log, events_a)
    assert count == len(events_a)
    written = _read(log)
    assert written[0]["manifest_id"] == manifest_id
    assert all("event_time" in row for row in written)


def test_dropped_values_are_missing_not_zero() -> None:
    from src.faults import apply_manifest

    records = _read(REPLAY)
    after, events = apply_manifest(records, ROOT / "manifests" / "correlated_001.json")
    dropped = [event for event in events if event.fault_index >= 0 and event.after is None]
    assert dropped, "correlated gateway produced no drops"
    by_key = {(row["device_id"], row["event_time"]): row["value"] for row in after}
    for event in dropped:
        assert by_key[(event.device_id, event.event_time)] is None
        assert by_key[(event.device_id, event.event_time)] != 0


def test_compound_manifest_leaves_anchor_untouched() -> None:
    """ADR-0008: compound faults target redundant/upstream nodes, never Rajghat_1."""

    from src.faults import apply_manifest

    records = _read(REPLAY)
    after, _events = apply_manifest(records, ROOT / "manifests" / "compound_001.json")
    before_anchor = {
        row["event_time"]: row["value"]
        for row in records
        if row["device_id"] == "cwc-subarnarekha-rajghat"
    }
    after_anchor = {
        row["event_time"]: row["value"]
        for row in after
        if row["device_id"] == "cwc-subarnarekha-rajghat"
    }
    assert before_anchor == after_anchor
