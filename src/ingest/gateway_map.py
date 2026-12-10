"""Station-to-gateway mapping for replay provenance (ADR-0008, S9-FIX).

The replay fixtures carry one row per station-hour but no ``gateway_id``. The
reliability layer needs that provenance to detect common-mode outages: two
unavailable members of one gateway are a correlated event, not independent
evidence. This module is the single source of truth for the mapping.

Groupings follow ADR-0008:

* Rajghat (anchor) has its own gateway.
* Jamsholaghat and Ghatsila share the downstream gateway; ADR-0009 found them
  co-missing in the hero window, so they are correlated witnesses.
* Jamshedpur has its own mid-chain gateway.
* Adityapur and Saraikela share the upstream gateway; that is compound_003's
  ``correlated_gateway`` target.
* Any other station gets a unique ``unknown`` gateway so it never joins a known
  correlated pair by accident.
"""

from __future__ import annotations

GATEWAY_BY_DEVICE: dict[str, str] = {
    "cwc-subarnarekha-rajghat": "gw-suvernarekha-anchor-01",
    "cwc-subarnarekha-jamsholaghat": "gw-suvernarekha-downstream-01",
    "cwc-subarnarekha-ghatsila": "gw-suvernarekha-downstream-01",
    "cwc-subarnarekha-jamshedpur": "gw-suvernarekha-mid-01",
    "cwc-subarnarekha-adityapur": "gw-subernarekha-upstream-02",
    "cwc-subarnarekha-saraikela": "gw-subernarekha-upstream-02",
    # ADR-0022 synthetic fixture.  upstream-01/02 share gw-up-01 so the
    # correlated outage is a genuine common-mode event; every other station has
    # its own gateway so it cannot join that outage by accident.
    "synth-primary": "gw-up-03",
    "synth-redundant-01": "gw-down-01",
    "synth-redundant-02": "gw-down-02",
    "synth-upstream-01": "gw-up-01",
    "synth-upstream-02": "gw-up-01",
    "synth-upstream-03": "gw-up-02",
}


def gateway_for(device_id: str) -> str:
    """Return the gateway id for ``device_id`` (unique ``unknown`` fallback)."""

    key = str(device_id)
    return GATEWAY_BY_DEVICE.get(key, f"gw-suvernarekha-unknown-{key}")


__all__ = ["GATEWAY_BY_DEVICE", "gateway_for"]
