"""Deterministic fault injection against a replay stream.

Supported faults (``docs/FAULT_MANIFEST_SCHEMA.md``):

* ``random_dropout``     - independent seeded drops, value -> None
* ``correlated_gateway`` - shared gateway outage, value -> None
* ``stale_hold``         - hold last value for ``hold_hours``
* ``noise``              - seeded Gaussian noise
* ``drift_bias``         - linear bias drift from the manifest start
* ``primary_dropout``    - contiguous declared anchor outage (ADR-0022)
* ``compound``           - recurse into an embedded faults array

Any fault may carry ``params["window_hours"] = [start_hour, end_hour]`` to
restrict it to a sub-window relative to the manifest start (ADR-0022).  Without
it the whole manifest window is used, so pre-S10 manifests are unchanged.

Every draw uses a ``random.Random`` seeded from ``manifest.seed`` and the fault
index, so two runs with the same manifest are byte-identical.  The replay seed
is a separate value threaded by the harness; the manifest seed governs the
fault draws (as stated in ``manifests/*.json`` notes).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from src.contracts import FaultManifest
from src.ingest.replay_reader import write_records

# ``drift_bias`` and other value-mutating faults never invent a value for an
# hour that had no observation: missing hours stay missing. ``stale_hold`` is
# the explicit exception, because a frozen sensor re-sends its last value.
MISSING_POLICY = "PRESERVE_FOR_VALUE_FAULTS"


def _parse_time(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"timestamp has no offset: {value!r}")
    return parsed


def _slug(node: str) -> str:
    return node.removeprefix("cwc-subarnarekha-")


def _matches(node: str, device_id: str) -> bool:
    """Match a manifest node id to a device id, tolerating C-3 aliases.

    Example: manifest ``cwc-subarnarekha-saraikela`` matches device
    ``cwc-subarnarekha-saraikela-rd-bridge`` because the station is
    "Saraikela Rd. Bridge".
    """

    node_slug = _slug(node)
    device_slug = _slug(device_id)
    return (
        node_slug == device_slug
        or device_slug.startswith(node_slug + "-")
        or node_slug.startswith(device_slug + "-")
    )


def _in_window(moment: datetime, start: datetime, end: datetime) -> bool:
    return start <= moment <= end


def _fault_window(
    fault: Any, start: datetime, end: datetime
) -> tuple[datetime, datetime]:
    """Return the fault's active window.

    ``params["window_hours"] = [start_hour, end_hour]`` narrows a fault to a
    sub-window relative to the manifest start (ADR-0022).  Without it the whole
    manifest window is used, preserving the pre-S10 behaviour byte-for-byte.
    """

    raw = getattr(fault, "params", {}).get("window_hours")
    if not raw:
        return start, end
    return start + timedelta(hours=float(raw[0])), start + timedelta(hours=float(raw[1]))


@dataclass(frozen=True)
class InjectionEvent:
    manifest_id: str
    fault_index: int
    fault_type: str
    device_id: str
    event_time: str
    action: str
    before: float | None
    after: float | None
    detail: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "manifest_id": self.manifest_id,
            "fault_index": self.fault_index,
            "fault_type": self.fault_type,
            "device_id": self.device_id,
            "event_time": self.event_time,
            "action": self.action,
            "before": self.before,
            "after": self.after,
            "detail": self.detail,
        }


def load_fault_manifest(manifest: FaultManifest | dict[str, Any] | str | Path) -> FaultManifest:
    if isinstance(manifest, FaultManifest):
        return manifest
    if isinstance(manifest, (str, Path)):
        import json

        return FaultManifest.model_validate(
            json.loads(Path(manifest).read_text(encoding="utf-8"))
        )
    return FaultManifest.model_validate(manifest)


def _affected(
    records: list[dict[str, Any]],
    nodes: Iterable[str],
    start: datetime,
    end: datetime,
) -> list[dict[str, Any]]:
    node_list = list(nodes)
    selected = [
        record
        for record in records
        if _in_window(_parse_time(record["event_time"]), start, end)
        and any(_matches(node, record["device_id"]) for node in node_list)
    ]
    selected.sort(
        key=lambda record: (
            _parse_time(record["event_time"]),
            record["device_id"],
            record.get("seq_id", 0),
        )
    )
    return selected


def _mutate(
    record: dict[str, Any],
    action: str,
    before: float | None,
    after: float | None,
    events: list[InjectionEvent],
    manifest_id: str,
    fault_index: int,
    fault_type: str,
    detail: dict[str, Any] | None = None,
) -> None:
    record["value"] = after
    events.append(
        InjectionEvent(
            manifest_id=manifest_id,
            fault_index=fault_index,
            fault_type=fault_type,
            device_id=str(record["device_id"]),
            event_time=str(record["event_time"]),
            action=action,
            before=before,
            after=after,
            detail=detail or {},
        )
    )


def apply_manifest(
    records: Iterable[dict[str, Any]],
    manifest: FaultManifest | dict[str, Any] | str | Path,
    *,
    seed: int | None = None,
) -> tuple[list[dict[str, Any]], list[InjectionEvent]]:
    """Apply every fault in a manifest to a copy of ``records``.

    Returns ``(records_after_faults, injection_events)``.  The input records are
    never mutated.
    """

    fault_manifest = load_fault_manifest(manifest)
    start = _parse_time(fault_manifest.start_event_time)
    end = _parse_time(fault_manifest.end_event_time)
    base_seed = fault_manifest.seed if seed is None else seed

    output = [dict(record) for record in records]
    events: list[InjectionEvent] = [
        InjectionEvent(
            manifest_id=fault_manifest.manifest_id,
            fault_index=-1,
            fault_type="manifest",
            device_id="*",
            event_time=start.isoformat(),
            action="FAULT_MANIFEST_APPLIED",
            before=None,
            after=None,
            detail={
                "start_event_time": start.isoformat(),
                "end_event_time": end.isoformat(),
                "seed": base_seed,
                "rain_scenario": fault_manifest.rain_scenario,
                "data_version": fault_manifest.data_version,
                "fault_count": len(fault_manifest.faults),
            },
        )
    ]

    for fault_index, fault in enumerate(fault_manifest.faults):
        fault_type = fault.type.value
        rng = random.Random(base_seed + fault_index)
        window_start, window_end = _fault_window(fault, start, end)
        selected = _affected(output, fault.nodes, window_start, window_end)
        params = fault.params

        if fault_type == "random_dropout":
            drop_prob = float(params["drop_prob"])
            for record in selected:
                if record.get("value") is None:
                    continue
                if rng.random() < drop_prob:
                    before = float(record["value"])
                    _mutate(
                        record,
                        "RANDOM_DROPOUT",
                        before,
                        None,
                        events,
                        fault_manifest.manifest_id,
                        fault_index,
                        fault_type,
                        {"drop_prob": drop_prob},
                    )

        elif fault_type == "correlated_gateway":
            gateway_id = str(params.get("gateway_id", ""))
            for record in selected:
                if record.get("value") is None:
                    continue
                before = float(record["value"])
                _mutate(
                    record,
                    "CORRELATED_GATEWAY_DROPOUT",
                    before,
                    None,
                    events,
                    fault_manifest.manifest_id,
                    fault_index,
                    fault_type,
                    {"gateway_id": gateway_id, "severity": fault.severity},
                )

        elif fault_type == "stale_hold":
            hold_hours = float(params["hold_hours"])
            hold_until = window_start.timestamp() + hold_hours * 3600.0
            selected_nodes = {record["device_id"] for record in selected}
            for device_id in sorted(selected_nodes):
                node_records = [r for r in selected if r["device_id"] == device_id]
                held = next(
                    (r["value"] for r in node_records if r.get("value") is not None),
                    None,
                )
                if held is None:
                    continue
                for record in node_records:
                    moment = _parse_time(record["event_time"])
                    if moment.timestamp() <= hold_until:
                        before = record.get("value")
                        if before != held:
                            _mutate(
                                record,
                                "STALE_HOLD",
                                before,
                                held,
                                events,
                                fault_manifest.manifest_id,
                                fault_index,
                                fault_type,
                                {"hold_hours": hold_hours, "device_id": device_id},
                            )

        elif fault_type == "noise":
            sigma = float(params["sigma"])
            for record in selected:
                if record.get("value") is None:
                    continue
                before = float(record["value"])
                after = before + rng.gauss(0.0, sigma)
                _mutate(
                    record,
                    "NOISE_ADDED",
                    before,
                    after,
                    events,
                    fault_manifest.manifest_id,
                    fault_index,
                    fault_type,
                    {"sigma": sigma, "distribution": params.get("distribution")},
                )

        elif fault_type == "primary_dropout":
            for record in selected:
                if record.get("value") is None:
                    continue
                before = float(record["value"])
                _mutate(
                    record,
                    "PRIMARY_DROPOUT",
                    before,
                    None,
                    events,
                    fault_manifest.manifest_id,
                    fault_index,
                    fault_type,
                    {"window_hours": list(params.get("window_hours", []))},
                )

        elif fault_type == "drift_bias":
            slope = float(params["slope_per_hr"])
            offset = float(params["start_offset"])
            for record in selected:
                if record.get("value") is None:
                    continue
                moment = _parse_time(record["event_time"])
                hours = (moment - window_start).total_seconds() / 3600.0
                before = float(record["value"])
                after = before + offset + slope * hours
                _mutate(
                    record,
                    "DRIFT_BIAS",
                    before,
                    after,
                    events,
                    fault_manifest.manifest_id,
                    fault_index,
                    fault_type,
                    {"slope_per_hr": slope, "start_offset": offset},
                )

        elif fault_type == "compound":
            nested = params.get("faults", [])
            for nested_index, nested_fault in enumerate(nested):
                nested_payload = dict(nested_fault)
                nested_payload.setdefault("nodes", fault.nodes)
                nested_payload.setdefault("severity", fault.severity)
                nested_records, nested_events = apply_manifest(
                    output,
                    {
                        "manifest_id": f"{fault_manifest.manifest_id}#compound-{nested_index}",
                        "seed": base_seed + fault_index,
                        "start_event_time": start.isoformat(),
                        "end_event_time": end.isoformat(),
                        "faults": [nested_payload],
                        "rain_scenario": fault_manifest.rain_scenario,
                        "data_version": fault_manifest.data_version,
                        "notes": "compound expansion",
                    },
                    seed=base_seed + fault_index,
                )
                output = nested_records
                events.extend(nested_events)

        else:  # pragma: no cover - FaultManifest already rejects unknown types
            raise ValueError(f"unsupported fault type: {fault_type!r}")

    return output, events


def injection_counts(events: Iterable[InjectionEvent]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for event in events:
        counts[event.fault_type] = counts.get(event.fault_type, 0) + 1
    return counts


def write_injections(path: str | Path, events: Iterable[InjectionEvent]) -> int:
    return write_records(path, (event.as_dict() for event in events))


__all__ = [
    "InjectionEvent",
    "MISSING_POLICY",
    "apply_manifest",
    "injection_counts",
    "load_fault_manifest",
    "write_injections",
]
