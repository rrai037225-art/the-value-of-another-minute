# Proposed Prospective Fixed-Budget Checkpoint Protocol

**Project:** *The Value of Another Minute*  
**File:** `research/PROSPECTIVE_PILOT_PROTOCOL.md`  
**Status:** Proposed experimental protocol (not yet executed). No human participants have been enrolled, and [`Practice.html`](../Practice.html) uses untimed voluntary checkpoints without random assignment.

---

## 1. Objective and Causal Hypotheses

To test separately from retrospective attempt logs whether human problem-solvers can forecast the causal marginal return of **60 additional seconds** ($\Delta Y = Y_1 - Y_0$) above current confidence $C_{\text{now}}$, and whether selective continuation improves net examination marks under a **strictly fixed session clock**.

- **H1 (Metacognitive marginal sensitivity):** On unresolved/borderline problems, within-trial accuracy gain from `+60 s` ($\Delta Y = Y_1 - Y_0$) is larger when `next_step = Yes` than `next_step = No` (and positively associated with pre-locked forecast $\widehat{\Delta P}_{60} = P_{60} - C_{\text{now}}$ after adjusting flexibly for $C_{\text{now}}$).
- **H2 (Fixed-budget utility):** Allocating `+60 s` selectively via a low-overhead checkpoint signal raises total fixed-clock session marks (`+4 / -1 / 0`) compared with uniform stopping once end-of-session unseen items and UI elicitation time are billed to the same clock.

---

## 2. Pre-Checkpoint Instrumentation Requirements

The existing browser logger ([`Practice.html`](../Practice.html)) provides a voluntary untimed checkpoint and `20`-point confidence steps (with a `25%` preset), without randomization or a fixed clock. The requirements below define a separate experimental instrument for a prospective study.

1. **Unique canonical Item ID & Prior Exposure Gate:** Every question carries an immutable canonical bank identifier (`canonical_item_id`, plus source code and topic tag). Prior to starting the item, or via an explicit pre-exposure check (`prior_seen` $\in \{0, 1\}$), previously seen questions are flagged and excluded from primary causal estimation.
2. **Continuous Server/Client Monotonic Clock & Non-Resettable Session Timer:** Each session runs under a fixed `3,600 s` (`60 min`) countdown clock with no pause or timer-reset button. All transitions log monotonic high-resolution timestamps (`t_item_open`, `t_checkpoint_lock`, `t_final_submit`).
3. **Hard-Locked Pre-Randomization State:** At an automatic or problem-triggered checkpoint (e.g., at $t = 75\text{ s}$ on an item or first user readiness tap before solution completion), the interface freezes problem editing until the participant submits six mandatory pre-assignment fields:
   - `already_finished` $\in \{0, 1\}$ (excluded from the primary borderline interaction sample if `1`, retained for calibration/slip checks),
   - provisional answer A–D, required for the paired analysis even if the solver would skip. Record missing answers separately without inventing a guess. Define eligibility before assignment,
   - `provisional_decision` $\in \{\text{Attempt}, \text{Skip}\}$,
   - `C_now` $\in [0, 100]$ (current probability correct if stopped right now),
   - `next_step` $\in \{\text{Yes}, \text{No}\}$ (whether a concrete algebraic/conceptual next step is currently in mind),
   - `P_60` $\in [0, 100]$ (forecast probability correct after up to 60 more seconds).
4. **Concealed assignment.** Lock all six fields before revealing an independently generated assignment. Do not expose the future sequence to the participant. Record allocation probabilities and block strata. Only randomize unresolved items with at least 60 seconds left. Retain other items for the session score.
5. **Post-Randomization Constraint:**
   - **Move On (`30%`):** Locks $A_{\text{final}} = A_0$, advances immediately to the next item in the bank, charging `0 s` extra solve time (`t_left` retains full balance for unseen later items).
   - **Extra `+60 s` (`70%`):** Unlocks scratch work for up to `60.0 s` charged directly against the remaining `3,600 s` session budget, then records final answer $A_1$, final decision, and final confidence `C_after`. Both $A_0$ (`Y_0`) and $A_1$ (`Y_1`) are scored against verified official answer keys only after the full session ends.

---

## 3. Fixed-Budget Session Structure (Cross-Over Policy Comparison)

For H2, use separate policy sessions. The randomized mechanism trial and the session utility trial answer different questions.

- Use disjoint matched 70-item banks. A full 75-second first pass allows 48 items. Earlier responses may change this limit. Report exhaustion and unspent time.
- Randomize paired session order AB or BA and balance bank assignment, subject mix and difficulty.
  - **Session A (`Baseline Fixed-Time` or `Uniform Cap`):** Spend up to `75 s` per item, submit/skip immediately via calibrated $C_{\text{now}}$ threshold ($p > 0.20$), then advance.
  - Session B uses the same first-pass cap and submission rule. Ask about the next step at 20–65% confidence and allow up to another minute on Yes. Measure actual entry time and charge it to the session.
