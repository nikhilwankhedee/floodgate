"""Startup supervisor: UNCERTAIN by default, READY only on evidence.

P1 artifact policy (frozen in ``docs/adr/ADR-0003-event-store-backend.md`` and
the P1 contract):

* event store and map stub: present in P1; a missing/corrupt required artifact
  blocks ``READY``.
* weights / scaler / calibration: not yet present in P1.  Their absence is
  recorded as ``CHECKSUM_SKIPPED`` and does **not** block ``READY``.  P2 will
  register them as required and their absence will block.

A stale crash marker always blocks ``READY`` and preserves pending alerts.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .state import (
    BootState,
    has_alert_in_progress,
    pending_alert,
    read_boot_state,
    write_boot_state,
)


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class ArtifactCheck:
    name: str
    path: str
    required: bool
    status: str
    sha256: str | None = None
    expected_sha256: str | None = None

    @property
    def ok(self) -> bool:
        if self.status == "CHECKSUM_SKIPPED":
            return True
        if self.status != "CHECKSUM_OK":
            return False
        return self.expected_sha256 is None or self.sha256 == self.expected_sha256

    def as_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "path": self.path,
            "required": self.required,
            "status": self.status,
            "sha256": self.sha256,
            "expected_sha256": self.expected_sha256,
        }


@dataclass(frozen=True)
class Artifact:
    name: str
    path: str | Path
    required: bool
    expected_sha256: str | None = None


class StartupSupervisor:
    def __init__(
        self,
        state_dir: str | Path,
        *,
        artifacts: Iterable[Artifact] | None = None,
        fresh_observations: bool = False,
        store: object | None = None,
        banner_path: str | Path | None = None,
    ) -> None:
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.artifacts = list(artifacts or [])
        self.fresh_observations = fresh_observations
        self.store = store
        self.banner_path = (
            Path(banner_path) if banner_path is not None else self.state_dir / "banner.txt"
        )
        self.checks: list[ArtifactCheck] = []
        self.events: list[dict[str, object]] = []

    def _log(self, event: str, **fields: object) -> None:
        payload = {"event": event, "at": _now(), **fields}
        self.events.append(payload)
        path = self.state_dir / "boot_log.ndjson"
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(payload, separators=(",", ":"), sort_keys=True) + "\n")

    def _show_banner(self, state: BootState, message: str) -> None:
        self.banner_path.parent.mkdir(parents=True, exist_ok=True)
        self.banner_path.write_text(
            f"FLOODGATE {state.value}: {message}\n", encoding="utf-8"
        )

    def verify_artifacts(self) -> list[ArtifactCheck]:
        checks: list[ArtifactCheck] = []
        for artifact in self.artifacts:
            path = Path(artifact.path)
            if not path.exists():
                status = "MISSING" if artifact.required else "CHECKSUM_SKIPPED"
                checks.append(
                    ArtifactCheck(
                        name=artifact.name,
                        path=str(path),
                        required=artifact.required,
                        status=status,
                        expected_sha256=artifact.expected_sha256,
                    )
                )
                continue
            actual = sha256_file(path)
            if artifact.expected_sha256 is not None and actual != artifact.expected_sha256:
                status = "CHECKSUM_MISMATCH"
            else:
                status = "CHECKSUM_OK"
            checks.append(
                ArtifactCheck(
                    name=artifact.name,
                    path=str(path),
                    required=artifact.required,
                    status=status,
                    sha256=actual,
                    expected_sha256=artifact.expected_sha256,
                )
            )
        self.checks = checks
        return checks

    def _required_ok(self) -> bool:
        return all(check.ok for check in self.checks if check.required)

    def boot(self) -> BootState:
        """Run the boot sequence and return the resulting state."""

        write_boot_state(self.state_dir, BootState.UNCERTAIN, reason="boot-start")
        self._log("BOOT_START")

        if has_alert_in_progress(self.state_dir):
            pending = pending_alert(self.state_dir)
            self._log("BOOT_FAILURE", reason="STALE_ALERT_MARKER", pending=pending)
            self._show_banner(
                BootState.UNCERTAIN,
                "previous process died mid-alert; pending alert preserved; operator clear required",
            )
            write_boot_state(
                self.state_dir,
                BootState.UNCERTAIN,
                reason="STALE_ALERT_MARKER",
            )
            return BootState.UNCERTAIN

        self.verify_artifacts()
        for check in self.checks:
            self._log("ARTIFACT_CHECK", **check.as_dict())

        if not self._required_ok():
            failed = [check.name for check in self.checks if check.required and not check.ok]
            self._log("BOOT_FAILURE", reason="ARTIFACT_CHECK_FAILED", failed=failed)
            self._show_banner(
                BootState.UNCERTAIN,
                f"artifact check failed: {', '.join(failed)}",
            )
            write_boot_state(
                self.state_dir, BootState.UNCERTAIN, reason="ARTIFACT_CHECK_FAILED"
            )
            return BootState.UNCERTAIN

        if not self.fresh_observations:
            self._log("BOOT_UNCERTAIN", reason="NO_FRESH_OBSERVATIONS")
            self._show_banner(
                BootState.UNCERTAIN, "waiting for fresh observations; fail-safe active"
            )
            write_boot_state(
                self.state_dir, BootState.UNCERTAIN, reason="NO_FRESH_OBSERVATIONS"
            )
            return BootState.UNCERTAIN

        self._log("BOOT_READY")
        self._show_banner(BootState.READY, "checksums pass and fresh observations arrived")
        write_boot_state(self.state_dir, BootState.READY, reason="READY")
        return BootState.READY

    def reload_state(self) -> BootState:
        return read_boot_state(self.state_dir)

    def is_duplicate_alert(self, alert_id: object) -> bool:
        """True when the alert id is already durable; never re-fire it."""

        if self.store is None:
            return False
        has_alert = getattr(self.store, "has_alert", None)
        return bool(has_alert(alert_id)) if callable(has_alert) else False


__all__ = [
    "Artifact",
    "ArtifactCheck",
    "StartupSupervisor",
    "sha256_file",
]
