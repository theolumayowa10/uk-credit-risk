# Pre-registration: UK Corporate Distress Early-Warning

**Status: FROZEN. Approved by Mayowa on 27 December 2026 at 07:49 UTC, before any Stage 2 data was fetched.** This text is not edited again. Its SHA-256 is recorded in PREREGISTRATION.sha256. Later changes go in DEVIATIONS.md with a date and a reason.

## 1. Question

Using only what a lender could have read on the day, can filed accounts rank UK companies by their risk of entering insolvency in the next 12 months, well enough to improve a lending decision?

**Reader:** a head of credit risk at a UK lender deciding which sectors or segments to tighten or loosen.

## 2. What has already been seen

- Stage 0 counted which figures small companies file. The two API trials (stage0b, stage0c) tested whether accounts can be fetched for failed and surviving companies.
- Those trials showed accounts type, filing dates and recovery rates for failed and surviving companies side by side. **No financial ratio has been compared between the two groups, and no model has been fitted.**
- The sample sizes in section 5 use insolvency start dates from the trial logs.

## 3. Outcome

**Failure (1):** the company's first qualifying insolvency case starts within 12 months after the observation date.

- Qualifying cases, from the Companies House insolvency API: compulsory liquidation, creditors' voluntary liquidation, administration, corporate voluntary arrangement, administrative receivership, receivership.
- Start date: the earliest of wound-up-on, ordered-to-wind-up-on, administration-started-on, voluntary-arrangement-started-on, instrumented-on.
- A petition date is not used as the start. A receiver-manager appointment alone does not count.
- **Members' voluntary liquidation is not failure.** The company is solvent.
- **Strike-off without insolvency is not failure (0).** It is reported separately, because some strike-offs hide unpaid debts.

Insolvency is not the same as loan default. Many borrowers default without entering insolvency, so predicted risks here are lower than a bank's default rates.

## 4. Observation dates and time split

One row is one company on one observation date. All features use filings made before that date.

| Use | Observation date | Failure window |
| --- | --- | --- |
| Train | 1 December 2022 | 2 December 2022 to 1 December 2023 |
| Train | 1 December 2023 | 2 December 2023 to 1 December 2024 |
| Validation | 1 December 2024 | 2 December 2024 to 1 December 2025 |
| Test | 1 December 2025 | 2 December 2025 to 1 December 2026 |

- Failure windows do not overlap, and there is no random split.
- The test set is scored **once**, after the model, calibration and cut-off are fixed and their files hashed.
- A company can appear on several dates, as it would in a lender's book. A sensitivity check removes test companies that were also in training.

## 5. Population and sample

**In scope on an observation date:** private and public limited companies that were incorporated on or before it, not yet dissolved, and with no insolvency or solvent liquidation already started.

**Scored:** the latest accounts filed in the 24 months before the date are non-dormant, a tagged version can be fetched, and it contains current assets (or a part of them), short-term creditors or net current assets, and net assets or equity.

**Excluded from the model:** finance and insurance (SIC divisions 64 to 66), whose balance sheets work differently, and companies whose only SIC code is 99999 (dormant). Real estate stays in as its own sector, and headline results are repeated without it.

**Not scored:** in-scope companies without usable accounts. They are never dropped silently. Their number and failure rate are reported by sector, and the lending rule sends them to manual review.

### Survivorship

The sample is drawn from everyone who could have been alive on the dates, including companies that have since disappeared:

| Group (register position on 26 December 2026) | Frame | Planned draw |
| --- | --- | --- |
| Insolvency-related status | 113,244 | 12,000 |
| Dissolved since 2 December 2022, in four yearly groups | To be listed in Stage 2 | 36,000 (9,000 per group) |
| Active | 4,767,259 | 10,000 |
| Strike-off proposed | 386,657 | 3,000 |

- Each company gets a weight: one divided by its chance of selection. For dissolved companies with no qualifying insolvency, accounts are fetched for a random one in six, and their weight is multiplied by six.
- Today's register position decides only the chance of being sampled. It is never a feature.
- Random seed: 20261228.

**Expected size.** From the trial logs, the first group alone should hold roughly 1,700 training, 2,200 validation and 2,000 test failures with accounts. These are rough: they rest on 300 companies, and sector exclusions will lower them.

**Minimum before any model is fitted:** 1,000 training, 500 validation and 500 test failures that can be scored. If a count falls short, the draw continues down the same random order. If it still falls short after doubling, the project stops and reports why.

## 6. Features

| Group | Feature |
| --- | --- |
| Liquidity | Working capital divided by total assets; cash divided by total assets |
| Leverage | Total liabilities divided by total assets; negative net assets (yes or no) |
| Size | Log of total assets; log of employees plus one; accounts type (micro, small, larger) |
| Age | Log of years since incorporation |
| Sector | SIC section (letter), from the first SIC code |
| Change | Year-on-year change in net assets divided by total assets, from the comparative figures in the same filing |
| Timeliness | Months from balance sheet date to observation date; accounts filed more than nine months after the balance sheet date (yes or no) |

- **Interest cover is dropped.** It was in the original brief, but only 0.9% of non-dormant filings contained it in Stage 0. Its absence is a stated limit.
- **Change and timeliness are additions** to the original brief. Both are known on the observation date.
- Total assets are fixed plus current assets. Working capital is recalculated from current assets and short-term creditors, never read from the tagged sign, because about a third of negative figures were tagged as positive. Net assets are checked against the balance sheet in the same way, and rows that cannot be reconciled are flagged and counted.
- Missing values get a missing flag and the training median. Ratios are capped at the 1st and 99th percentiles of the training data.
- SIC codes are today's or the last recorded. A code may have changed since the observation date. This is a small leak that cannot be closed with free data.

