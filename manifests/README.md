# manifests

**Single responsibility:** Hold the six frozen fault manifests. No demo
improvisation: every replay uses a file from this directory.

**ICD boundary:** `FaultManifest` (ICD schema in
`docs/FAULT_MANIFEST_SCHEMA.md`) -> replay/fault injector.

**P0 status:** `random_001.json`, `correlated_001.json`, `stale_001.json`,
`noise_001.json`, `drift_001.json`, `compound_001.json` (hero).