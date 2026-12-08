# ADR-0008 — Anchor evidence stations and manifest fault targets

- **Status:** ACCEPTED
- **Date:** 2026-12-08
- **Scope:** every `manifests/*.json` used by P1 and P2, and the station roles the
  P2 evidence/reliability layer will consume.
- **Related:** `docs/DATA_FEASIBILITY.md` §2/§6/§7,
  `docs/adr/ADR-0004-labels-and-eacm.md`,
  `docs/adr/ADR-0007-hero-window.md`,
  `manifests/compound_001.json`, `manifests/compound_002.json`,
  `tests/test_manifests.py`.

## Context

P1-FIX ISSUE 2 found that all six P1 manifests faulted only far-upstream
stations (Adityapur, Saraikela, Chandil Dam, Ghatsila, Jamshedpur,
Jamsholaghat) and never the anchor. Because Arm 0 is anchor-only, its EACM was
byte-for-byte invariant across fault classes (E-0017 RISK). That baseline cannot
show whether a fault class is harder than another, and it does not exercise the
evidence stations a P2 reliability/ESS layer will actually use.

This ADR defines the station roles and the manifest rules. It does **not**
implement reliability, ESS, fusion, calibration or abstention; those remain P2
and are forbidden in P1.

## Station roles

The verified CWC 2021-2025 set is the only station source. A manifest node must
resolve to a `device_id` in that set; no fabricated stations are allowed.

| Station | `device_id` | Role | Evidence note |
| --- | --- | --- | --- |
| Rajghat_1 | `cwc-subarnarekha-rajghat` | **Anchor / truth timer** | 20,019 rows, 3.80-11.05 m, 0 zeros, 0 negatives. Never faulted. Truth = warning exceedance (ADR-0004). |
| Jamsholaghat | `cwc-subarnarekha-jamsholaghat` | **Primary redundant evidence** | Nearest upstream main-stem gauge. 8 warning episodes; crosses warning on the same days as Rajghat in 2024-09 and 2025-07. Has 4 impossible negatives, so QC is required. |
| Ghatsila | `cwc-subarnarekha-ghatsila` | **Secondary redundant evidence** | Mid-chain gauge between Jamshedpur and Jamsholaghat. Co-moves with the anchor during the 2024-09 flood; not a truth source. |
| Jamshedpur | `cwc-subarnarekha-jamshedpur` | **Coarse redundant witness / QC control** | Far upstream. Contaminated: 3 impossible negatives and long flat plateaus at 127.58/128.6 m. Never trusted alone. |
| Adityapur | `cwc-subarnarekha-adityapur` | **Upstream driver** | Inflow/context station; not independent evidence of the anchor's current state. |
| Saraikela Rd. Bridge | `cwc-subarnarekha-saraikela` | **Upstream driver** | Inflow/context station. |
| Chandil Dam | `cwc-subarnarekha-chandil-dam` | **Upstream reservoir driver** | Reservoir datum (174.91-802.49 m), not a river-stage threshold gauge. Context only. |
| downstream independent gauge | *none verified* | **Missing** | The verified CWC set has no main-stem gauge downstream of Rajghat_1; Rajghat_1 is the terminal main-stem gauge in the `DATA_FEASIBILITY.md` §2 chain. PENDING-P2 if a downstream confirmation source is required. |

### Definitions

- **Anchor:** `Rajghat_1`; it defines truth and is never a fault target.
- **Redundant evidence station:** a station whose stage co-moves with the
  anchor's state and could independently witness the same flood. Primary:
  Jamsholaghat, Ghatsila. Coarse: Jamshedpur.
- **Upstream driver:** a station that explains inflow but does not directly
  witness the anchor's current stage. Adityapur, Saraikela, Chandil Dam.

## Manifest rules

1. **The anchor is never faulted.** `cwc-subarnarekha-rajghat` must not appear in
   any manifest's `nodes` or `params.affected_nodes`. This is enforced by
   `tests/test_manifests.py` and `tests/test_faults.py`.
2. **`compound_001`** must fault at least one redundant evidence station, at
   least one upstream station, and include one `drift_bias` on a third station
   distinct from the correlated/stale targets.
3. **`compound_002`** is the second hero scenario: a correlated gateway outage of
   **both primary redundant evidence stations** (Jamsholaghat + Ghatsila) while
   the anchor is present and a real flood is occurring. Supporting faults are
   allowed only if they do not touch the anchor.
4. **`correlated_001`, `stale_001`, `drift_001`** must fault redundant evidence
   stations, not only upstream drivers. `random_dropout` and `noise` remain
   class-level controls and may keep their existing nodes.
5. Every manifest uses the ADR-0007 window. A manifest/window mismatch is a
   validation failure.

## Manifest changes

| Manifest | Fault targets | Rule satisfied |
| --- | --- | --- |
| `compound_001` | correlated: Adityapur + Saraikela (upstream); stale: Jamsholaghat (redundant); drift: Ghatsila (third station, redundant) | ≥1 redundant, ≥1 upstream, drift on a third station |
| `compound_002` | correlated: Jamsholaghat + Ghatsila (both primary redundant); drift: Jamshedpur (coarse witness); stale: Adityapur (upstream) | second hero: both primary redundant witnesses lost while the anchor is present |
| `correlated_001` | correlated: Adityapur + Saraikela + Jamsholaghat + Ghatsila | upstream + redundant common-mode outage |
| `stale_001` | stale: Jamsholaghat + Ghatsila | redundant evidence stations |
| `drift_001` | drift: Ghatsila + Jamsholaghat | redundant evidence stations |
| `random_001` | unchanged nodes; ADR-0007 window | class-level control |
| `noise_001` | unchanged nodes; ADR-0007 window | class-level control |

`compound_002` keeps the frozen compound triad (correlated_gateway, drift_bias,
stale_hold) so it passes the existing `FaultManifest` contract; the correlated
outage of both primary redundant witnesses is its central scenario.

## PENDING-P2

The following cannot be finalized until the P2 evidence/fusion topology is
known. They are recorded here and marked `PENDING-P2` in the affected manifest
notes:

1. Exact redundancy weights and independence terms for the P2 ESS/reliability
   layer (forbidden in P1).
2. Whether Jamshedpur is usable as a redundant witness after QC, or only as a
   QC/negative control.
3. A verified downstream/estuary gauge for independent confirmation; none exists
   in the current CWC set.
4. The P2 abstain/reliability policy when both primary redundant witnesses are
   lost but the anchor is present.
5. Final tuning of `compound_002`'s supporting drift/stale nodes once the P2
   topology is known.

## Consequences

- P1 Arm 0 remains anchor-only, so the ADR-0007 re-run is still expected to be
  invariant across fault classes. That is recorded as E-0019 RISK, not hidden.
- The manifests now stress the evidence a P2 reliability/ESS layer will consume,
  so P2 can test whether compound failure is harder than single-class failure.
- The anchor-untouched property is a permanent manifest invariant; any future
  manifest that faults Rajghat_1 is invalid by construction.
