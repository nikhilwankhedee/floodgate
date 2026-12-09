# src/ess

Evidence Sufficiency Score for the Arm 2 abstain gate. ESS is an **operational
proxy**, not a Gramian and not a probability: `coverage x freshness x health x
independence`, with cross-sensor consistency as a **hard gate** (any directional
disagreement zeroes ESS rather than grading it down). Coverage is risk-weighted
by the ADR-0008 station role (PRIMARY 1.0, REDUNDANT 0.5, UPSTREAM 0.3). It does
**not** forecast, fuse channels, calibrate, or choose an action; it only tells
Arm 2 whether the evidence is sufficient. Because ADR-0002 C-6 leaves the HIGH
regime UNDERSAMPLED, any ESS reported for a high-flow cycle must carry that
calibration caveat in the EACM. Inputs are `ReliabilityRecord` maps plus the
independence/common-mode maps from `src.reliability.service.evaluate`; output is
`(ess, ess_terms)` from `src.ess.score.compute_ess`.
