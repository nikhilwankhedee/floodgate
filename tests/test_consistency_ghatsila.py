"""S8 A.2: an unknown-threshold witness must not spuriously trip consistency.

Ghatsila has 1.0% coverage and no warning threshold in ADR-0009. Here it has a
single 5.0 m reading, so it cannot supply a comparable rate. The gate must fire
only on the anchor-vs-Jamsholaghat pair (anchor drifting down, witness rising),
and the result must be unchanged when Ghatsila is excluded.
"""

from __future__ import annotations

from src.contracts import ReliabilityRecord, TrustTerms

ANCHOR = "cwc-subarnarekha-rajghat"
JAMSHOLAGHAT = "cwc-subarnarekha-jamsholaghat"
GHATSILA = "cwc-subarnarekha-ghatsila"

ANCHOR_THRESHOLD = 9.45
JAMSHOLAGHAT_THRESHOLD = 48.32
WINDOW = 6


def _record(seq_id: int) -> ReliabilityRecord:
    return ReliabilityRecord(
        seq_id=seq_id,
        trust=1.0,
        trust_terms=TrustTerms(
            freshness=1.0,
            range_ok=True,
            stuck=False,
            residual_ok=True,
            calibration_ok=True,
        ),
        availability_mask=True,
        age_seconds_monotonic=0.0,
        imputed=False,
        stale=False,
        common_mode_state="CLEAR",
    )


def _histories() -> dict[str, list[float | None]]:
    anchor = [10.0 - 0.03 * hour for hour in range(WINDOW + 1)]
    witness = [
        30.0 + 0.01 * JAMSHOLAGHAT_THRESHOLD * hour for hour in range(WINDOW + 1)
    ]
    return {
        ANCHOR: anchor,
        JAMSHOLAGHAT: witness,
        GHATSILA: [5.0],
    }


def _records() -> dict[str, ReliabilityRecord]:
    return {
        ANCHOR: _record(1),
        JAMSHOLAGHAT: _record(2),
        GHATSILA: _record(3),
    }


def test_ghatsila_unknown_threshold_does_not_trip_consistency() -> None:
    from src.ess.consistency import cross_sensor_consistency

    group_map = {
        ANCHOR: "PRIMARY",
        JAMSHOLAGHAT: "REDUNDANT",
        GHATSILA: "REDUNDANT",
    }
    thresholds = {
        ANCHOR: ANCHOR_THRESHOLD,
        JAMSHOLAGHAT: JAMSHOLAGHAT_THRESHOLD,
    }

    with_ghatsila = cross_sensor_consistency(
        _records(),
        _histories(),
        group_map,
        window_hours=WINDOW,
        tolerance=0.005,
        thresholds=thresholds,
    )
    assert with_ghatsila == 0.0

    # Same pair without Ghatsila must give the identical result.
    records = {ANCHOR: _record(1), JAMSHOLAGHAT: _record(2)}
    group_without = {ANCHOR: "PRIMARY", JAMSHOLAGHAT: "REDUNDANT"}
    without_ghatsila = cross_sensor_consistency(
        records,
        {
            ANCHOR: _histories()[ANCHOR],
            JAMSHOLAGHAT: _histories()[JAMSHOLAGHAT],
        },
        group_without,
        window_hours=WINDOW,
        tolerance=0.005,
        thresholds=thresholds,
    )
    assert without_ghatsila == with_ghatsila == 0.0

    # With no witness at all the gate cannot fire; this shows the 0.0 above is
    # driven by the anchor-vs-Jamsholaghat pair, not by the sparse Ghatsila row.
    anchor_only = cross_sensor_consistency(
        {ANCHOR: _record(1)},
        {ANCHOR: _histories()[ANCHOR]},
        {ANCHOR: "PRIMARY"},
        window_hours=WINDOW,
        tolerance=0.005,
        thresholds=thresholds,
    )
    assert anchor_only == 1.0
