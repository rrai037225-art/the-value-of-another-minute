# Methods Note: Calibration, Hierarchical Shrinkage, Timing Audit, and Partial Identification

**Project:** *The Value of Another Minute*  
**File:** `research/METHODS_NOTE.md`  
**Status:** Retrospective calculations reproduced on 14 December 2026; the prospective design remains a proposal.

---

## 1. Audited Data Structure and Chronological Leakage Controls

Across the eight practice profiles (`p01`–`p08`) spanning `2026-04-01` to `2026-12-13`, the dataset contains **76,550** item records grouped into **1,583** sets across **1,364** profile-days (`Sets spanning >1 practice_date: 0`). Of these:

- **63,373** rows (`82.79%`) are logged as `Attempt` (`36,884` in April–August training; `26,489` in September–December testing).
- **13,177** rows (`17.21%`) are logged as `Skip` and **excluded from primary model fitting**.
- There are 3,100 blank solve_sec entries. No duplicate profile/set/question keys were found. Local numbering cannot identify repeated problems across sets or profiles.

### Baseline Audit and Structural Limits
Running local copies of the original audit scripts (`baseline_repro/`) reproduced every `Review/` benchmark byte-for-byte (`+5` marks frozen from `36` disagreements, 95% day-bootstrap CI `[-17, 24]`; `-1` monthly refit across `71` disagreements) and identified four methodological limits:

1. **No online duration rule:** Using completed solve duration (`solve_sec` or consecutive timestamp gaps) at a stopping checkpoint leaks future completion time. Timing gaps are evaluated exclusively as retrospective descriptive sensitivity analyses, never as checkpoint rules.
2. **Attempt-only selection bias:** Excluding `13,177` skips omits `85.7%` of `20%`-confidence items, `80.4%` of `25%`-confidence items, and `64.7%` of `40%`-confidence items (`skip_descriptive_counts.csv`).
3. The 292 attempts at 20% span the full archive. The test split contains 114, including 22 correct. A strict +4/−1 rule withholds these and 16 at 0%. Submitting ties changes personal minus raw from +1 to +5.
4. Personal PAVA lost 177 marks versus seven-peer LOPO at 14 days. The −1 monthly result compares personal against a different shared model trained on all eight profiles.

---

## 2. Decision-Theoretic Payoff Threshold and Probability Calibration

For marking scheme $(+w, -l, 0)$ (evaluated across illustrative schemes $(4, 1)$, $(3, 1)$, and $(4, 2)$), submitting an item with calibrated success probability $p \in [0, 1]$ yields expected marks:

$$\mathbb{E}[\text{Score} \mid \text{Submit}] = w\,p - l(1-p) = (w+l)\,p - l$$

Submitting dominates skipping ($\text{Score} = 0$) strictly when:

$$p > p^* = \frac{l}{w+l} \quad \Longrightarrow \quad p^* \in \{0.2000 \text{ for } (+4,-1),\; 0.2500 \text{ for } (+3,-1),\; 1/3 \text{ for } (+4,-2)\}$$

### Key Structural Implication (Flat Net-Benefit Region)
Because calibration changes marks **only** when the predicted probability moves across $p^*$, Brier score reductions and score gains decouple whenever confidence distributions lie far above $p^*$. In the observed attempt pool, `58,726 / 63,373` (`92.67%`) attempts occur at `60%–100%` confidence (`0.57–0.90` empirical accuracy), well above $p^* \le 1/3$. Consequently, large improvements in global Brier calibration often produce small net mark differences with wide confidence intervals spanning zero.

---

## 3. Baseline and Personalized Hierarchical Models (`lopo_and_models.py`)

Frozen fits use April–August only. Each target prefix starts April 1 and spans 0, 14, 30, 60 or 153 calendar days. The 60-day window ends May 30 inclusive. Peer training always spans April–August in these comparisons. Only earlier months enter each September–December rolling refit. This is a retrospective sensitivity analysis on a previously inspected holdout.

