"""Optional two-cycle hysteresis on the action decision (ADR-0015).

Default OFF. When enabled, a state transition is confirmed only after two
consecutive cycles on the same side; the previous action is held in between.
"""

from __future__ import annotations

HYSTERESIS_ENABLED = False


class Hysteresis:
    """Two-cycle confirmation state machine, off by default."""

    def __init__(self, enabled: bool | None = None) -> None:
        self.enabled = HYSTERESIS_ENABLED if enabled is None else bool(enabled)
        self.state = False
        self._streak = 0

    def update(self, observed: bool) -> bool:
        observed = bool(observed)
        if not self.enabled:
            self.state = observed
            return self.state
        if observed == self.state:
            self._streak = 0
            return self.state
        self._streak += 1
        if self._streak >= 2:
            self.state = observed
            self._streak = 0
        return self.state

    def reset(self) -> None:
        self.state = False
        self._streak = 0


__all__ = ["HYSTERESIS_ENABLED", "Hysteresis"]
