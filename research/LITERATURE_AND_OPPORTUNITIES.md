# Related Literature and Open Research Questions

**Project:** *The Value of Another Minute*  
**File:** `research/LITERATURE_AND_OPPORTUNITIES.md`  
**Note:** Bibliographic and claim checks used indexed records, abstracts, and available papers. See the 18 references in [the manuscript](../paper/MANUSCRIPT.md). Manski (1990) was checked at the metadata level only. The bounds below follow directly from counting possible successes, and prospective questions represent proposed extensions rather than priority claims.

---

## 1. Established Scientific Literature Close to This Question

| Thread | Key Works | What Prior Work Already Established | Relevance Relative to *The Value of Another Minute* |
|---|---|---|---|
| **Strategic monitoring & report regulation** | Koriat & Goldsmith (1996), *Psychol. Rev.* (`10.1037/0033-295X.103.3.490`); Koriat & Bjork (2005, `10.1037/0278-7393.31.2.187`; 2006, `10.3758/bf03193244`) | Humans regulate memory reporting using a confidence threshold tuned to accuracy incentives vs. penalties, while experiencing systematic *illusions of competence* during study. | Treats free-report withholding mainly on static memory items rather than multi-step STEM problem solving under real negative-marking cutoff shifts and hierarchical partial pooling. |
| **Meta-reasoning & giving-up rules** | Payne & Duggan (2011, `10.3758/s13421-010-0068-6`); Thompson et al. (2011, `10.1016/j.cogpsych.2011.06.001`); Ackerman (2014, `10.1037/a0035098`); Ackerman & Thompson (2017, `10.1016/j.tics.2017.05.004`); Desender et al. (2018, `10.1177/0956797617744771`) | Initial *Feeling of Rightness* (FOR) predicts persistence; under Ackerman's *Diminishing Criterion Model*, solvers lower target stopping criteria as item time accrues; subjective confidence drives deliberate information seeking. | Focuses on stopping once a candidate feels "good enough" or unsolvable, without causally testing whether a masked mid-solve **marginal +60 s gain forecast** improves fixed-budget total score net of elicitation time. |
| **Effort & time allocation under limits** | Metcalfe & Kornell (2005, *RPL*, `10.1016/j.jml.2004.12.001`); Charnov (1976, *MVT*, `10.1016/0040-5809(76)90040-X`); Weitzman (1979, `10.2307/1910408`) | Charnov compares marginal returns with average returns, while Weitzman derives a reservation-value search rule; RPL shows learners prioritize intermediate difficulty where effort yields gains. | Observational retrospective logs (even with `solve_sec`) cannot test Charnov-style marginal stopping because longer completed times conflate difficulty, initial confidence, and hindsight. |
| **Resource-rational planning** | Callaway et al. (2022, *Nat. Hum. Behav.*, `10.1038/s41562-022-01332-8`); Russek et al. (2025, *Cogn. Sci.*, `10.1111/cogs.70119`) | Human thinking time in sequential planning and massive online chess correlates with computed Value of Computation (VoC) across board states. | Examines objective state-value approximations (e.g., chess engines where engine evaluations approximate the value of further computation) rather than self-monitored exam problems where both present success and marginal improvement are uncertain to the agent. |
| Calibration and utility | Zadrozny & Elkan (2002), Van Calster & Vickers (2015), Manski (1990) | Probability calibration, threshold-dependent clinical net benefit and partial identification motivate separate analyses. | In our fixed replay only changed submissions can change marks. This follows from score arithmetic. |
| **Adaptive test-time compute (AI analogy)** | Snell et al. (2024, `arXiv:2408.03314`); Damani et al. (2024 / ICLR 2025) | Input-adaptive compute allocation and difficulty-conditioned test-time search can outperform uniform inference budgets in selected settings in language models. | Structurally analogous to checkpoint persistence vs. moving on, but **cross-domain transfer from human exam practice to LLM compute routing remains untested**. |

---

## 2. Negative Findings and Constraints in the Empirical Data

Four findings in the eight-profile archive limit what the retrospective data can support:

1. **Calibration gains do not automatically translate into exam mark gains.** Under `+4/-1` ($p^* = 0.20$), `hier_eb_shift` improves Sep–Dec Brier over raw confidence on every profile (`+0.007112` aggregate, 95% CI `[+0.006092, +0.008101]`), yet the net `+25` marks contrast still has a day-bootstrap 95% CI spanning zero (`[-21, +73]`) while `92.67%` of attempts fall in `60%–100%` confidence (`58,726 / 63,373`), far from $p^*$.
2. Cold-start LOPO increased Brier error on p03 and p06 relative to raw confidence and cost p02 twelve marks [−19, −6] at +4/−1.
3. After 14 calendar days personal PAVA lost 177 marks to LOPO [−262, −91]. The earlier all-eight pooled baseline is a separate comparison (+5 frozen, −1 rolling).
4. Across five cutoffs the largest absolute adjusted z was 1.81. The analysis cannot establish why durations differ, prove absence of association or identify an effect of continuing.


---

## 3. Specific Scope of This Study

Two narrow questions summarize the completed and proposed contributions:

### 3.1 Hierarchical Empirical-Bayes Boundary Shrinkage (Completed)
- **Question.** How sensitive are threshold decisions to sparse personal histories? The replacement pseudo-count check shows small validation differences and does not establish general failure.
- The full adaptation shift improved Brier error on all eight profiles relative to raw confidence. At +4/−1 the shift gained 28 marks [13, 44] over seven-peer LOPO. Its advantage over raw confidence was uncertain (+25 [−21, 73]).
- **Primary Limiter:** Limited to `63,373` attempt-only observations; excluded `13,177` skips create a `17.21 pp` overall Manski accuracy interval (`[59.06%, 76.28%]`) and `64.73 pp` ambiguity at `40%` confidence.

### 3.2 Masked Marginal-Value Checkpoints Net of Elicitation Cost (Proposed)
- **Gap:** Ackerman (2014), Thompson et al. (2011), and Payne & Duggan (2011) show that initial confidence and fluency regulate giving up, while Russek et al. (2025) tie duration to *external* engine VoC in chess. Our proposed test asks whether these cues predict additional benefit under a fixed exam budget.
- **Proposed test.** Compare randomized continuation within cue strata, then compare total session scores. At 350 total checkpoints simulated paired power ranges from 65.8% to 91.9% depending on the effect. At 500 it ranges from 79.8% to 98.1%. These simulations cannot establish a viable human policy.