1. **base_rate** uses the seven peers’ combined training accuracy.
2. **`raw`:** Uncalibrated reported percentage $c / 100$.
3. **`lopo_shared` (Cold-Start Shared PAVA):** For held-out participant $k$, isotonic regression via the **Pool Adjacent Violators Algorithm (PAVA)** fitted strictly on the April–August attempts of the remaining 7 profiles $\mathcal{P}_{-k}$, enforcing monotonicity $\hat{\mu}_{-k}(0) \le \hat{\mu}_{-k}(20) \le \dots \le \hat{\mu}_{-k}(100)$ weighted by cell sample size $n_c$. Only logit inputs are clipped to [0.0001, 0.9999].
4. **`personal_pava` (Unpooled Personal Isotonic):** Weighted PAVA fitted solely on participant $k$'s training prefix (`14d`, `30d`, `60d`, `153d Apr–Aug`, or `monthly` expanding windows). Each absent target tier uses LOPO at that tier. There is no minimum sample count. The combined fallback map need not remain monotone.
5. **`hier_eb_shift` (Proposed Hierarchical Empirical-Bayes Logit Shift):**
   Let $\eta_{-k}(c) = \operatorname{logit}(\hat{\mu}_{-k}(c))$ denote the fixed shape prior from the other 7 profiles. Each participant $k$'s personal curve is modeled as a 1-parameter shift in log-odds space:
   $$\operatorname{logit}\big(p_k(c)\big) = \eta_{-k}(c) + \delta_k, \qquad \delta_k \sim \mathcal{N}(0, \tau_{-k}^2)$$
   The prior variance $\tau_{-k}^2 = \operatorname{mean}_{j \ne k}(\hat{\delta}_j^2)$ is estimated empirically strictly on the 7 training profiles (`tau2` spans `0.0614` to `0.1185` across folds). On target profile $k$'s available prefix $\{(c_i, y_i)\}_{i=1}^{n_k}$, $\hat{\delta}_k$ maximizes the penalized log-likelihood (solved via Newton-Raphson):
   $$\mathcal{L}_k(\delta) = \sum_{i=1}^{n_k} \Big[y_i(\eta_{-k}(c_i)+\delta) - \log\big(1 + e^{\eta_{-k}(c_i)+\delta}\big)\Big] - \frac{\delta^2}{2\,\tau_{-k}^2}$$
   Peer offsets for the prior second moment are first regularized with variance 10 against the same pooled peer curve. The prior is a plug-in approximation. It does not subtract estimation noise.
6. **`hier_eb_platt` (2-Parameter EB Logit Scale + Shift):** Extends the model to $\operatorname{logit}(p_k(c)) = a_k + b_k\,\eta_{-k}(c)$ with quadratic ridge penalties $a_k^2 / (2\tau_a^2) + (b_k - 1)^2 / (2\tau_b^2)$. Intercept variance uses the same peer estimate. Slope variance is fixed at 0.15.
7. **Partial pooling sensitivity.** The supplied CSV lacked a generating script. Its archived copy under superseded/ is excluded from findings. The replacement uses April–June profile-tier counts and seven-peer PAVA as the prior. For m pseudo-observations we divide own successes plus m times peer probability by own count plus m. Missing tiers use the peer probability. No further monotonicity constraint is applied. On 14,877 July–August attempts, Brier was 0.175890 at m=0, 0.175822 at m=5 and 0.176332 at m=250. The small differences are descriptive.

### Uncertainty Quantification
Within each profile we sample as many practice days as observed with replacement, pairing model predictions within day. The 2,000 draws use seed 20261213. Brier differences use totals divided by resampled item counts. Marks use sums. Ordered draws 51 and 1950 give approximate 95% intervals (legacy baseline uses 50 and 1950). These condition on fixed predictions and eight profiles. They exclude refitting, serial dependence across days and multiplicity adjustments. Frozen contrasts and monthly comparisons include intervals for both outcomes. Prefix tables give +4/−1 marks intervals versus LOPO only. Other prefix scores, CV and scenario results are descriptive.

