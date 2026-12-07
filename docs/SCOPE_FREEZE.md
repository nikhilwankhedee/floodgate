# FloodGate — Scope Freeze

**Project:** FloodGate (repo codename `floodgate`)
**Tagline:** an offline flood-warning system that knows when it doesn't know
**Paper title:** "FloodGate: evidence-conditioned, offline flood warning with
abstention under compound sensor failure"
**Event:** CMR Hackfest 4.0, PS #10 — Intelligent Flood Prediction
**Frozen on:** P0 kickoff. No decision below may be changed without an ADR that
references this file and is approved by the CTO.

## Frozen decisions D1–D12

| ID | Decision | Value | Reversibility |
|----|----------|-------|---------------|
| D1 | Catchment | One fixed Indian catchment with a confirmed downloadable CWC/NWDP stage series. If none is confirmed by hour 6, pivot to a rainfall + INDOFLOODS policy-replay demonstrator and relabel all claims. | Pivot gate at hour 6. |
| D2 | Data resolution | Whatever the confirmed series supports. Daily is acceptable. Hourly preferred. Minute-scale flash-flood claims are prohibited unless sub-daily rainfall and sub-daily event labels both exist. | Locked at Scope Freeze. |
| D3 | Hardware demo | Laptop-only edge computer. USB buzzer + local display for alarms. No Pi, no LoRa, no GSM during the demo. GSM/SMS shown only as opportunistic after a link is restored, clearly labeled. | Locked. |
| D4 | Frontend | No React/Vite/Tailwind/MapLibre SPA. FastAPI + server-rendered HTML + static offline map (PNG overlay or bundled tiles). Minimal JS. | Locked. |
| D5 | Cost matrix | Placeholder c_FN : c_FP : c_A = 100 : 10 : 1, explicitly labeled unvalidated, with a sensitivity sweep reported in results. | Locked as placeholder. |
| D6 | Graph GRU | Ablation only. Plain GRU ships. Graph GRU runs only if hours permit and only if its ablation is positive. | Locked. |
| D7 | Observability naming | "Observability" renamed "Evidence Sufficiency Score (ESS)" in all user-facing text, diagrams, paper, and code identifiers. Formal Gramian not implemented; documented as future work. | Locked. |
| D8 | MVP dependency cuts | MQTT, PyTorch Geometric, MAPIE, Docker Compose, LSTM, camera input are cut. Hand-rolled adjacency if graph ablation runs. Custom ~30-line rolling split-conformal. Native local services. GRU only. No camera. | Locked. |
| D9 | Tree baseline | XGBoost retained as the single tree baseline. Scikit-learn ridge, persistence, historical average also retained. | Locked. |
| D10 | Fail-safe rule | Threshold + rate-of-rise -> buzzer runs in parallel with the ML decision policy and can fire independently. Never cut. | Locked. |
| D11 | Startup state | Cold start, reboot, lost state, or failed model load -> boot to UNCERTAIN. Never NO_WARNING. | Locked. |
| D12 | Deterministic replay | Seeded RNG, frozen weights, frozen scaler, frozen calibration buffer, frozen fault manifest -> identical alert sequence. Hard acceptance test. | Locked. |

Conventions C-3, C-5, C-6, C-7, C-8, and C-9 are frozen in
`docs/adr/ADR-0002-conventions.md`.

## Resolution and pivot gate

- RESOLUTION_DECISION: recorded in docs/DATA_FEASIBILITY.md at end of P0.
- EVENT_DEFINITION: recorded in docs/DATA_FEASIBILITY.md at end of P0.
- PIVOT_DECISION: NORMAL (sub-daily) | DEMONSTRATOR (daily-only). Recorded in
  docs/DATA_FEASIBILITY.md at end of P0 and justified by recorded evidence.

> Claim: sub-daily stage forecasting with daily rainfall forcing. This does NOT support convective flash-flood nowcasting; the paper abstract and pitch must state this explicitly.

## Claim C1 (the only central claim)

Under compound sensor failure, an evidence-gated warning policy (Arm 2) reduces
the false-confidence and missed-flood cells of the Evidence-Action Confusion
Matrix relative to an ungated calibrated forecaster (Arm 1), without eliminating
useful warnings, and at a bounded lead-time cost.

All other claims are sub-claims and must appear in the Claim Ledger before use.
