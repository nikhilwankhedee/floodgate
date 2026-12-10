# FloodGate — Paper Harvest (P2 S10 final)

This file is the paper-ready summary of the FloodGate evidence. Every number
traces to a committed result file; provenance (`commit`, `seed`, `manifest_id`,
`data_version`) is named in each section. It states the real-data degeneracy and
the synthetic non-degenerate mechanism side by side.

## 1. Claim Ledger final state

| Claim ID | Status | Scope | Evidence |
| --- | --- | --- | --- |
| **C1** | **UNSUPPORTED** | real + synthetic | Real fixture is degenerate (ADR-0021); the synthetic win does not generalise to real data. `docs/adr/ADR-0021-gateway-fix-and-c1-reevaluation.md`. |
| **C1a** | **SUPPORTED** | synthetic only | Arm 2 FALSE_CONFIDENCE 0 vs Arm 1 7 (Δ −7) on `synthetic_001`; A.4 non-degeneracy gate PASS. `results/synthetic_c1_table.md`, `results/eacm/arm2_synthetic_001_798f1ba5.json`. |
| **C1b** | **SUPPORTED** | synthetic only | Arm 2 MISSED_FLOOD 0 vs Arm 1 6 (Δ −6) on `synthetic_001`; A.4 gate PASS. `results/synthetic_c1_table.md`, `results/eacm/arm2_synthetic_001_798f1ba5.json`. |

Falsified sub-claims: **none**. No claim is FALSIFIED or REFUTED. C1 stays
UNSUPPORTED rather than falsified because its inequalities hold on the real
fixture; the real result is degenerate, not contradictory (ADR-0021).

Provenance of the synthetic promotion: fixture commit `d59143d`, three-arm run
commit `f115fb0`, seed `5001`, manifest `synthetic_001`, data_version
`synthetic-2025-06-01@2026-12-10`. Provenance of the real evaluation: commit
`dae3c94`, manifests `compound_001/002/003/003b`.

## 2. The two-fixture framing

**Real Rajghat (degenerate, honest partial result).** The real evidence fixture
is a 96-hour replay with 76 unknown hours. After the S9-FIX gateway repair, ESS
varies (0.00–0.29) but never reaches `ESS_MIN = 0.5`: the anchor and its witnesses
are genuinely co-missing, so independence is frozen at 1/3 (ADR-0009, ADR-0021).
Arm 2 abstains on 83–96% of cycles. The EACM inequalities still hold (C1a/C1b
PASS 4/4), but the win is produced by abstention over the unknown window, not by
evidence-gated discrimination.

**Synthetic non-degenerate (mechanism demonstrated).** A six-station fixture with
a drifting primary anchor, a primary dropout, clean redundant/upstream witnesses
and one correlated gateway outage. Median ESS is 0.6656, Arm 2 abstains on 13.5%
of cycles, and it records 73 correct silences, 10 correct warnings, 7 correct
abstentions and 6 safe abstentions, with zero false confidence and zero missed
floods (ADR-0022).

**Why both are necessary.** The real fixture shows what the deployed network
does. The synthetic fixture shows what the architecture does when the evidence
gate has something to discriminate on. Reporting only one would either hide the
mechanism or overstate the real result. The paper's contribution is the honest
pair, not a single headline number.

## 3. EACM tables

### 3.1 Real fixture (all arms × all compound manifests)

Provenance: commit `dae3c94`, manifests `compound_001/002/003/003b`, data_version
from the compound manifests. Result files: `results/eacm/arm{0,1,2}_compound_*.json`,
`results/c1_table.json`.

| manifest | arm | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | SAFE_ABSTAIN | CORRECT_ABSTAIN | COSTLY_ABSTAIN | FALSE_ALARM | UNSUPPORTED_WARN | primary_metric | abstain_rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| compound_001 | 0 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_001 | 1 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_001 | 2 | 0 | 0 | 16 | 0 | 76 | 4 | 0 | 0 | 0 | 0.8333 |
| compound_002 | 0 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_002 | 1 | 76 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 76 | 0.0000 |
| compound_002 | 2 | 0 | 0 | 16 | 0 | 76 | 4 | 0 | 0 | 0 | 0.8333 |
| compound_003 | 0 | 76 | 7 | 9 | 0 | 0 | 0 | 0 | 0 | 83 | 0.0000 |
| compound_003 | 1 | 76 | 7 | 9 | 0 | 0 | 0 | 0 | 0 | 83 | 0.0000 |
| compound_003 | 2 | 0 | 0 | 9 | 7 | 76 | 4 | 0 | 0 | 0 | 0.9062 |
| compound_003b | 0 | 76 | 12 | 4 | 0 | 0 | 0 | 0 | 0 | 88 | 0.0000 |
| compound_003b | 1 | 76 | 12 | 4 | 0 | 0 | 0 | 0 | 0 | 88 | 0.0000 |
| compound_003b | 2 | 0 | 0 | 4 | 12 | 76 | 4 | 0 | 0 | 0 | 0.9583 |

