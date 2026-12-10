# FloodGate — Fault Manifest Schema

Every fault scenario is a file in manifests/. No demo improvisation. All runs
are seeded, frozen, and replayable.

## Schema

{
  "manifest_id": "string, unique, e.g. compound-001",
  "seed": "int",
  "start_event_time": "ISO-8601 with offset",
  "end_event_time": "ISO-8601 with offset",
  "faults": [
    {
      "type": "random_dropout | correlated_gateway | stale_hold | noise | drift_bias | compound",
      "nodes": ["device_id", ...],
      "severity": "partial | full",
      "params": { ... type-specific ... }
    }
  ],
  "rain_scenario": "none | light_cached | heavy_cached | nowcast_hold",
  "data_version": "string, e.g. cwc-nwdp-2026-11-20",
  "notes": "string"
}

## Type-specific params

random_dropout:      { "drop_prob": float [0,1], "independent": true }
correlated_gateway:  { "gateway_id": string, "affected_nodes": [device_id,...] }
stale_hold:          { "hold_hours": float }
noise:               { "sigma": float, "distribution": "gaussian" }
drift_bias:          { "slope_per_hr": float, "start_offset": float }
primary_dropout:     { "window_hours": [start_hour, end_hour] }   (ADR-0022)
compound:            combination of the above entries in one faults array

Any fault may also carry ``"window_hours": [start_hour, end_hour]`` to restrict
it to a sub-window relative to the manifest start. When omitted the whole
manifest window is used (pre-S10 behaviour). ``primary_dropout`` is a contiguous
declared anchor outage used only by the ADR-0022 synthetic fixture.

## Required manifests (authored in P0)

manifests/random_001.json
manifests/correlated_001.json
manifests/stale_001.json
manifests/noise_001.json
manifests/drift_001.json
manifests/compound_001.json   <-- hero scenario

compound_001 content requirement: heavy-rain forcing + shared gateway outage on
two upstream nodes + one drifting mid-catchment gauge + one stale upstream gauge.
This is the manifest referenced by T-COMPOUND-01 and the hero demo.

## Validation

A JSON-schema validation test must pass for all six manifests. Unknown fault
types are rejected. Missing required fields are rejected. The compound manifest
must contain at least one correlated_gateway entry and at least one drift_bias
entry and at least one stale_hold entry.
