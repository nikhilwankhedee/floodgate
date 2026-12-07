# src/forecast

**Single responsibility:** Produce the short-horizon forecast. The plain GRU is
the shipping default; persistence, historical-average, ridge, and XGBoost are
baselines; the graph GRU is an ablation only. No future rainfall, future labels,
or post-event corrections may enter a feature.

**ICD boundary:** ICD-3 — `ForecastRecord` -> calibration/decision. Emits
`issue_time`, `target_node`, `horizon_steps`, `y_hat`, and model provenance.

**Failure states:** `OK | MODEL_LOAD_FAILED | LEAK_GUARD_TRIPPED`.

**P0 status:** README only. No model code.