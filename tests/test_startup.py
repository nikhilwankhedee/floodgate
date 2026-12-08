"""M4: startup is UNCERTAIN by default and after a crash marker."""

from __future__ import annotations

import hashlib

from src.startup import BootState, StartupSupervisor
from src.startup.state import ALERT_MARKER, write_boot_state
from src.startup.supervisor import Artifact


def _artifact(tmp_path):
    path = tmp_path / "weights.bin"
    path.write_bytes(b"floodgate")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return Artifact(name="weights", path=path, required=True, expected_sha256=digest)


def test_default_is_uncertain_without_fresh_observations(tmp_path) -> None:
    supervisor = StartupSupervisor(tmp_path / "state", artifacts=[_artifact(tmp_path)])
    assert supervisor.boot() is BootState.UNCERTAIN


def test_ready_requires_checksums_and_fresh_observations(tmp_path) -> None:
    supervisor = StartupSupervisor(
        tmp_path / "state", artifacts=[_artifact(tmp_path)], fresh_observations=True
    )
    assert supervisor.boot() is BootState.READY
    assert supervisor.reload_state() is BootState.READY


def test_checksum_mismatch_blocks_ready(tmp_path) -> None:
    artifact = Artifact(
        name="weights", path=_artifact(tmp_path).path, required=True,
        expected_sha256="0" * 64,
    )
    supervisor = StartupSupervisor(
        tmp_path / "state", artifacts=[artifact], fresh_observations=True
    )
    assert supervisor.boot() is BootState.UNCERTAIN


def test_crash_marker_outranks_prior_ready(tmp_path) -> None:
    state_dir = tmp_path / "state"
    write_boot_state(state_dir, BootState.READY)
    (state_dir / ALERT_MARKER).write_text("pending\n", encoding="utf-8")
    supervisor = StartupSupervisor(state_dir, fresh_observations=True)
    assert supervisor.boot() is BootState.UNCERTAIN
    assert (state_dir / ALERT_MARKER).exists(), "pending alert marker must be preserved"