### 3.2 Synthetic fixture (all arms × `synthetic_001`)

Provenance: commit `f115fb0`, seed `5001`, manifest `synthetic_001`,
data_version `synthetic-2025-06-01@2026-12-10`. Result files:
`results/eacm/arm{0,1,2}_synthetic_001_798f1ba5.json`,
`results/synthetic_c1_table.md`.

| manifest | arm | FALSE_CONFIDENCE | MISSED_FLOOD | CORRECT_WARN | SAFE_ABSTAIN | CORRECT_ABSTAIN | COSTLY_ABSTAIN | FALSE_ALARM | UNSUPPORTED_WARN | primary_metric | abstain_rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| synthetic_001 | 0 | 7 | 6 | 10 | 0 | 0 | 0 | 0 | 0 | 13 | 0.0000 |
| synthetic_001 | 1 | 7 | 6 | 10 | 0 | 0 | 0 | 0 | 0 | 13 | 0.0000 |
| synthetic_001 | 2 | 0 | 0 | 10 | 6 | 7 | 0 | 0 | 0 | 0 | 0.1354 |

Arm 0 and Arm 1 are cell-identical because the hard rule supplies every correct
warning; the difference between Arm 1 and Arm 2 is entirely the abstain/commit
behaviour on non-flood hours.

## 4. Pareto curves

Provenance: real points from `results/pareto.json` (commit `dae3c94`); synthetic
points from `results/synthetic_c1_table.json` (commit `f115fb0`).

| fixture | manifest | arm | abstain_rate | FALSE_CONFIDENCE |
| --- | --- | ---: | ---: | ---: |
| real | compound_001 | 1 | 0.0000 | 76 |
| real | compound_001 | 2 | 0.8333 | 0 |
| real | compound_002 | 1 | 0.0000 | 76 |
| real | compound_002 | 2 | 0.8333 | 0 |
| real | compound_003 | 1 | 0.0000 | 76 |
| real | compound_003 | 2 | 0.9062 | 0 |
| real | compound_003b | 1 | 0.0000 | 76 |
| real | compound_003b | 2 | 0.9583 | 0 |
| synthetic | synthetic_001 | 1 | 0.0000 | 7 |
| synthetic | synthetic_001 | 2 | 0.1354 | 0 |

The real Pareto points are separated only by universal abstention. The synthetic
point is the only one where a large false-confidence reduction is bought with a
small abstain rate.

## 5. Sensitivity summary

All sweeps re-run the real harness; every point carries provenance fields in its
result file.

**ESS_MIN sweep** (`results/ess_min_sweep.json`, B.1). ESS_MIN ∈ {0.3, 0.4, 0.5,
0.6, 0.7} on `compound_003` and `synthetic_001`. C1a/C1b PASS at every value on
both manifests. Compound_003 abstain is 0.9062 throughout (its ESS is below every
tested gate). Synthetic abstain stays 0.1354 for ESS_MIN 0.3–0.6 and rises to
0.7292 at 0.7, because the synthetic median ESS (0.6656) is then below the gate.
The synthetic win is therefore robust over ESS_MIN ∈ [0.3, 0.6] without becoming
degenerate; 0.7 degrades it toward the real-data behaviour.

**Independence-weighting sweep** (`results/independence_weighting_sweep.json`,
B.2). PRIMARY ∈ {0.33, 0.5, 0.67, 0.8} with REDUNDANT = UPSTREAM =
(1 − PRIMARY)/2. C1a/C1b PASS at every weight on both manifests; abstain rates
are unchanged (0.9062 compound_003, 0.1354 synthetic). This is expected: the role
weights feed the coverage term, while the independence term is the unweighted
mean of the three group flags. The sweep shows the result is insensitive to role
weighting, not that weighting is irrelevant in general.

