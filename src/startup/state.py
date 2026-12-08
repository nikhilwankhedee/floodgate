"""Boot state files and the crash marker.

Files are tiny JSON documents.  The alert-in-progress marker is the durable
evidence that a process died between "alert chosen" and "alert completed"; its
presence always outranks a prior ``READY`` state.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

BOOT_FILE = "boot_state.json"
ALERT_MARKER = "alert_in_progress.marker"
ALERT_FILE = "alert_in_progress.json"


class BootState(str, Enum):
    UNCERTAIN = "UNCERTAIN"
    READY = "READY"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def _write_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def write_boot_state(state_dir: str | Path, state: BootState | str, **extra: Any) -> Path:
    directory = Path(state_dir)
    payload = {"state": BootState(state).value, "updated_at": _now()}
    payload.update(extra)
    path = directory / BOOT_FILE
    _write_atomic(path, payload)
    return path


def begin_alert(state_dir: str | Path, alert_id: object, **extra: Any) -> Path:
    """Write the alert-in-progress marker; call before the alarm/side effect."""

    directory = Path(state_dir)
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "alert_id": str(alert_id),
        "started_at": _now(),
        "pid": os.getpid(),
    }
    payload.update(extra)
    _write_atomic(directory / ALERT_FILE, payload)

    marker = directory / ALERT_MARKER
    with marker.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(str(alert_id) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    return marker


def complete_alert(state_dir: str | Path) -> None:
    directory = Path(state_dir)
    for name in (ALERT_MARKER, ALERT_FILE):
        path = directory / name
        if path.exists():
            path.unlink()


def has_alert_in_progress(state_dir: str | Path) -> bool:
    return (Path(state_dir) / ALERT_MARKER).exists()


def read_boot_state(state_dir: str | Path) -> BootState:
    """Read the boot state, refusing to trust a prior READY after a crash."""

    directory = Path(state_dir)
    if has_alert_in_progress(directory):
        return BootState.UNCERTAIN
    path = directory / BOOT_FILE
    if not path.exists():
        return BootState.UNCERTAIN
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return BootState(str(payload.get("state", "")))
    except (OSError, ValueError, json.JSONDecodeError):
        return BootState.UNCERTAIN


def pending_alert(state_dir: str | Path) -> dict[str, Any] | None:
    path = Path(state_dir) / ALERT_FILE
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


__all__ = [
    "ALERT_FILE",
    "ALERT_MARKER",
    "BOOT_FILE",
    "BootState",
    "begin_alert",
    "complete_alert",
    "has_alert_in_progress",
    "pending_alert",
    "read_boot_state",
    "write_boot_state",
]
