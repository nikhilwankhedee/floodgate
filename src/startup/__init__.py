"""Startup supervisor and boot-state marker handling.

Boot default is ``UNCERTAIN``.  ``READY`` requires checksum-valid artifacts and
fresh observations.  A stale ``alert_in_progress.marker`` from a kill -9 forces
``UNCERTAIN`` even if the last written state said ``READY``.
"""

from __future__ import annotations

from .state import (
    ALERT_MARKER,
    BOOT_FILE,
    BootState,
    begin_alert,
    complete_alert,
    has_alert_in_progress,
    read_boot_state,
    write_boot_state,
)
from .supervisor import ArtifactCheck, StartupSupervisor

__all__ = [
    "ALERT_MARKER",
    "BOOT_FILE",
    "ArtifactCheck",
    "BootState",
    "StartupSupervisor",
    "begin_alert",
    "complete_alert",
    "has_alert_in_progress",
    "read_boot_state",
    "write_boot_state",
]
