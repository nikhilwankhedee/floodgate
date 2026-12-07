# FloodGate — Frozen Architecture

## One-paragraph architecture

One laptop. One fixed catchment. One append-only event store. One plain GRU
(graph GRU is an ablation). One Evidence Sufficiency Score (ESS). One calibrated
upper bound. One cost-sensitive decision with abstention. One fail-safe hard rule
that can fire the buzzer without asking the ML anything. One FastAPI server that
serves a static map and a small HTML dashboard. One local buzzer. One JSONL
replay log. No cloud, no MQTT, no PyG, no MAPIE, no React, no Docker. Everything
runs on localhost, survives kill -9, survives network-off, and produces identical
alerts on identical replay.

## Component diagram (authoritative)

LOCAL INPUTS (versioned, cached): rainfall series, stage/flow series, static
terrain, river topology, risk-map layer.

OFFLINE EDGE COMPUTER:
  [1]  Ingest + schema validation         -> [2]  Append-only event store
  [3]  QC rules (range, stuck, spike, drift, stale, delay)  -- no learned detector in MVP
  [4]  Reliability layer: trust r in [0,1] (heuristic, NOT probability);
       availability masks; common-mode state (HARD switch); imputation cap r<=r_imp; stale cap
  [5]  Masked-mean fusion (HuberMean = ablation)
  [6]  Forecast head: PLAIN GRU (Graph GRU = ablation). Baselines shipped alongside:
       persistence, historical-avg, ridge, XGBoost
  [7]  Rolling split-conformal upper bound U_{t+h} (custom, ~30 lines); regime bins if samples permit
  [8]  ESS (operational proxy): coverage x freshness x health x INDEPENDENCE;
       risk-weighted; NOT Gramian; feeds abstain gate
  [9]  FAIL-SAFE HARD RULE: threshold + rate-of-rise; independent of ML; can escalate
       to EMERGENCY + buzzer
  [10] Cost-sensitive policy + abstain: NO_WARNING / ADVISORY / WARNING / EMERGENCY /
       ABSTAIN. Hysteresis DEFAULT OFF. Abstain if ESS < ESS_min or all anchors unavailable.
  [11] Local UI (FastAPI + static map + evidence panel)
  [12] Buzzer/LED/display (USB)
  [13] Append-only event log + replay queue + idempotent sync
  [14] Optional GSM/SMS (post-demo only, labeled)
  [15] Startup supervisor: boots to UNCERTAIN on cold start / lost state / load failure

## ICD-1 — Sensor ingest -> event store
Fields: seq_id (uint64, monotonic per device), device_id, source_version, variable
(stage|flow|rainfall|level), unit (m|m3/s|mm/hr|mm/day), value (float64|null),
event_time (ISO-8601 with offset), arrival_time (ISO-8601 with offset),
ingest_time (ISO-8601 monotonic-derived), clock_quality (GOOD|DEGRADED|UNKNOWN),
schema_version.
Invariants: append-only; seq_id strictly increasing per device_id; value=null
permitted and preserved (missing is NOT zero); unknown unit -> quality=UNKNOWN,
not rejection.

## ICD-2 — Reliability layer -> fusion
Fields: seq_id (echo), trust (float [0,1] — heuristic weight, NOT a probability),
trust_terms {freshness, range_ok, stuck, residual_ok, calibration_ok},
availability_mask (bool), age_seconds_monotonic (float64), imputed (bool),
stale (bool), common_mode_state (CLEAR|SUSPECT|CONFIRMED).
Invariants: imputed=true => trust <= r_imp; stale=true => trust <= r_stale;
common_mode_state != CLEAR => cross-sensor consistency MUST NOT be used as
independent evidence (hard switch).

## ICD-3 — Forecaster -> calibration -> decision
Fields: issue_time, target_node, horizon_steps, y_hat, upper_bound_U, alpha,
calibration_regime (LOW|NORMAL|HIGH|UNDERSAMPLED), ess, ess_terms {coverage,
freshness, health, independence}, evidence_state (SUFFICIENT|DEGRADED|INSUFFICIENT),
model_id, model_version.
Invariants: upper_bound_U present only if calibration regime has >= N_min
residuals, else null and evidence_state=INSUFFICIENT; ess_terms always reported.

## ICD-4 — Decision -> alert + log + sync queue
Fields: alert_id (uuid v4, stable forever), seq_range [start_seq, end_seq],
action (NO_WARNING|ADVISORY|WARNING|EMERGENCY|ABSTAIN), reason (string enum),
supporting_sensors (list of device_id), map_version, issued_at, evidence_snapshot
{ess, ess_terms, U, y_hat}, hard_rule_fired (bool), ack_state (PENDING|ACKED|NONE).
Invariants: every alert written to append-only log BEFORE any UI/SMS/buzzer action
(log-first, alert-second); alert_id never changes; sync uses
(device_id, seq_start, seq_end, content_hash) with range ACKs; dedupe by
(device_id, seq_id); conflicts keep both and mark later-arriving as duplicate.

## Module failure states
1 Ingest: REJECTED | UNKNOWN_UNIT | OK
2 Event store: WRITE_FAILED | FSYNC_FAILED | OK
3 QC: per-feature flags; no global state
4 Reliability: TRUSTED | DEGRADED | STALE | UNAVAILABLE | COMMON_MODE_SUSPECT
5 Fusion: FUSED | NO_INDEPENDENT_EVIDENCE
6 Forecaster: OK | MODEL_LOAD_FAILED | LEAK_GUARD_TRIPPED
7 Calibration: CALIBRATED | UNDERSAMPLED | STALE_BUFFER
8 ESS: SUFFICIENT | DEGRADED | INSUFFICIENT
9 Fail-safe rule: IDLE | TRIGGERED
10 Decision policy: emits exactly one action every cycle
11 UI: DEGRADED_UI (must never block alerting)
12 Local alarm: ALARM_OK | ALARM_FAILED (logged, not silent)
13 Event log + sync: QUEUED | SYNCED | CONFLICT_KEPT_BOTH
14 GSM/SMS: OPTIONAL_DISABLED | SENT | FAILED
15 Startup supervisor: UNCERTAIN (default) | READY (only after checksums pass)

## Startup and recovery
Boot: (1) set state=UNCERTAIN; (2) load event store, verify seq continuity per
device, report gaps; (3) load weights, scaler, calibration buffer, map bundle,
each with checksum; (4) if any load fails -> stay UNCERTAIN, activate fail-safe
rule, log BOOT_FAILURE, show banner; (5) if all succeed -> start ingest, activate
GRU path, keep fail-safe rule active; (6) transition UNCERTAIN -> READY only when
fresh observations arrive and ESS >= ESS_min.
Crash / kill -9: replay from last durable seq; alert logged but not ACKed stays
PENDING; never re-fire a high-confidence alert for an already-logged alert_id.
Network-off: no code path calls the network. Tested under loopback-only.
Lost state / corrupt store: boot to UNCERTAIN, fail-safe active, banner shown,
operator clears manually.

## Cut list (not in MVP)
PyTorch Geometric, MQTT + Mosquitto, MAPIE, Docker Compose, LSTM, camera,
full observability Gramian, full physics penalty (ablation only), React/Vite/
Tailwind/MapLibre SPA, LoRa/Zigbee, GSM as dependency.
