# The Value of Another Minute: Confidence Calibration, Scoring Rules, and a Proposed Test of Extra Time

**Utkarsh Rai**  
Independent Researcher, Lucknow, India · 14 December 2026

---

## Abstract

Solving timed examinations under negative marking involves two distinct decisions: turning subjective confidence into an answer-or-skip rule against asymmetric penalty thresholds ($p^* = l/(w+l)$), and judging when investing another minute on a stuck problem earns more than moving on. I examine an empirical archive of 76,550 practice entries (`63,373` Attempts and `13,177` Skips across `1,583` sets and `1,364` profile-days) compiled across eight anonymised student profiles (`p01`–`p08`) from April to December 2026.

Fitting calibration on April–August attempts (`36,884`) and testing strictly out-of-sample on September–December (`26,489`), I first reproduce the original pooled isotonic baseline (`+5` marks over shared pooling across `36` disagreements, 95% day-cluster interval `[−17, +24]`, shifting to `−1` under monthly refitting) and diagnose two boundary instabilities. When each profile is held out in turn for leave-one-participant-out (LOPO) cold-start calibration, pooling across seven peers improves overall Brier score (`+0.002217`) but worsens calibration on well-calibrated or underconfident profiles (`p03`: `−0.002996`, `p06`: `−0.005081`) and costs overconfident `p02` twelve marks under `+4/−1`. Conversely, unpooled personal isotonic calibration overfits sparse low-confidence tiers and loses `177` marks after `14` days of history. A one-parameter empirical-Bayes log-odds shift shrinks toward the seven-peer curve while borrowing strength from dense upper tiers: it lowers Brier error relative to raw confidence on all eight profiles (`+0.007112` `[+0.006092, +0.008101]`), gains `28` marks `[+13, +44]` over frozen LOPO (`+33` `[+13, +54]` monthly), and stabilizes early adaptation (`+12` marks at `14` days). Yet aggregate mark differences against raw confidence still cross zero (`+25` `[−21, +73]` under `+4/−1`) because `93.07%` of test attempts lie at `>= 60%` confidence, well inside the flat net-benefit region above $p^* = 0.20$.

Timing sensitivity checks across five gap cutoffs (`5 min` to unrestricted) show no conclusive association between confidence-adjusted duration and accuracy (`max |z| = 1.81`). Because skipped questions lack independent timestamps verifying pre-solution answers, full-pool accuracy lies inside a `59.06%–76.28%` Manski interval (`14.69%–79.42%` at `40%` confidence). Retrospective records therefore cannot identify the return to another minute. Section 6 formalizes a randomized fixed-budget checkpoint protocol and uses simulations to bound sample size and interface-time costs before data collection.

---

## 1. Research Questions and Scope

This paper addresses two questions within timed problem-solving under negative marking (predominantly JEE-level Mathematics, Physics, and Chemistry practice):

1. **Calibration under asymmetric penalties (empirical retrospective study).** When does personalized calibration outperform raw confidence and cross-participant priors under out-of-sample LOPO and chronological evaluation, and why do unregularized personal curves fail near the submission cutoff?
2. **Marginal value of another minute (proposed prospective study).** Separately from static attempt confidence, can solvers predict the causal accuracy gain from investing up to `60` more seconds (`+60 s`) above current confidence $C_{\text{now}}$, and does acting on that cue improve total exam marks under a fixed session clock once interface overhead and missed later questions are charged?

Three methodological boundaries keep empirical claims separate from open questions. Sections 2 through 5 report completed analyses of empirical practice logs from `p01`–`p08`, with simulated skips and unrelated practice archives excluded throughout. Section 6 presents design calculations and Monte Carlo simulations for a proposed experiment; no randomized prospective trial has been conducted. Problem source provenance, unique cross-profile problem identifiers, and pre-solution timing of skipped answer keys cannot be established from the existing logs. Potential connections to resource-rational planning and adaptive compute allocation in artificial intelligence serve only as conceptual context in [the literature note](../research/LITERATURE_AND_OPPORTUNITIES.md); cross-domain transfer is untested.

---

## 2. Empirical Data and Baseline Replication

### 2.1 Dataset Structure and Practice Conditions

