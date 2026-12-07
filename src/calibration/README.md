# src/calibration

**Single responsibility:** Maintain the rolling split-conformal residual buffer
and produce the calibrated upper bound `U_{t+h}` with regime bins where sample
size permits. No MAPIE.

**ICD boundary:** ICD-3 — adds `upper_bound_U`, `alpha`, and
`calibration_regime` to the `ForecastRecord`. If residuals are below N_min, the
regime is `UNDERSAMPLED`, `upper_bound_U` is null, and evidence is
`INSUFFICIENT`.

**Failure states:** `CALIBRATED | UNDERSAMPLED | STALE_BUFFER`.

**P0 status:** README only. No implementation.