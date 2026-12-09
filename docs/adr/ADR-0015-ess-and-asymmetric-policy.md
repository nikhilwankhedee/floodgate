# ADR-0015 — Evidence Sufficiency Score and the asymmetric decision policy

- **Status:** ACCEPTED
- **Date:** 2026-12-09
- **Scope:** P2 S7: the ESS definition, the Arm 2 abstain gate, and the
  asymmetric WARN / NO_WARNING rules.
- **Related:** `src/ess/*`, `src/decision/arm2.py`, `src/decision/arm1.py`,
  `src/decision/cost.py`, `src/decision/hysteresis.py`, `docs/ARCHITECTURE.md`
  (ICD-3, ICD-4), `docs/VERIFICATION.md`, `docs/adr/ADR-0007-hero-window.md`,
  `docs/adr/ADR-0008-evidence-stations.md`, `docs/adr/ADR-0014-trust-constants.md`.

## Context

P1 Arm 0 emits an alert or a silence from the hard rule alone. It cannot say
"I do not know". P2 adds a calibrated forecast and a reliability layer, but a
forecast with no trustworthy evidence is not a basis for a high-confidence
silence during a flood. We need an explicit evidence score and a policy that
distinguishes "the evidence says calm" from "the evidence is too thin to say".

## Decision

### ESS definition

```
ESS = coverage x freshness x health x independence
```

with cross-sensor consistency as a **hard gate**: if consistency is 0, ESS is 0.
It is not a fifth multiplicative term.

- `coverage` — trust-weighted fraction of the configured role weight that is
  available (PRIMARY 1.0, REDUNDANT 0.5, UPSTREAM 0.3; ADR-0008 roles).
- `freshness` — mean ICD-2 `trust_terms.freshness` over available records.
- `health` — mean `1 - 0.5 * (stuck + residual_bad + calibration_bad)` over
  available records.
- `independence` — mean of the three group flags from the common-mode hard
  switch (PRIMARY / REDUNDANT / UPSTREAM).

`ESS_MIN = 0.5`. ESS is an operational proxy, not a Gramian and not a
probability.

### Why consistency is a hard gate

If consistency were multiplicative, a severe disagreement would still leave a
moderate ESS (for example 0.9 x 0.9 x 0.9 x 0.9 x 0.1 = 0.065, but a milder
disagreement could leave ESS around 0.4 and pass reasonable gates). The
compound_003 scenario requires ESS to *collapse* when the anchor drifts downward
while independent witnesses rise. A hard gate makes that collapse
unconditional: any directional contradiction zeroes ESS.

### Asymmetric policy

Arm 2 separates the two error directions:

- **WARNING** (threshold exceedance) may rest on the primary anchor alone if it
  is fresh and healthy (availability mask 1, trust >= `TRUST_MIN`, not stale,
  not stuck). Action on a possible flood does not require redundant
  corroboration.
- **NO_WARNING** (below threshold) requires `ESS >= ESS_MIN` **and** at least one
  fresh, independent witness in REDUNDANT or UPSTREAM (that group's common-mode
  state is CLEAR). Otherwise Arm 2 returns **ABSTAIN**.

Rationale: false confidence — a high-confidence NO_WARNING during a real flood —
is the catastrophic cell. A symmetric policy cannot distinguish "calm" from
"blind". Abstain is the safety valve; it is not silence.

### Drift and compound_003

ADR-0014's `DRIFT_THRESHOLD = 0.2 m/h` does **not** detect compound_003's
injected `-0.03 m/h` anchor drift: that drift is below the QC threshold and is a
sustained bias, not a spike. The cross-sensor consistency gate (ADR-0016) is the
defence. This ADR records that explicitly so no later reader assumes the QC
drift rule covers the compound case.

### Hysteresis

Default **OFF** (`HYSTERESIS_ENABLED = False`). The optional two-cycle
confirmation is implemented and tested but not enabled; it will be enabled only
if validation shows it reduces chatter without delaying a true warning.

### HIGH-regime caveat

ADR-0002 C-6 leaves the HIGH regime UNDERSAMPLED. Every EACM that reports ESS
for a high-flow cycle must carry that calibration caveat.

## Alternatives considered

- **Symmetric gate** — rejected: it would abstain on real warnings as often as on
  false silences, which is the wrong trade for a safety-critical warning system.
- **Graded consistency penalty** — rejected: it lets severe disagreement still
  produce moderate ESS; see above.
- **ESS as a probability / Gramian** — rejected: no basis for that claim; the
  score is a transparent operational proxy.

## Consequences

- Arm 2 can return three actions: WARNING, NO_WARNING, ABSTAIN. Arm 1 never
  abstains and is the ungated comparison.
- A stuck anchor with no independent witness yields ABSTAIN, never NO_WARNING.
  T-STUCK-01's second assertion is now green rather than xfail.
- ESS depends on `ESS_MIN = 0.5`; that constant is an engineering assumption.
  P2-S10 sweeps it, along with ADR-0014's constants.