The eight compiled profiles (`p01`–`p08`) span 1 April 2026 to 13 December 2026 and contain **76,550** rows organized into **1,583** sets across **1,364** profile-days (with `0` sets crossing calendar dates). Participants had prior instruction in the topics, reported no prior exposure to exact problem statements, recorded subjective confidence prior to deciding `Attempt` or `Skip`, logged timestamps immediately after completing each question, and checked official solutions after finishing the day's practice. Sets could span multiple sittings, so no artificial three-hour duration filter was applied. Practice conditions and participant permissions rest on author-compiled summaries rather than independent audit trails inside the CSVs.

| Category / Metric | Count / Value | Analytical Treatment & Notes |
|---|---|---|
| Total rows (`p01`–`p08`) | **76,550** | Retained for duration-independent audits; no 3-hour filter imposed |
| Logged `Attempt` rows | **63,373** (`82.79%`) | `36,884` Apr–Aug (training); `26,489` Sep–Dec (test); overall accuracy `71.34%` |
| Logged `Skip` rows | **13,177** (`17.21%`) | Excluded from primary fitting; `3,294 / 13,177` (`25.00%`) match key without pre-key proof |
| Blank `solve_sec` entries | **3,100** | Avoided by independently recomputing positive consecutive gaps within `(profile, set, practice_date)` |
| Attempts at `>= 60%` confidence (all dates) | **58,726** (`92.67%`) | `17,314` (`60%`) + `26,854` (`80%`) + `14,558` (`100%`) |

### 2.2 Baseline Reproduction and Identified Vulnerabilities

Running local copies of the prior audit scripts (`research/baseline_repro/`) reproduced every existing benchmark byte-for-byte against the source CSVs: `36,884` April–August training attempts, `26,489` September–December test attempts, `+5` marks for personal over pooled isotonic calibration across `36` disagreements (`33` pooled-only submits with `5` correct; `3` personal-only submits with `0` correct; 95% day-cluster interval `[-17, +24]`), and `-1` mark (`[-36, +32]` across `71` disagreements, or `-2` `[−36, +31]` when ties submit) under monthly refitting. With `+4/−1` and a strict threshold ($p > 0.20$), raw confidence withholds `130` test attempts (`16` at `0%` and `114` at `20%`, of which `22` were correct), yielding `+1` `[−37, +43]` for personal calibration minus raw confidence, or `+5` `[−17, +24]` when ties are submitted.

Two structural limits motivate the remaining empirical work. First, the earlier all-eight pooled baseline leaks target training rows into the shared map and provides little guidance when a new solver begins with zero history or thin low-confidence counts. Second, all 95% intervals resample calendar days within each profile 2,000 times holding predictions fixed; they exclude training/model-selection uncertainty, assume fixed answers without time reallocation, and do not adjust for multiple comparisons.

---

## 3. LOPO Cold-Start Validation and Hierarchical Empirical-Bayes Shrinkage

### 3.1 Decision Rules and Calibration Models

For marking scheme $(+w, -l, 0)$, submitting an item with true accuracy probability $p$ yields positive expected score $w\,p - l(1-p)$ strictly when $p > p^* = l/(w+l)$: namely **$0.2000$** for `+4/−1`, **$0.2500$** for `+3/−1`, and **1/3** for `+4/−2`. On each held-out profile $k \in \{\text{p01}, \dots, \text{p08}\}$ evaluated out-of-sample on September–December attempts (`N = 26,489`), six models are compared strictly using training data preceding test dates:

- `base_rate`: Constant combined training accuracy of the seven peer profiles (`0.205363` test Brier).
- `raw`: Reported subjective confidence $c/100$.
- `lopo_shared`: Weighted Pool Adjacent Violators Algorithm (PAVA) fitted solely on April–August attempts from the other seven profiles ($\mathcal{P}_{-k}$), using zero target data (`0 d` cold start). Only logit inputs are clipped to `[0.0001, 0.9999]`.
- `personal_pava`: Unpooled weighted PAVA fitted on target profile $k$'s training prefix, falling back to `lopo_shared` at unobserved tiers.
- `hier_eb_shift`: A one-parameter empirical-Bayes log-odds offset $\operatorname{logit}(p_k(c)) = \operatorname{logit}(\hat{\mu}_{-k}(c)) + \delta_k$ with prior $\delta_k \sim \mathcal{N}(0, \tau_{-k}^2)$ learned exclusively from the seven training peers (`tau2` spans `0.0614–0.1185`). Because every tier contributes to a single shift $\delta_k$, dense responses at `60%–100%` calibrate global over- or under-confidence without overfitting sparse lower bins.
- `hier_eb_platt`: Regularized two-parameter logit scale-and-shift $(a_k, b_k)$ around the seven-peer prior.