- **Accounting for missed items and negative slips:** Total session score sums $+4\,Y_{\text{final}} - 1\,(1 - Y_{\text{final}})$ over submitted attempts actually reached before $t_{\text{left}} = 0$, treating unreached tail items and skipped items as `0`.

---

## 4. Primary Estimands, Power Calculations, and UI-Tax Simulation

These simulations illustrate specific assumptions. No human trial has been run.

### A. Within-Trial Variance Reduction (`prospective_power_curve.csv`)
Assumptions: `2/3` non-ceiling borderline checkpoints (`p0 = 0.35`, balanced `next_step = Yes/No`), `30%` Move On / `70%` Extra-`60 s`, `4%` right-to-wrong slip ($Y_0 = 1 \to Y_1 = 0$), and true interaction (`gain(Yes) - gain(No)`) of `15 pp` or `20 pp`.

| Total Checkpoints `N` | Between-Arm Only (`20 pp` / `15 pp`) | Within-Trial $\Delta Y$ (`20 pp` / `15 pp`) |
|---|---|---|
| `120` | `15.6%` / `11.6%` | `50.6%` / `29.1%` |
| `200` | `22.3%` / `15.6%` | `71.4%` / `42.2%` |
| **`350`** | `30.8%` / `19.6%` | **`91.9%`** / `65.8%` |
| **`500`** | `40.6%` / `25.0%` | **`98.1%`** / **`79.8%`** |
| `800` | `60.1%` / `37.8%` | `99.9%` / `94.9%` |

N includes all checkpoints. About 46.7% enter the paired test (two thirds eligible times 70% assigned extra time). The simulated Yes gain is 25 points and the No gain is 5 or 10 points. A wrong answer is rescued with probability (gain + 0.35 × 0.04) / 0.65. The simulation assigns arms independently and uses unadjusted two-sided normal tests at 1.96. Failed small-cell tests count as non-rejections. The maximum Monte Carlo standard error is 0.92 percentage points per cell. Neither confounding adjustment nor repeated participants, block assignment, forecast prediction or session-level power are simulated. At 500 total checkpoints paired power is 79.8% for 15 points and 98.1% for 20 points.

### B. Fixed `3,600 s` Budget & UI Elicitation Tax Frontier (`prospective_budget_sim.csv`)
*Note: Model-based simulation (70-item pool, `75 s` initial budget, forecast noise $\text{SD} = 0.14$, opportunity cost $\approx 1.48$ marks/min); not empirical data.*

| Policy | UI Tax / Item | Items Reached | Extra `+60 s` Used | Expected `3,600 s` Marks |
|---|---|---|---|---|
| `always_extra_60s` | `0 s` | `27.00` | `26.00` | `65.00` |
| `forecast_all_items_10s_tax` | `10 s` | `36.98` | `7.08` | `79.48` |
| `conf_band_20_65_no_forecast` | `0 s` | `34.22` | `16.75` | `81.10` |
| `forecast_selective_c_lt_75_10s_tax` | `10 s` | `38.33` | `7.33` | `82.36` |
| `forecast_selective_c_lt_75_5s_tax` | `5 s` | `39.71` | `7.62` | `85.37` |
| **`uniform_stop_at_75s` (baseline)** | `0 s` | `48.00` | `0.00` | **`87.59`** |
| **`next_step_c20_65_2s_tax` (1-tap)** | `2 s` | `38.13` | `11.11` | **`88.90`** |
| `greedy_true_gain` | `0 s` | `39.24` | `10.47` | `90.18` |

All policies see the same simulated banks. Scoring uses max(0, 5p − 1) with latent success probabilities. Forecast rules also see the latent baseline probability and a noisy gain. The next-step signal is informative by construction. The greedy comparator uses true lift and a fixed 1.48-mark hurdle, not an optimal policy. Tax applies on queried items, with the current baseline scored if too little time remains to pay. Ten-second forecasts trail uniform stopping, while the two-second rule leads it by 1.31 marks. Differences in cues and cost prevent inferring an optimal tax. These are simulated means without human sampling intervals.

---

## 5. Proposed analysis for author review

1. Estimate the randomized offer effect on final correctness using assignment, next step and their interaction, adjusting for confidence flexibly and including subject and randomization strata. Analyze by assignment. Plan inference for repeated participants before enrollment. A small participant count limits usual cluster-robust inference.
2. In the extra-time arm, analyze signed change (−1, 0, +1) with a linear mean model. Interpret this as gain relative to the locked answer under enforced immediate submission. The cue is observed, not randomized. Check slips and missing responses explicitly.
3. For forecasts, compare held-out binary final correctness Brier scores with and without the forecast on extra-time items, grouping splits by participant or future session. For signed change use squared error. For H2 estimate paired total-score differences with uncertainty.
4. Earlier candidate targets (five percentage points, 0.002 Brier, 500 checkpoints) need author review and power analysis for the actual design. Specify the denominator, smallest useful effect and uncertainty rule before collection. Failure to reject zero alone does not refute a useful effect.
5. Report right-to-wrong flips, unreached items and any negative net impact.
