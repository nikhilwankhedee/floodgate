# tests/faults

**Single responsibility:** Hold fault-injection replay fixtures, crash/kill -9
workers, and manifest-driven scenario helpers used by the safety tests. This is
test support, not production code.

**ICD boundary:** consumes `FaultManifest` and `SensorRecord`; must not create a
second event-store implementation.

**P0 status:** README only until the red safety tests need helpers. No model code.