### 3.2 Cold-Start Performance (`0 d`)

Evaluating `lopo_shared` with zero target data demonstrates that naive cross-participant calibration is not universally helpful (`tables/lopo_model_summary.csv`, `tables/lopo_model_contrasts.csv`; Figure 1A). Aggregate Brier error improves over raw confidence by `+0.002217` (`[+0.001713, +0.002725]`, `0.180931` vs. `0.183148`), yet `+4/−1` total marks decline slightly by `−3` (`[−48, +43]`) across `118` disagreements (`23/118 = 19.5%` correct). Two specific failure modes appear at the profile level: Brier error increases significantly on accurate `p03` (`−0.002996` `[−0.004593, −0.001346]`) and underconfident `p06` (`−0.005081` `[−0.006494, −0.003635]`), while `lopo_shared` assigns $p(20\%) = 0.2529 > 0.20$ for overconfident `p02` and submits `12` `20%`-confidence attempts (`0/12` correct), losing `−12` marks (`[−19, −6]`) under `+4/−1` (`−30` marks `[−44, −15]` under `+3/−1`, `2/38` correct).

| Model (`Sep–Dec N = 26,489`) | Test Brier | `+4/-1` Withheld / Marks ($\Delta$ vs All) | `+3/-1` Withheld / Marks ($\Delta$ vs All) | `+4/-2` Withheld / Marks ($\Delta$ vs All) |
|---|---:|---:|---:|---:|
| `base_rate` | `0.205363` | `0` / `68,611` (`0`) | `0` / `49,591` (`0`) | `0` / `61,142` (`0`) |
| `raw` | `0.183148` | `130` / `68,621` (`+10`) | `381` / `49,580` (`-11`) | `381` / `61,316` (`+174`) |
| `lopo_shared` (Cold-start `0 d`) | `0.180931` | `12` / `68,618` (`+7`) | `99` / `49,586` (`-5`) | `381` / `61,316` (`+174`) |
| `personal_pava` (`153 d` Apr–Aug) | `0.176265` | `46` / `68,622` (`+11`) | `261` / `49,596` (`+5`) | `544` / `61,348` (`+206`) |
| **`hier_eb_shift` (`153 d` Apr–Aug)** | **`0.176036`** | **`50` / `68,646` (`+35`)** | `92` / `49,627` (`+36`) | **`523` / `61,348` (`+206`)** |
| `hier_eb_platt` (`153 d` Apr–Aug) | `0.175960` | `24` / `68,630` (`+19`) | **`98` / `49,641` (`+50`)** | `295` / `61,312` (`+170`) |

![Figure 1: LOPO Cold-Start Calibration and Empirical-Bayes Shrinkage](../research/figures/fig1_lopo_cold_start.svg)

### 3.3 Adaptation Horizons (`0 d -> 14 d -> 30 d -> 60 d -> 153 d`) and Monthly Refit

Evaluated chronologically on September–December attempts across expanding prefixes of each target's April–August records (`tables/adaptation_learning_curve.csv`, `tables/monthly_refit_contrasts.csv`; Figure 2), hierarchical logit shrinkage resolves both the cold-start harms and early personal overfitting.

