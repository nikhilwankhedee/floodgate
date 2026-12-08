"""Truth labels.  Applies ADR-0002 C-5 to a stage series.

A label is ``{event_time, truth}`` where ``truth`` is one of
``flood | no_flood | unknown``.  ``unknown`` is assigned whenever the reference
gauge has no valid reading for that hour: missing is not zero, and missing is
not safe.
"""

from __future__ import annotations

from .episodes import (
    Episode,
    Label,
    Truth,
    detect_episodes,
    labels_for_hours,
    summarize,
)

__all__ = [
    "Episode",
    "Label",
    "Truth",
    "detect_episodes",
    "labels_for_hours",
    "summarize",
]
