# src/fusion

**Single responsibility:** Fuse trusted, available observations with masked-mean
fusion. `HuberMean` is an ablation only. It must not use cross-sensor consensus
as independent evidence when the common-mode state is not `CLEAR`.

**ICD boundary:** consumes ICD-2 `ReliabilityRecord`s; emits a fused observation
for `src/forecast` and `src/ess`.

**Failure states:** `FUSED | NO_INDEPENDENT_EVIDENCE`.

**P0 status:** README only. No implementation.