With full April–August adaptation, `hier_eb_shift` beats raw confidence in Brier error on every single profile (`+0.007112` aggregate `[+0.006092, +0.008101]`): it recovers `p02` (`+0.024597`, $\hat{\delta}_2 = -0.6345$, pulling $p(20\%)$ down from `0.2529` to `0.1521` so those `20%` errors are withheld), `p03` (`+0.002822`, $\hat{\delta}_3 = +0.3993$), and `p06` (`+0.004764`, $\hat{\delta}_6 = +0.5328$). Across limited history, unpooled `personal_pava` loses `177` marks `[−262, −91]` against `lopo_shared` after `14` days (`2,190` target attempts combined) because tiny lower bins swing erratically across `0.20`, whereas `hier_eb_shift` improves Brier (`0.176852` vs. `0.180931`) and gains `12` marks `[+6, +20]` at `14` days, reaching `+28` `[+13, +44]` at `30`, `60`, and `153` days. Under monthly expanding refitting, `hier_eb_shift` maintains `+33` marks `[+13, +54]` (Brier reduction `+0.004960` `[+0.004056, +0.005858]`) against monthly LOPO compared with `+5` `[−31, +41]` for `personal_pava`.

Even with lower Brier error on all eight profiles, mark differences between `hier_eb_shift` and raw confidence retain confidence intervals spanning zero across all three marking schemes (`+25` `[−21, +73]` under `+4/−1`, `+47` `[−13, +109]` under `+3/−1`, `+32` `[−48, +114]` under `+4/−2`). In the test set, `24,654` of `26,489` attempts (`93.07%`) sit at or above `60%` confidence, leaving only `132` decision disagreements between `hier_eb_shift` and raw confidence under `+4/−1`. In keeping with Van Calster and Vickers' (2015) threshold framework for net benefit, calibration improvements far from the action cutoff rarely alter submission decisions.

![Figure 2: Adaptation Learning Curves and Threshold Mark Stability](../research/figures/fig2_adaptation_learning_curves.svg)

### 3.4 Per-Profile Breakdown (`p01`–`p08`)

Table 2 reports training/test attempt counts, fitted logit offsets, Brier reductions, and `+4 / −1` mark differences relative to raw confidence (`tables/hierarchical_params.csv`, `tables/lopo_model_contrasts.csv`):

| Profile | Apr–Aug / Sep–Dec N | Shift $\hat{\delta}_k$ | LOPO vs. Raw Brier Δ [95% CI] | LOPO Marks [CI] | Hier-EB Shift vs. Raw Brier Δ [95% CI] | Shift Marks [CI] |
|---|---:|---:|---:|---:|---:|---:|
| p01 | 5,343 / 3,722 | −0.1518 | +0.005237 [+0.003858, +0.006641] | −3 [−14, +10] | +0.006096 [+0.004020, +0.008257] | −3 [−14, +10] |
| p02 | 4,675 / 4,116 | −0.6345 | +0.007853 [+0.006439, +0.009298] | **−12 [−19, −6]** | +0.024597 [+0.019435, +0.029614] | +16 [−2, +31] |
| p03 | 4,412 / 2,748 | +0.3993 | **−0.002996 [−0.004593, −0.001346]** | −2 [−5, 0] | +0.002822 [+0.001336, +0.004251] | −2 [−5, 0] |
| p04 | 3,881 / 3,055 | −0.2107 | +0.003042 [+0.001922, +0.004084] | −8 [−28, +12] | +0.005144 [+0.002905, +0.007410] | −8 [−28, +12] |
| p05 | 3,843 / 2,895 | −0.0400 | +0.002303 [+0.000862, +0.003708] | +19 [−9, +50] | +0.002104 [+0.000421, +0.003707] | +19 [−9, +50] |
| p06 | 3,907 / 2,592 | +0.5328 | **−0.005081 [−0.006494, −0.003635]** | +10 [−8, +31] | +0.004764 [+0.002173, +0.007302] | +10 [−8, +31] |
| p07 | 5,147 / 3,867 | +0.4040 | +0.000362 [−0.000921, +0.001781] | −4 [−8, 0] | +0.002982 [+0.001870, +0.004064] | −4 [−8, 0] |
| p08 | 5,676 / 3,494 | +0.0045 | +0.003133 [+0.001734, +0.004755] | −3 [−7, 0] | +0.003156 [+0.001773, +0.004766] | −3 [−7, 0] |
| **ALL** | **36,884 / 26,489** | — | +0.002217 [+0.001713, +0.002725] | −3 [−48, +43] | **+0.007112 [+0.006092, +0.008101]** | +25 [−21, +73] |

---

