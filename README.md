# The Value of Another Minute

An offline calculator and practice log for multiple-choice questions with negative marking.

[Read the study](https://utkarsh0372.substack.com/p/would-you-spend-another-minute-on) · [Download the toolkit](https://github.com/rrai037225-art/the-value-of-another-minute/archive/refs/heads/main.zip) · [Report a problem](https://github.com/rrai037225-art/the-value-of-another-minute/issues)

## One answer, three scoring rules

Suppose you have four options, exactly one is correct and you choose uniformly at random. What is that answer worth?

| Correct | Wrong | Break-even probability | Expected marks at 25% |
| ---: | ---: | ---: | ---: |
| +4 | −1 | 20% | +0.25 |
| +3 | −1 | 25% | 0.00 |
| +4 | −2 | 33⅓% | −0.50 |

A blank earns zero throughout. If a correct answer earns *w* marks and a mistake costs *l*, the expected score at probability *p* is **p(w + l) − l**. The sign changes at **l / (w + l)**.

Open **[index.html](index.html)** after extracting the ZIP. Change the penalty while holding the probability fixed. The calculator assumes you already have an answer and can submit it immediately.

## Which answers did you change?

I built the [practice log](Practice.html) to keep a record of the answer I would have given before spending more time on a problem. A final score alone hides how often I changed a right answer to a wrong one.

1. Open **Practice.html** in a browser. Choose a subject. Leave the participant field blank for solo use, or enter a private alias.
2. Enter your best choice, confidence and decision. Under **Compare first and final choices**, record whether you know the next step and select **Lock checkpoint**.
3. Continue within your normal time budget. Update the final choice and select **Add question**. You can also log an answer directly without locking a checkpoint.
4. After the set, apply the full answer key in question order. Use a dash for an unknown skipped key. Save the report before exporting.

The practice report uses **+4 / −1 / 0** regardless of the calculator selection. Its Brier score is the mean squared difference between confidence as a probability and the outcome (1 for correct, 0 for wrong) on graded attempts. Lower is better.

### Reading an export

These examples are fictional. Both finish with a different answer, but their effects cancel.

| First choice | Final choice | Key | Change in marks |
| :---: | :---: | :---: | ---: |
| B | D | D | +5 |
| A | C | A | −5 |

Compare `checkpoint_answer` and `answer` against `key` for attempted questions. For a skip, `skip_key` is available only if supplied with a recorded choice or checkpoint. Skips earn zero. A blank field means the value is unavailable.

The log has no timer. A changed answer shows what happened on that question. It cannot tell you how many marks you might have earned on the next one.

## Local storage

Both pages run without a server, account or network connection. Practice entries use browser storage. Keep one tab open and export before moving the files, clearing browser data or changing participants. Export clears Recent and retains the latest CSV locally for recovery. Check the downloaded file before closing the tab.

The repository contains the tools only. Keep real answers, participant details and exam materials out of issues and pull requests.

## Tests

Run `node check.cjs` in the extracted folder. No packages are required. The checks cover scoring thresholds, participant changes, checkpoints, skipped questions, grading, CSV export and recovery.

[Join the discussion on LinkedIn](https://www.linkedin.com/feed/update/urn:li:activity:7537960262335746048/) about how you decide when to keep working on a problem.

Maintained by [Utkarsh Rai](https://github.com/rrai037225-art). I used AI assistance for implementation and testing.