---

## 4. Consecutive-Gap Timing Sensitivity (`timing_sensitivity.py`)

We used file order within each profile, set and practice date. Sorting first would hide ordering errors. The audit found no consecutive duplicate or decreasing timestamps.

$$\Delta t_{i} = t_i - t_{i-1} \quad \text{for } i \ge 2 \text{ within a set-date block}$$

- **Structural audit:** First items per set-date block have no predecessor start timestamp (`1,583 missing_starts`). Across the remaining `74,967` positive gaps, `10,767` rows deviate from sequential `1..K` ordering (`q_step_down = 367`), and `1,517` gaps exceed `20 min` (up to `20,970.2 s ≈ 5.8 h`), consistent with possible interruptions.
- **No three-hour cap:** Per project constraints, no three-hour filter was applied. Instead, timing robustness was tested across five upper cutoffs (`5 min = 300 s`, `10 min = 600 s`, `15 min = 900 s`, `20 min = 1,200 s`, `unrestricted`), stratified by subject (`Maths`, `Physics`, `Chemistry`) and decision (`Attempt`, `Skip`).
- Logistic regression uses log seconds, confidence divided by ten, subject and profile indicators. Inverse-Hessian standard errors ignore clustering. All five 95% Wald intervals cross zero. No prospective prediction follows.

---

## 5. Skip Exclusion Diagnostics and Manski Bounds (`skips_and_bounds.py`)

The 13,177 skip rows contain populated answers and keys. Exactly 3,294 match (24.9981%). We found zero timestamp matches in 11,380 earlier records. The files lack independent key-entry timestamps. These checks establish neither random guessing nor contemporaneous capture.

We replace missing-at-random imputation with **Manski (1990) worst-to-best identification intervals** for each confidence tier $c$:

$$\left[\frac{N_{\text{att,corr}}(c)}{N_{\text{att}}(c) + N_{\text{skip}}(c)},\;\; \frac{N_{\text{att,corr}}(c) + N_{\text{skip}}(c)}{N_{\text{att}}(c) + N_{\text{skip}}(c)}\right]$$

supplemented by explicit parametric scenarios (`p = 0%`, `15%`, `25%`, `70% of profile attempt rate`, `MAR 100% of profile attempt rate`, and `100%`) under `(+4,-1)`, `(+3,-1)`, and `(+4,-2)`, noting explicitly that these counterfactuals exclude timing opportunity cost. The two matched-rate scenarios assume a 25% fallback before scaling for 62 unmatched skips. Logged skip fields appear only as an unverified sensitivity scenario. The bounds describe possible full-pool accuracy, not sampling intervals.

---

## 6. Prospective Fixed-Budget Design & Power (`prospective_power.py`)

To test whether a solver predicts the *marginal value of another minute* ($\Delta P_{60}$) causally without lookahead leakage or end-of-block confounding, we analyze a two-level design (full details in `PROSPECTIVE_PILOT_PROTOCOL.md`):

1. **Item-level variance reduction via locked provisional answer $A_0$:** Comparing between-arm accuracy difference-in-differences against within-trial accuracy deltas ($\Delta Y_i = Y_{1,i} - Y_{0,i}$) in `3,000` Monte Carlo trials (`30%` immediate-stop / `70%` extra-`60 s`, `N = 120..800`, true `next_step` interactions `15 pp` and `20 pp`, baseline non-ceiling accuracy `0.35`, `4%` right-to-wrong slip).
2. **Fixed-`3,600 s` session budget simulation (`2,000` sessions of `70` items, `75 s` initial pass):** Evaluates UI elicitation tax (`0 s`, `2 s`, `5 s`, `10 s`) when stopping early allows reaching later unseen items at the end of the fixed clock (`opp_cost_60s ≈ 1.48` marks/min). Clearly separated from empirical results as a **model-based design simulation**.
