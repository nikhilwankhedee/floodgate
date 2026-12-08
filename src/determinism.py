"""Deterministic IDs and clocks for replay.

T-REPLAY-01 compares the alert log bytes of two runs with the same seed.  A
random UUID4 would break that, so P1 derives UUID4-shaped identifiers from a
seeded RNG.  The value is still a valid version-4 UUID (stable forever) but
reproducible.  See ``docs/adr/ADR-0005-deterministic-replay.md``.
"""

from __future__ import annotations

import random
import uuid

_UINT128 = 1 << 128


class SeededUUID4:
    """Deterministic, valid UUID4 generator."""

    def __init__(self, seed: int) -> None:
        self._rng = random.Random(seed)

    def __call__(self) -> uuid.UUID:
        value = self._rng.getrandbits(128)
        raw = bytearray(value.to_bytes(16, "big"))
        raw[6] = (raw[6] & 0x0F) | 0x40  # version 4
        raw[8] = (raw[8] & 0x3F) | 0x80  # RFC 4122 variant
        return uuid.UUID(bytes=bytes(raw))


def seeded_uuid4(seed: int, index: int) -> uuid.UUID:
    """Stable UUID4 for ``(seed, index)`` without shared generator state."""

    mixed = (int(seed) * 6364136223846793005 + int(index) * 1442695040888963407) % _UINT128
    raw = bytearray(mixed.to_bytes(16, "big"))
    raw[6] = (raw[6] & 0x0F) | 0x40
    raw[8] = (raw[8] & 0x3F) | 0x80
    return uuid.UUID(bytes=bytes(raw))


__all__ = ["SeededUUID4", "seeded_uuid4"]
