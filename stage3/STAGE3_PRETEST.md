# Stage 3 so far: models locked, test year still sealed

**27 December 2026. These are validation-year results, not the final answer.** Failures are those between 2 December 2024 and 1 December 2025. The same year was used to choose and calibrate the model, so these figures flatter it.

## Result

Boosted trees beat logistic regression and were chosen under the pre-registered rule. On the validation year they pass all four success tests, but two of those are easier here than they will be on the test year.

| Success test | Needed | Validation year | Fair test? |
| --- | --- | --- | --- |
| A. Ranks well (AUC) | Lower end at least 0.70 | 0.818 (0.797 to 0.836) | Mostly. The year helped choose the model |
| B. Accounts add value (AUC gain over the no-accounts benchmark) | Lower end above 0.02 | +0.143 (0.122 to 0.164) | Mostly |
| C. Risks are believable (observed over predicted; slope) | 0.80 to 1.25; 0.80 to 1.20 | 1.00; 1.00 | **No.** Calibration forces both to 1.00 |
| D. Saves money, per £100,000 lent | Above zero | £109 (£76 to £145) | **Partly.** The cut-off uses risks calibrated on this year |

Ranges are 95% intervals.

## How the models compare

| Model | Training AUC | Validation AUC |
| --- | --- | --- |
| No accounts (sector, age, accounts type) | 0.687 | 0.675 |
| Logistic regression | 0.807 | 0.784 |
| Boosted trees | 0.873 | 0.818 |

- The boosted model leads logistic regression by 0.034 (0.022 to 0.045). The rule needed a lower end above 0.01 and no higher cost.
- Its drop from 0.873 to 0.818 shows some overfitting.

## What it would mean for a lender

At the pre-registered cut-off of 3.08% risk, on the validation year:

- It declines 4.7% of companies that can be scored, and catches 37% of failures.
- About 5.6% of declined companies fail within a year, so roughly 17 good borrowers are turned away for each failure avoided. That pays only because a missed failure is assumed to cost about 31 times a lost margin.
- The riskiest 10% of companies contain 52% of failures.
- The no-accounts benchmark never reaches the cut-off, so it lends to everyone. The two pre-registered alternatives are therefore the same thing here, and test D has one real comparison, not two.
- The saving stays positive across all 15 combinations of loss and margin, but falls to £6 per £100,000 at the least favourable one.

## What drives the ranking

Liabilities relative to assets, number of employees, total assets and the age of the balance sheet carry most of the weight. More employees goes with more risk. A likely reason is that many companies without staff barely trade, but the data cannot confirm that.

## Leakage checks

- **Shuffled outcomes:** average AUC was 0.50 for both models over 20 shuffles, as it should be.
- **Single inputs:** the strongest, employees, reaches 0.70, below the 0.85 alarm level.

## Warnings before the test year

1. **New companies look weaker.** For the 1,022 validation companies that were not also in training, AUC is 0.761 (0.678 to 0.829), and the model loses £17 per £100,000 (range: £53 loss to £25 gain). With 104 failures this is uncertain, but it is the figure closest to lending to applicants the model has never seen.
2. **One pre-registered check does nothing.** Capping weights at the 99.5th percentile changes nothing, because that is already the largest weight. I added a check that caps them at 100 and logged it. Ranking holds at 0.799 (0.779 to 0.819). That cap distorts the failure rate, so only its ranking figures mean anything.
3. **Risk is overstated for real estate** (0.31% predicted, 0.12% observed) and understated for retail and wholesale (0.84% predicted, 1.11% observed).

## What is locked

`locked/LOCK.json` holds the hash of the models, database, sealed file and every script that affects the result. The test script refuses to run if any of them changes, or if the sealed file has already been opened. I tested both refusals, and a full run, on invented outcomes.

Running it scores the test year once. After that the verdict stands, whatever it is.