## 4. Consecutive-Gap Timing Sensitivity

Because `solve_sec` has `3,100` missing entries, consecutive timestamp differences were recomputed within `(participant_id, set, practice_date)` blocks (`tables/timing_gap_audit.csv`, `tables/timing_cutoff_sensitivity.csv`, `tables/timing_regression_sensitivity.csv`; Figure 3A). After `1,583` set-date starts without predecessor timestamps, `74,967` positive consecutive gaps occur, including `10,767` non-sequential `Q`-order steps (`367` downward jumps) and `1,517` gaps above `1,200 s` (up to `20,970.2 s ≈ 5.8 h`, consistent with sitting breaks).

| Cutoff (`<=`) | Retained `Attempt` | `ALL` Coverage (`% of 76,550`) | Attempt Medians (`Maths` / `Physics` / `Chemistry`) | Skip Median (`ALL`) | Adjusted $\hat{\beta}_{\log(\text{gap})}$ (`SE`, `z`) |
|---|---:|---:|---:|---:|---:|
| `5 min (300 s)` | `52,719` | `84.81%` (`64,919`) | `162.2` / `153.5` / `114.2 s` | `84.6 s` | `-0.0179` (`0.0233`, `z = -0.77`) |
| `10 min (600 s)` | `60,198` | `95.17%` (`72,850`) | `183.4` / `169.6` / `118.8 s` | `86.7 s` | `-0.0259` (`0.0186`, `z = -1.39`) |
| `15 min (900 s)` | `60,729` | `95.87%` (`73,392`) | `185.2` / `170.8` / `119.0 s` | `86.7 s` | `-0.0328` (`0.0181`, `z = -1.81`) |
| `20 min (1,200 s)` | `60,787` | `95.95%` (`73,450`) | `185.4` / `170.9` / `119.0 s` | `86.7 s` | `-0.0323` (`0.0180`, `z = -1.79`) |
| `Unrestricted` | `62,052` | `97.93%` (`74,967`) | `188.3` / `173.0` / `121.1 s` | `88.0 s` | `-0.0146` (`0.0130`, `z = -1.12`) |

At the 20-minute cutoff, median gaps are `86.7 s` for skips and `157.4 s` for attempts (`Maths > Physics > Chemistry`). In a logistic model adjusting linearly for confidence per ten percentage points alongside subject and profile indicators, all five unclustered 95% Wald intervals include zero (`max |z| = 1.81`). Because gaps mix active problem solving with breaks, item difficulty, and logging delays, observational duration differences neither rule out a time effect nor isolate an online stopping signal.

---

## 5. Excluded Skips, Provenance Limits, and Manski Bounds

All `13,177` skipped rows (`17.21%`) were excluded from model fitting and audited separately (`tables/skip_descriptive_counts.csv`, `tables/skip_manski_bounds.csv`, `tables/skip_conditional_scenarios.csv`; Figure 3B). Skipping concentrates heavily at low confidence: `94.67%` (`675/713`) at `0%`, `85.72%` (`1,753/2,045`) at `20%`, `80.37%` (`2,809/3,495`) at `25%`, and `64.73%` (`6,663/10,294`) at `40%`, compared with `5.86%` (`60%`), `0.74%` (`80%`), and `0.00%` (`100%`). Although every skip row records `answer`, `key`, `confidence`, and `result` fields (`3,294` match the key, `24.998%` rounding to `25.00%`, with zero overlap against an earlier `11,380`-row archive), the logs contain no timestamp proving when skip choices were recorded relative to day-end solution checking (`tables/skip_provenance.csv`). I therefore treat skip correctness as unknown.

Worst-to-best Manski (1990) bounds place true full-pool accuracy between `59.06%` and `76.28%` (`17.21 pp` width around the `71.34%` attempt accuracy). At `40%` confidence (`3,631` attempts, `6,663` skips), attempt accuracy (`41.64%`) sits inside a `64.73 pp` interval (`[14.69%, 79.42%]`), widening to `[3.28%, 89.00%]` at `20%`. Under `+4/−1` ignoring opportunity time cost, forcing all `13,177` skips ranges from `−13,177.0` marks ($p = 0\%$) and `−3,294.3` ($p = 15\%$) to `+3,294.2` (`25%` random guessing), `+4,183.9` (`70%` of profile attempt rate, using `25%` fallback on `62` skips without matching cells), and `+11,624.3` (missing at random = `37.64%`), whereas under `+4/−2`, `25%` guessing loses `6,588.5` marks. Attempt-only records therefore cannot establish an optimal policy below `60%` confidence.

