"""FloodGate P1 configuration.

Only the Arm 0 (threshold + rate-of-rise) constants live here.  There is no
model configuration, no calibration configuration, and no reliability/ESS
configuration in P1.

The anchor thresholds are the verified Rajghat_1 levels recorded in
``docs/DATA_FEASIBILITY.md`` / ``docs/adr/ADR-0002-conventions.md``:

* warning level 9.45 m
* danger level  10.36 m

The rate-of-rise limit is a P1 engineering assumption, frozen in
``docs/adr/ADR-0006-arm0-thresholds.md``.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class StationConfig:
    """Arm 0 station configuration."""

    device_id: str
    station_name: str
    warning_m: float
    danger_m: float
    stage_threshold_m: float
    rise_threshold_m_per_h: float
    window_hours: float


ANCHOR = StationConfig(
    device_id="cwc-subarnarekha-rajghat",
    station_name="Rajghat_1",
    warning_m=9.45,
    danger_m=10.36,
    # Arm 0 fires at the warning level: a warning is the actionable event.
    stage_threshold_m=9.45,
    rise_threshold_m_per_h=0.30,
    window_hours=1.0,
)

# CWC station name -> device_id used by manifests/*.json and the replay
# fixtures.  Six of these follow the manifest node spelling (notably
# ``saraikela``) rather than ADR-0002 C-3's literal slug for
# "Saraikela Rd. Bridge"; the alias resolver in src/faults reconciles them.
STATION_DEVICE_IDS: dict[str, str] = {
    "Rajghat_1": "cwc-subarnarekha-rajghat",
    "Adityapur": "cwc-subarnarekha-adityapur",
    "Saraikela Rd. Bridge": "cwc-subarnarekha-saraikela",
    "Chandil Dam": "cwc-subarnarekha-chandil-dam",
    "Jamshedpur": "cwc-subarnarekha-jamshedpur",
    "Ghatsila": "cwc-subarnarekha-ghatsila",
    "Jamsholaghat": "cwc-subarnarekha-jamsholaghat",
}

HERO_STATIONS: tuple[str, ...] = (
    "Rajghat_1",
    "Adityapur",
    "Saraikela Rd. Bridge",
    "Chandil Dam",
    "Jamshedpur",
    "Ghatsila",
    "Jamsholaghat",
)

# ADR-0007 hero window, half-open ``[start, end)`` in IST (+05:30).  The P0
# window 2024-09-16..19 is retired as the hero window; see
# ``docs/adr/ADR-0007-hero-window.md``.  All P1 manifests and the derived replay
# must use this window so the fault class is the only changing variable.
HERO_WINDOW_START = "2024-09-17T00:00:00+05:30"
HERO_WINDOW_END = "2024-09-21T00:00:00+05:30"

# Retained only for the pre-ADR-0007 evidence archive and the investigation
# script; never use these for a new P1 run.
RETIRED_HERO_WINDOW_START = "2024-09-16T00:00:00+05:30"
RETIRED_HERO_WINDOW_END = "2024-09-20T00:00:00+05:30"


def load_manifest(path: str | Path) -> dict[str, Any]:
    """Load a fault manifest as a plain dict (schema validation is elsewhere)."""

    return json.loads(Path(path).read_text(encoding="utf-8"))


def git_commit(default: str = "UNKNOWN") -> str:
    """Return the current commit hash, or ``default`` outside a work tree."""

    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return default
    if result.returncode != 0:
        return default
    return result.stdout.strip() or default


def anchor_dict() -> dict[str, Any]:
    """Serialisable snapshot of the anchor config for result files."""

    return asdict(ANCHOR)