## 7. Leakage controls, tested automatically

The build halts if any of these fails:

1. Every accounts filing date is before its observation date.
2. No feature comes from register status, dissolution date, insolvency record, sampling group or weight.
3. Medians, caps and scaling are calculated on training data only.
4. No failure window runs past the next observation date.
5. No company has a qualifying insolvency start on or before its observation date.
6. Test outcomes are kept in a separate file. Only the final scoring script may read it, and each opening is logged.

Two further checks are reported. With outcomes shuffled, the model should score an AUC close to 0.5. Any single feature with an AUC above 0.85 is investigated before the test set is opened.

## 8. Models

1. **No-accounts benchmark:** logistic regression on sector, age and accounts type only.
2. **Baseline:** logistic regression on all features, with an L2 penalty.
3. **Challenger:** gradient-boosted trees (LightGBM), 40 random settings.

Settings are chosen by fitting on the 2022 date and scoring the 2023 date, using weighted log loss. Both models are then refitted on all training rows.

**Choosing between 2 and 3, on validation data only.** The challenger wins only if its AUC is higher by more than 0.01 at the lower end of the 95% interval, and its expected cost is no higher. Otherwise logistic regression is kept.

**Calibration:** logistic recalibration on the validation set, using sampling weights so that predicted risks match real failure rates.

## 9. Metrics

All metrics use sampling weights. Intervals are 95%, from 2,000 bootstrap samples of companies within sampling groups.

- **Main:** AUC, the chance that a failed company is ranked as riskier than a surviving one.
- **Calibration:** observed failures divided by predicted failures, and calibration slope.
- **Decision:** expected cost per £100,000 of lending, against the alternatives in section 11.
- **Also reported:** average precision, share of failures found in the riskiest 5% and 10%, and results by sector, size and accounts type.

## 10. Success rule, applied once to the test set

| Test | Must hold |
| --- | --- |
| A. Ranks well | Lower end of the AUC interval is at least 0.70 |
| B. Accounts add value | Lower end of the AUC gain over the no-accounts benchmark is above 0.02 |
| C. Risks are believable | Observed divided by predicted failures is between 0.80 and 1.25, and slope is between 0.80 and 1.20 |
| D. Saves money | The saving against each simple alternative in section 11 is above zero at the lower end of its interval |

- **Success:** all four hold.
- **Ranking only:** A and B hold, but C or D fails. The result may be used to compare segments, not to set prices or cut-offs.
- **Not successful:** A or B fails. The write-up says so, and still ends in a decision.

The thresholds are judgements, not published standards.

## 11. Cost assumptions

Example: a £100,000 unsecured loan for 12 months, the same size for every company.

| Item | Base case | Source |
| --- | --- | --- |
| Margin lost by declining a good borrower | 2.86% (£2,860) | [6.61% rate on new SME loans, July 2026](https://www.bankofengland.co.uk/statistics/money-and-credit/2026/july-2026), minus [3.75% Bank Rate that month](https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/2026/july-2026) |
| Loss from a missed failure | 90% (£90,000) | Judgement, informed by [Insolvency Service research on 2,717 liquidations](https://www.gov.uk/government/publications/creditors-voluntary-liquidation-cvl-research-report-for-the-insolvency-service/cvl-research-report-for-the-insolvency-service): unsecured creditors were paid something in 10% of cases, and the median payment in those was 9% |

- One missed failure costs roughly as much as declining 31 good borrowers.
- **Cut-off:** decline when calibrated risk exceeds margin divided by (margin plus loss), which is **3.08%**. It comes from the costs, not from tuning.
- The 90% allows for repayments and guarantees that the research does not cover. That allowance is not sourced.
- The margin ignores running costs, fees and capital, so the true cost of declining a good borrower is probably lower.

**Simple alternatives:** lend to everyone, and apply the same cut-off to the no-accounts benchmark.

**Sensitivity:** loss of 40%, 60%, 75%, 90% and 100%, crossed with margins of 1.5%, 2.86% and 5%. The write-up states the range over which the decision holds.

## 12. Sector and segment decision

Segments are SIC section by accounts type. Those with fewer than 30 test failures are merged into "Other".

- **Tighten:** the segment's observed failure rate is above the portfolio average, its 95% interval excludes the average after Holm correction, and predicted risk points the same way.
- **Loosen:** the same, below the average.
- **No change:** everything else.

## 13. Sensitivity checks

Each is reported whatever it shows. None can change the verdict.

1. Without real estate.
2. Without test companies that were also in training.
3. Without strike-offs in the failure window.
4. Sampling weights capped at the 99.5th percentile.
5. Failure defined as liquidation only.

## 14. Known limits

- Balance sheets are often over a year old when insolvency begins. This is a yearly risk ranking, not a live alarm.
- One test year cannot show how the model behaves in a different economy.
- Training accounts include the pandemic period.
- Insolvencies recorded late may be missing from the end of the test window.
- Failures found among currently "Active" companies carry very large weights and can move results. Check 4 tests this.

**Do not use this model** to decide on a single company without review, for finance companies, sole traders, partnerships or companies without recent accounts, or as a regulatory default model.