![Figure 3: Timing Cutoff Sensitivity and Manski Identification Bounds on Omitted Skips](../research/figures/fig3_timing_sensitivity_and_skips.svg)

---

## 6. Proposed Prospective Fixed-Budget Checkpoint Experiment (Not Executed)

### 6.1 Protocol Requirements

Because observational logs cannot separate initial confidence from marginal progress, [the prospective protocol](../research/PROSPECTIVE_PILOT_PROTOCOL.md) specifies a randomized fixed-budget design addressing the missing controls in earlier browser practice logs (Figure 4). Each session draws from an unseen `70`-item JEE-level bank (`75 s` baseline per item `≈ 48` initial items) under a non-resettable `3,600 s` countdown so saved time buys additional unseen questions. At checkpoint lock (`75 s` or first readiness cue), the interface locks `canonical_item_id`, `prior_seen`, `already_finished`, provisional answer $A_0$ (scoring latent baseline $Y_0$ upon day-end grading), `provisional_decision`, $C_{\text{now}}$, binary `next_step` (`Yes`/`No`), and numerical forecast $P_{60}$ *before* concealed block randomization assigns `30% Move On` vs. `70% Up to +60 s` on the same running clock. A counterbalanced crossover session then compares fixed-budget total marks including negative penalties and unreached end items.

### 6.2 Model-Based Power and UI-Tax Design Simulations

All figures in this section come from Monte Carlo design code (`prospective_power.py`) under explicit modeling assumptions, not empirical data. Across `3,000` simulated checkpoints (`2/3` borderline items with baseline accuracy `0.35`, `4%` right-to-wrong slip, `30/70` assignment), comparing independent arms detects a `20 pp` (`15 pp`) `next_step` interaction with only `30.8%` (`19.6%`) power at `N = 350` checkpoints and `40.6%` (`25.0%`) at `N = 500`. Pre-locking provisional answer $A_0$ enables paired within-trial comparison ($\Delta Y = Y_1 - Y_0$), lifting power to `91.9%` (`65.8%`) at `N = 350` and `98.1%` (`79.8%`) at `N = 500`.

Across `2,000` matched `70`-item banks under a `3,600 s` clock (`prospective_budget_sim.csv`), uniform `75 s` stopping reaches `48` items for `87.59` expected marks while always continuing `+60 s` reaches only `27` items for `65.00` marks. Paying a `10 s` UI forecast overhead yields `79.48` marks across all items and `82.36` selectively (`C < 75%`), while a `5 s` selective forecast scores `85.37`—all trailing uniform stopping due to missed tail questions. A `2 s` binary `next_step` tap scores `88.90` marks versus `90.18` for a greedy true-lift rule (`greedy_true_gain`, which is greedy rather than session-optimal and accesses latent item probabilities). Note that `N` counts all checkpoints prior to eligibility filtering, simulations assume independent items and unadjusted interaction tests, and no preregistration has yet been filed.

![Figure 4: Prospective Checkpoint Power and Fixed-Budget UI-Tax Simulation](../research/figures/fig4_prospective_design.svg)

---

## 7. Summary of Limitations

Four open constraints bound the interpretation of this study: (1) all fitted curves describe the `82.79%` attempted item pool, while heavy skipping below `60%` prevents definitive policy claims over unattempted problems; (2) consistent Brier gains across all eight profiles coexist with aggregate `+4/−1` mark intervals spanning zero (`+25` `[−21, +73]`); (3) external problem origins, cross-profile item deduplication beyond local numbering, and pre-solution skip timestamps remain unverified in the underlying CSVs; and (4) adjusted consecutive gaps remain statistically inconclusive (`max |z| = 1.81`), leaving the `+60 s` stopping hypothesis strictly proposed until prospective trials run and any cross-domain transfer untested.

---

## Acknowledgments

