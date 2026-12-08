"""Test-support crash harness for T-RESTART-01.

Writes a ``READY`` boot state, begins an alert (durable marker), then blocks.
The test kills it with ``SIGKILL``/``TerminateProcess``; the marker survives and
``read_boot_state`` must return ``UNCERTAIN`` on the next start.

This module is not production code.
"""

from __future__ import annotations

import argparse
import time
import uuid
from pathlib import Path

from .state import begin_alert, complete_alert, write_boot_state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-dir", required=True)
    parser.add_argument("--crash-at", default="mid-alert", choices=["mid-alert", "clean"])
    args = parser.parse_args(argv)

    state_dir = Path(args.state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    alert_id = uuid.uuid4()

    write_boot_state(state_dir, "READY", reason="crash-harness")

    if args.crash_at == "clean":
        complete_alert(state_dir)
        return 0

    # Durable evidence that we died between choosing and completing the alert.
    begin_alert(
        state_dir,
        alert_id,
        action="WARNING",
        reason="HARD_RULE_TRIGGERED",
        note="T-RESTART-01 crash harness",
    )

    # Block until the test kills this process without cleanup.
    time.sleep(300)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
