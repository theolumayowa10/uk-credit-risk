# Stage 2 result: data fetch and DuckDB build

**27 December 2026. The database is built, and all halting checks passed. No model has been fitted, and test-year outcomes are sealed.**

## Can the study go ahead?

Yes. Every pre-registered minimum was met without extending the sample.

| Use | Observation date | Rows in scope | Scored rows | Scored failures | Minimum |
| --- | --- | --- | --- | --- | --- |
| Train | 1 Dec 2022 and 1 Dec 2023 | 38,410 | 22,714 | 1,870 | 1,000 |
| Validation | 1 Dec 2024 | 18,077 | 10,039 | 1,493 | 500 |
| Test | 1 Dec 2025 | 16,441 | 8,667 | 1,850 | 500 |

The build prints the test failure count to check the minimum. While tracing an apparent shortfall against official statistics, I also listed insolvency start dates by year and sampling group, which included 2026 starts. That showed counts only, with no link to accounts figures, and nothing was changed because of it.

## Does the sample match the real world?

Reasonably well. Weighted up, it represents about as many insolvencies as official statistics count.

| Failure window | Sample estimate | Official count, nearest calendar year |
| --- | --- | --- |
| Dec 2022 to Nov 2023 | 25,800 | 26,398 in 2023, without Northern Ireland |
| Dec 2023 to Nov 2024 | 25,000 | 25,421 in 2024 |
| Dec 2024 to Nov 2025 | 25,000 | 25,561 in 2025 |

This is a rough comparison. The windows are a month apart from calendar years, and official counts cover more than limited companies and use some registration dates. Official figures are the England and Wales, Scotland and Northern Ireland totals in the [Insolvency Service commentary for December 2025](https://www.gov.uk/government/statistics/company-insolvencies-december-2025/commentary-company-insolvency-statistics-december-2025), read through a summarising tool. Check them by eye before publication.

## What the checks found

- **All 39,130 tagged accounts files could be read**, and each matches the hash recorded at download. Another 2,632 filings had no tagged version.
- **Signs were wrong often enough to matter.** Working capital was corrected on 6.5% of scored rows and net assets on 5.3%.
- **Net assets do not reconcile on 4.5% of scored rows.** These are flagged and kept.
- **Figures agree across years.** Where two consecutive filings were held, last year's net assets matched the earlier filing in 94.5% of 21,311 pairs, and working capital in 90.0% of 20,553. In a hand check of 14 mismatches, most mismatches looked like restated or reclassified figures, but some are probably reading errors.
- **Nine deliberate faults were each caught**, including late accounts, an insolvency field passed to the features, and test outcomes left in the main file. Every one stopped the build.

## What a lender should know now

1. **The model will cover about half the market.** By weight, 51% of in-scope company-dates can be scored. The largest gap is companies with no accounts in the past 24 months (27%).
2. **It will reach most failures, but not all.** Scored companies account for 81%, 78% and 75% of failures in the three train and validation years.
3. **Failure is rare.** The weighted rate among scored companies is 0.84%, 0.77% and 0.72% a year. The pre-registered decline cut-off is 3.08%, so the model may decline few companies.
4. **Strike-off is far more common than insolvency:** 12% to 14% of in-scope companies a year. It is not counted as failure, and some strike-offs hide unpaid debts.

## Main weakness

**The failures are worth fewer than they look.** Failed companies that have since been dissolved each stand for about 430 to 530 companies, against about 9 for those still on the register. After weighting, the 1,870 training failures carry roughly the information of 717, and the 1,493 validation failures that of 605. Intervals will be wider than the raw counts suggest, which makes the Stage 3 success rule harder to pass. The test year cannot be checked without opening it.

Cash is missing on 51% of scored rows because many small companies do not tag it. Its missing flag will matter in Stage 3.

## Where things are

- `outputs/distress.duckdb`: star schema with 2 fact tables, 5 dimension tables, training medians and caps, and 2 audit tables
- `outputs/sealed/SEALED_test_outcomes.duckdb`: to be opened once, in Stage 3, with each opening logged
- `outputs/checks.csv`: every check and its result
- `outputs/accounts_download_manifest.csv`: download time, file name and SHA-256 of every accounts file
- `IMPLEMENTATION_NOTES.md`: choices the pre-registration left open
- `etl/`: all code, numbered in running order
