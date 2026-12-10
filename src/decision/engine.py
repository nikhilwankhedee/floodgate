"""Shared Arm 0 run engine used by the alert path and deterministic replay.

The engine is the only place that sequences: features -> hard rule -> ICD-4
record -> append-only log -> alarm -> UI stub.  It imports no forecast model and
makes no network call.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.alarm import Alarm, ConsoleAlarm
from src.alarm.base import ALARM_OK, AlarmResult
from src.config import ANCHOR, git_commit, load_manifest
from src.contracts import AlertReason, FaultManifest
from src.decision.policy import arm0_action, arm0_reason
from src.determinism import seeded_uuid4
from src.failsafe.rule import evaluate_hard_rule
from src.failsafe.service import build_alert_record
from src.faults import apply_manifest, write_injections
from src.forecast.features import build_feature_rows
from src.ingest.replay_reader import read_records
from src.store.event_store import EventStore
from src.ui.state import write_ui_state

ALERT_LOG_NAME = "alerts.ndjson"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


@dataclass(frozen=True)
class RunArtifacts:
    output_dir: Path
    alert_log: Path
    injections: Path
    cycles_path: Path
    meta_path: Path
    ui_state_path: Path
    determinism_hash: str
    row_count: int
    alert_count: int
    hard_rule_triggers: int
    target_device: str
    manifest_id: str
    data_version: str
    seed: int
    use_upper_bound_decision: bool = False
    calibration_scale: float = 0.1

    def as_dict(self) -> dict[str, Any]:
        return {
            "output_dir": str(self.output_dir),
            "alert_log": str(self.alert_log),
            "injections": str(self.injections),
            "cycles_path": str(self.cycles_path),
            "meta_path": str(self.meta_path),
            "ui_state_path": str(self.ui_state_path),
            "determinism_hash": self.determinism_hash,
            "row_count": self.row_count,
            "alert_count": self.alert_count,
            "hard_rule_triggers": self.hard_rule_triggers,
            "target_device": self.target_device,
            "manifest_id": self.manifest_id,
            "data_version": self.data_version,
            "seed": self.seed,
            "use_upper_bound_decision": self.use_upper_bound_decision,
            "calibration_scale": self.calibration_scale,
        }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_arm0(
    *,
    data_path: str | Path,
    manifest_path: str | Path,
    output_dir: str | Path,
    seed: int,
    device_id: str | None = None,
    alarm: Alarm | None = None,
    apply_faults: bool = True,
    write_ui: bool = True,
) -> RunArtifacts:
    manifest_payload = load_manifest(manifest_path)
    manifest = FaultManifest.model_validate(manifest_payload)

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    records = read_records(data_path)
    injections_path = out / "injections.ndjson"
    if apply_faults:
        records, injection_events = apply_manifest(records, manifest)
        write_injections(injections_path, injection_events)
    else:
        injections_path.write_text("", encoding="utf-8")

    features = build_feature_rows(
        records=records,
        manifest_path=manifest_path,
        device_id=device_id,
        window_hours=ANCHOR.window_hours,
    )

    alert_log = out / ALERT_LOG_NAME
    # The log file must exist even on an empty replay (fail-safe artifact).
    alert_log.parent.mkdir(parents=True, exist_ok=True)
    if not alert_log.exists():
        alert_log.write_text("", encoding="utf-8")

    store = EventStore(alert_log)
    chosen_alarm: Alarm = alarm if alarm is not None else ConsoleAlarm(out / "alarm.log")

    rows: list[dict[str, Any]] = []
    hard_rule_triggers = 0
    alarm_results: list[AlarmResult] = []
    last_alert: dict[str, Any] | None = None

    for index, feature in enumerate(features):
        result = evaluate_hard_rule(
            stage_m=feature.current_stage,
            rate_of_rise_m_per_h=feature.rate_of_rise_m_per_h,
            stage_threshold_m=ANCHOR.stage_threshold_m,
            rise_threshold_m_per_h=ANCHOR.rise_threshold_m_per_h,
        )
        action = arm0_action(
            result=result,
            stage_m=feature.current_stage,
            danger_m=ANCHOR.danger_m,
        )
        reason = arm0_reason(result=result)
        seq = feature.seq_id if feature.seq_id is not None else index + 1
        alert = build_alert_record(
            result=result,
            alert_id=seeded_uuid4(seed, index),
            device_id=feature.device_id,
            seq_start=seq,
            seq_end=seq,
            issued_at=feature.issue_time,
            action=action,
            reason=reason,
            supporting_sensors=[feature.device_id] if not feature.missing else [],
        )

        # Log-first, alarm-second.  The hard rule never waits for the UI.
        store.append_alert(alert)
        if result.triggered:
            hard_rule_triggers += 1
            alarm_results.append(chosen_alarm.trigger(alert))

        row = {
            "event_time": feature.event_time.isoformat(),
            "issue_time": feature.issue_time.isoformat(),
            "device_id": feature.device_id,
            "seq_id": feature.seq_id,
            "stage_m": feature.current_stage,
            "previous_stage_m": feature.previous_stage,
            "delta_m": feature.delta,
            "rate_of_rise_m_per_h": feature.rate_of_rise_m_per_h,
            "missing": feature.missing,
            "hard_rule_fired": result.triggered,
            "reason": reason.value,
            "action": action,
            "alert_id": str(alert.alert_id),
        }
        rows.append(row)
        last_alert = {
            "alert_id": str(alert.alert_id),
            "action": action,
            "reason": reason.value,
            "issued_at": alert.issued_at.isoformat(),
            "event_time": feature.event_time.isoformat(),
        }

    # Per-cycle decisions (one row per feature) are the join key for the EACM:
    # each row carries the observation event_time, not the issue time.
    cycles_path = out / "cycles.ndjson"
    with cycles_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, separators=(",", ":"), sort_keys=True) + "\n")

    determinism_hash = _sha256_file(alert_log)

    ui_state_path = out / "ui" / "ui_state.json"
    if write_ui:
        last_result = rows[-1] if rows else None
        write_ui_state(
            out / "ui",
            boot_state="UNCERTAIN",
            arm0_decision=last_result,
            last_alert=last_alert,
            alert_count=len(rows),
            hard_rule_triggers=hard_rule_triggers,
            device_id=features[0].device_id if features else None,
            thresholds={
                "stage_threshold_m": ANCHOR.stage_threshold_m,
                "rise_threshold_m_per_h": ANCHOR.rise_threshold_m_per_h,
                "warning_m": ANCHOR.warning_m,
                "danger_m": ANCHOR.danger_m,
            },
        )

    meta = {
        "schema_version": "floodgate.run.v1",
        "generated_at": _now(),
        "arm": 0,
        "manifest_id": manifest.manifest_id,
        "data_version": manifest.data_version,
        "seed": seed,
        "manifest_seed": manifest.seed,
        "commit": git_commit(),
        "target_device": features[0].device_id if features else None,
        "rain_scenario": manifest.rain_scenario,
        "row_count": len(rows),
        "alert_count": len(rows),
        "hard_rule_triggers": hard_rule_triggers,
        "alarm_ok": sum(1 for item in alarm_results if item.status == ALARM_OK),
        "alarm_failed": sum(1 for item in alarm_results if item.status != ALARM_OK),
        "determinism_hash": determinism_hash,
        "cycles": str(cycles_path),
        "thresholds": {
            "stage_threshold_m": ANCHOR.stage_threshold_m,
            "rise_threshold_m_per_h": ANCHOR.rise_threshold_m_per_h,
            "warning_m": ANCHOR.warning_m,
            "danger_m": ANCHOR.danger_m,
        },
    }
    meta_path = out / "run_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return RunArtifacts(
        output_dir=out,
        alert_log=alert_log,
        injections=injections_path,
        cycles_path=cycles_path,
        meta_path=meta_path,
        ui_state_path=ui_state_path,
        determinism_hash=determinism_hash,
        row_count=len(rows),
        alert_count=len(rows),
        hard_rule_triggers=hard_rule_triggers,
        target_device=features[0].device_id if features else "",
        manifest_id=manifest.manifest_id,
        data_version=manifest.data_version,
        seed=seed,
    )


__all__ = ["ALERT_LOG_NAME", "RunArtifacts", "run_arm0"]
