# The Value of Another Minute

An offline calculator, practice log, statistical analysis pipeline, and research note on deciding when to answer, skip, or spend another minute under negative marking.

[Paper (HTML)](https://rrai037225-art.github.io/the-value-of-another-minute/paper/) · [Paper (PDF)](https://rrai037225-art.github.io/the-value-of-another-minute/paper/MANUSCRIPT.pdf) · [Zenodo DOI (`10.5281/zenodo.25225767`)](https://doi.org/10.5281/zenodo.25225767) · [Substack Essay](https://utkarsh0372.substack.com/p/would-you-spend-another-minute-on) · [Interactive Calculator](https://rrai037225-art.github.io/the-value-of-another-minute/) · [Practice Log](https://rrai037225-art.github.io/the-value-of-another-minute/Practice.html)

![Adaptation horizon curves and penalty-threshold score stability](research/figures/fig2_adaptation_learning_curves.svg)

---

## One answer, three scoring rules

Suppose you have four options, exactly one is correct, and you choose uniformly at random. Under standard negative marking, a blank earns zero while a correct answer earns *w* and a wrong answer costs *l*:

| Correct | Wrong | Break-even probability | Expected marks at 25% |
| ---: | ---: | ---: | ---: |
| +4 | −1 | 20% | +0.25 |
| +3 | −1 | 25% | 0.00 |
| +4 | −2 | 33⅓% | −0.50 |

The expected score at probability *p* is **p(w + l) − l**, changing sign at **l / (w + l)**. Open **[index.html](index.html)** to compare scoring rules interactively.

## Paper and summary of results

The paper ([`paper/MANUSCRIPT.pdf`](paper/MANUSCRIPT.pdf)) evaluates `76,550` practice decisions collected across eight anonymised student profiles between April and December 2026 (`36,884` April–August attempts for fitting, `26,489` September–December attempts for out-of-sample testing, and `13,177` skips held outside model fitting).

Across all eight held-out profiles, pooling naive cross-participant calibration (`lopo_shared`) lowers aggregate Brier error relative to raw confidence (`+0.002217`) but worsens calibration on well-calibrated or underconfident profiles (`p03`, `p06`) and costs `p02` twelve marks under `+4/−1`. Unpooled personal isotonic calibration overfits sparse low-confidence cells and loses `177` marks after 14 days of history. A one-parameter empirical-Bayes shift on log-odds improves Brier score over raw confidence on every profile (`+0.007112`, 95% interval `[+0.006092, +0.008101]`) and gains `28` marks `[+13, +44]` over the frozen seven-peer baseline (`+33` `[+13, +54]` under monthly refitting). Against raw confidence directly, however, aggregate score intervals still span zero (`+25` `[−21, +73]`) because `93.07%` of test attempts occur at `60%` or higher confidence—well above the `20%` break-even threshold.

Separate analyses examine timing and omitted skips. Across five gap cutoffs (`5` minutes through unrestricted), confidence-adjusted solving time shows no conclusive association with correctness (`max |z| = 1.81`). Because skipped items lack verified pre-solution key timestamps, total-pool accuracy lies inside a `59.06%–76.28%` Manski interval (`14.69%–79.42%` at `40%` confidence). Finally, [`research/PROSPECTIVE_PILOT_PROTOCOL.md`](research/PROSPECTIVE_PILOT_PROTOCOL.md) specifies and simulates a future randomized checkpoint experiment (not yet executed).

## Interactive practice log (`Practice.html`)

I built [`Practice.html`](Practice.html) to record what a solver would have answered *before* investing extra time on an uncertain question:

1. Open **[Practice.html](Practice.html)** in any browser. Choose a subject and leave the participant field blank for solo use, or enter a private alias.
2. Enter your best choice, confidence, and decision. Under **Compare first and final choices**, mark whether you know the next step and select **Lock checkpoint**.
3. Continue within your normal time budget, update your final choice, and select **Add question**. After the set, enter the full answer key in question order (`-` for unknown skipped keys) and export the CSV.

Both HTML tools run completely locally without a server or account. Entries stay in browser storage on your device.

## Code and reproducibility

Raw practice logs from individual students are kept private and are not part of this repository. All code under `research/` includes an automated test mode using synthetic fixtures, alongside the `15` aggregate CSV tables (`research/tables/`) and `4` vector figures (`research/figures/`):

- `node check.cjs` — verifies calculator rules, browser state, CSV export, and grading logic in `index.html` and `Practice.html`.
- `python3 research/run_all.py --self-test` — runs the entire statistical and figure pipeline on temporary synthetic logs without touching empirical tables.
- `python3 research/run_all.py <logs_dir> --with-baseline-repro` and `python3 research/verify_release.py <logs_dir>` — reproduces and cross-checks all tables, bootstrap intervals, and manuscript figures against a compatible private compilation.

## Scope and limits

Only aggregate statistics and anonymised model summaries are published here; keep real answer sheets, student identifiers, and raw logs out of public issues and pull requests. All prospective checkpoint results in Section 6 are simulation calculations for experimental planning, not empirical human trials.

Maintained by [Utkarsh Rai](https://github.com/rrai037225-art) ([ORCID `0009-0007-0251-7790`](https://orcid.org/0009-0007-0251-7790) · [LinkedIn](https://www.linkedin.com/in/utkarsh-rai-08b8a7379/) · [Substack](https://utkarsh0372.substack.com)), who formulated the research questions, compiled the dataset, and owns all analytical choices and interpretation. Archived on [Zenodo (`v1.0.0`, DOI `10.5281/zenodo.25225767`)](https://doi.org/10.5281/zenodo.25225767). AI coding and editing assistance was used for Python implementation, verification checks, plotting helpers, and manuscript copy editing.