Utkarsh Rai formulated the research questions, compiled the dataset, and owns all analytical choices and interpretation; AI coding and editing assistance was used for Python implementation, verification checks, plotting helpers, and manuscript copy editing.

---

## References

1. Ackerman, R. (2014). The diminishing criterion model for metacognitive regulation of time investment. *Journal of Experimental Psychology: General*. DOI: `10.1037/a0035098`.
2. Ackerman, R., & Thompson, V. A. (2017). Meta-reasoning: Monitoring and control of thinking and reasoning. *Trends in Cognitive Sciences*. DOI: `10.1016/j.tics.2017.05.004`.
3. Callaway, F., van Opheusden, B., Gul, S., Das, P., Krueger, P. M., Griffiths, T. L., & Lieder, F. (2022). Rational use of cognitive resources in human planning. *Nature Human Behaviour*, 6(8), 1112–1125. DOI: `10.1038/s41562-022-01332-8`.
4. Charnov, E. L. (1976). Optimal foraging, the marginal value theorem. *Theoretical Population Biology*, 9(2), 129–136. DOI: `10.1016/0040-5809(76)90040-X`.
5. Damani, M., Shenfeld, I., Peng, A., Bobu, A., & Andreas, J. (2025). Learning how hard to think: Input-adaptive allocation of LM computation. *ICLR 2025*. [Paper](https://proceedings.iclr.cc/paper_files/paper/2025/file/ff414825df833edb8b1839e3d5d495e9-Paper-Conference.pdf).
6. Desender, K., Boldt, A., & Yeung, N. (2018). Subjective confidence predicts information seeking in decision making. *Psychological Science*. DOI: `10.1177/0956797617744771`.
7. Koriat, A., & Bjork, R. A. (2005). Illusions of competence in monitoring one's knowledge during study. *JEP: LMC*, 31(2), 187–194. DOI: `10.1037/0278-7393.31.2.187`.
8. Koriat, A., & Bjork, R. A. (2006). Illusions of competence during study can be remedied by manipulations that enhance learners’ sensitivity to retrieval conditions at test. *Memory & Cognition*, 34(5), 959–972. DOI: `10.3758/bf03193244`.
9. Koriat, A., & Goldsmith, M. (1996). Monitoring and control processes in the strategic regulation of memory accuracy. *Psychological Review*, 103(3), 490–517. DOI: `10.1037/0033-295X.103.3.490`.
10. Manski, C. F. (1990). Nonparametric bounds on treatment effects. *The American Economic Review*, 80(2), 319–323. [Bibliographic record](https://ideas.repec.org/a/aea/aecrev/v80y1990i2p319-23.html).
11. Metcalfe, J., & Kornell, N. (2005). A region of proximal learning model of study time allocation. *Journal of Memory and Language*. DOI: `10.1016/j.jml.2004.12.001`.
12. Payne, S. J., & Duggan, G. B. (2011). Giving up problem solving. *Memory & Cognition*. DOI: `10.3758/s13421-010-0068-6`.
13. Russek, E. M., Acosta-Kane, D., van Opheusden, B., Mattar, M. G., & Griffiths, T. L. (2025). Time spent thinking in online chess reflects the value of computation. *Cognitive Science*, 49(10), e70119. DOI: `10.1111/cogs.70119`.
14. Snell, C., Lee, J., Xu, K., & Kumar, A. (2024). Scaling LLM test-time compute optimally can be more effective than scaling model parameters. `arXiv:2408.03314`.
15. Thompson, V. A., Prowse Turner, J. A., & Pennycook, G. (2011). Intuition, reason, and metacognition. *Cognitive Psychology*, 63(3), 107–140. DOI: `10.1016/j.cogpsych.2011.06.001`.
16. Van Calster, B., & Vickers, A. J. (2015). Calibration of risk prediction models: Impact on decision-analytic performance. *Medical Decision Making*, 35(2), 162–169. DOI: `10.1177/0272989X14547233`.
17. Weitzman, M. L. (1979). Optimal search for the best alternative. *Econometrica*, 47(3), 641–654. DOI: `10.2307/1910412`.
18. Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. *Proceedings of ACM SIGKDD '02*. DOI: `10.1145/775047.775151`.