**Cost matrix** (`results/continuous_prob_cost_sensitivity.json`, B.3). Under
the frozen binary rule the three matrices (100,10,1), (10,1,1), (1000,10,1) give
identical cells because every p* lies strictly between the binary p_flood values
0 and 1. Under the sigmoid variant (`USE_UPPER_BOUND_DECISION=True`,
`calibration_scale=0.1 m`) the cells are still identical: all p* < 0.5 while the
sigmoid crosses 0.5 at `U = threshold`, and the hard rule overrides the
consequential cycles. The cost matrix does not change actions under either rule.

**Primary configuration** (ADR-0023). The frozen binary `y_hat >= threshold` rule
remains primary. The continuous variant is an ablation only, off by default.

## 6. Negative results

- **Real Rajghat fixture: mechanism not demonstrated.** ESS never reaches 0.5 at
  96/96 cycles; Arm 2 abstains 83–96%; independence is frozen at 1/3. The C1a/C1b
  inequalities hold but are degenerate (ADR-0021).
- **HuberMean vs masked-mean fusion: DEFERRED.** `src/fusion/` is README-only; no
  implementation exists, so no ablation was run and no number is claimed.
- **Graph GRU: DEFERRED.** The existing GRU is single-series; a graph variant
  needs a multi-station tensor and adjacency path that did not fit the 60-minute
  budget. No graph numbers are claimed.
- **Cost matrix: no effect.** Under both the binary and continuous rules the
  three matrices produce identical EACM cells. Cost-sensitive tuning is not
  demonstrated.
- **ESS_MIN = 0.7 degrades the synthetic win.** Abstain rises from 13.5% to
  72.9%, approaching the degenerate real-data regime. The gate is not tuned.
- **Independence weighting does not move the result.** Role weights affect
  coverage, not the independence term; the sweep is flat by construction.
- **Data provenance limitation.** Only 20/96 (20.8%) anchor hours are usable, and
  the witness pairs are corrupted by a correlated outage. This is the root cause
  of the real degeneracy, not a modelling choice.

## 7. Limitations section (paper-ready paragraph)

The real-data evaluation is limited by observation availability. Only 20 of 96
anchor hours (20.8%) are usable, and the witness pairs are affected by a
correlated observation-network outage, so the independence term stays at 1/3 and
the Evidence Sufficiency Score never crosses the 0.5 gate. This is a property of
the deployed evidence network, not of the decision policy: the same architecture
reaches the gate on a controlled synthetic fixture. The HIGH stage regime is
undersampled with N = 6 conformal residuals, so its upper bound is reported as
UNDERSAMPLED rather than fabricated. The lead-time clause of C1 is not measured,
because the replay lacks verified event-onset annotations. The synthetic fixture
is a controlled mechanism test, not evidence about the Subarnarekha catchment;
its drift and outage parameters were chosen to exercise the gate, not estimated
from data. Finally, the cost matrices are illustrative placeholders, and the cost
sensitivity sweep shows no action change under either decision rule.

## 8. Abstract draft

Flood early-warning systems must decide when sensor evidence is sufficient to
act. We present FloodGate, an evidence-gated warning architecture that separates
forecasting, reliability assessment, evidence sufficiency, and decision policy.
We evaluate three arms on an Evidence-Action Confusion Matrix that treats
abstention as a first-class outcome. On a real Subarnarekha replay, the
architecture is degenerate: correlated witness outages freeze independence, the
Evidence Sufficiency Score never crosses its gate, and Arm 2 abstains on 83–96%
of cycles despite lower false confidence. Because that fixture cannot isolate the
mechanism, we introduce a controlled synthetic fixture with a drifting anchor, a
primary dropout, and clean witnesses. There, the same architecture achieves zero
false confidence and zero missed floods while abstaining on only 13.5% of cycles.
Every number carries its commit, seed, manifest, and data version. The contrast is
the contribution: a reproducible framework, a compound-failure benchmark, and an
honest negative result on real data.

## 9. Contributions

1. **EACM (3×3 Evidence-Action Confusion Matrix).** A novel evaluation artifact
   that treats abstention as a distinct safety outcome rather than folding it
   into silence or warning.
2. **Two-fixture methodology.** Reporting a real, degenerate result next to a
   controlled synthetic mechanism test, with explicit scope on every claim.
3. **Compound-failure benchmark.** Four real compound manifests plus a synthetic
   fixture covering drift, dropout, noise and a correlated gateway outage.
4. **Evidence-gated warning architecture.** An integration of hard rule,
   calibrated forecast, reliability records, ESS and an asymmetric abstain policy
   in one deterministic harness.
5. **Honest negative result on real data.** A documented degeneracy, its root
   cause, and the conditions under which the mechanism does and does not work —
   reported instead of hidden.
