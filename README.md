# UK Corporate Distress: Credit Risk Early Warning

Can the accounts that UK companies put on the public register tell a lender which of them will fail in the next 12 months? This project fixes the test in advance, scores 8,667 companies in a year the model had never seen, and turns the ranking into a lending decision with a cost attached.

![Overview page of the dashboard](stage4/preview/v6_light_1_overview.png)

## Question

A head of credit risk has to decide which sectors to tighten, which to loosen, and which borrowers to look at twice. **Using only what was on the public register on the day, can filed accounts rank companies by their risk of entering insolvency within a year, well enough to improve that decision?**

## Short answer

**Yes for ranking. The money saved is real but small, and it is not yet proven for new customers.**

- The riskiest 10% of companies contained **54% of the failures**.
- Given one company that failed and one that survived, the model ranks the failed one as riskier about **83% of the time** (AUC 0.832, 95% interval 0.819 to 0.844).
- Declining companies above a 3.08% risk of failure cuts the expected cost from £593 to £522 per £100,000 lent. That is a **saving of £71** (£51 to £90).
- For companies the model had not also seen in training, the saving falls to £31, and its range includes zero (−£2 to £62). That check rests on 331 failures, against 1,850 in the full test year.

## Data

Everything comes from Companies House, the official UK company register.

| Source | What it gave |
| --- | --- |
| Company snapshot, 26 December 2026 | The list of live companies to sample from |
| Companies House API | Dissolved companies, insolvency cases and filing histories |
| Filed accounts in tagged (iXBRL) format | 39,130 sets of accounts |

- **61,000 companies were drawn at random** from seven groups, including those that have since been dissolved. Leaving them out would have hidden most of the failures.
- Each sampled company carries a weight, so results describe the real population and not the sample. The sample's estimate of insolvencies came within about 3% of official counts in each of the three years compared.
- Failure means a formal insolvency that starts within 12 months: compulsory or creditors' voluntary liquidation, administration, receivership or a company voluntary arrangement. Solvent closures and plain strike-offs do not count.

| Use | Scoring date | Companies scored | Failures |
| --- | --- | --- | --- |
| Training | 1 December 2022 and 1 December 2023 | 22,714 (a company can appear on both dates) | 1,870 |
| Tuning | 1 December 2024 | 10,039 | 1,493 |
| Test | 1 December 2025 | 8,667 | 1,850 |

Failed companies were sampled more heavily on purpose, so these counts are not failure rates. After weighting, 0.66% of scored companies failed in the test year. Some failures carry far more weight than others, so the training failures hold about as much information as 717 equally weighted ones.

## How I did it

1. **Checked that it was possible.** The original plan failed: bulk accounts are only offered for the last few days. I moved to the API and ran a trial to see whether failed companies' accounts were harder to get. The first trial was inconclusive. A second, on fresh companies, passed. [Both are reported](stage0c/REPEAT_RESULT.md).
2. **Wrote the rules first.** [The plan](stage1/PREREGISTRATION.md) fixes the outcome, the time split, the features, the costs and what would count as success. It was frozen before the study data was fetched. [Three later deviations](stage1/DEVIATIONS.md) are logged, and none can change the verdict.
3. **Built the database.** Python loads a DuckDB star schema, and the build stops if a check fails. Nine deliberate faults were planted, and each one stopped it. Wrong signs mattered: working capital had to be corrected on 6.5% of scored rows.
4. **Trained on 2022 and 2023, tuned on 2024, tested on 2025.** Boosted trees (LightGBM) beat logistic regression by enough to meet the rule set in advance. The strongest single clues were number of employees, liabilities compared with assets, and how old the balance sheet was.
5. **Opened the test year once to score it.** The model passed all four tests. The file was opened twice more afterwards, to build the dashboard, and [each opening is logged](stage3/outputs/openings.log).
6. **Built the Power BI report.** Three pages, in light and dark: where the risk is, how far to trust the model, and what the decision costs.

| Success test, fixed in advance | Needed | Result |
| --- | --- | --- |
| Ranks well (AUC) | Lower end at least 0.70 | 0.832 (0.819 to 0.844) |
| Accounts add value over sector, age and accounts type | Lower end of the gain above 0.02 | +0.154 (0.139 to 0.169) |
| Risks are believable | Observed over predicted 0.80 to 1.25; slope 0.80 to 1.20 | 1.00; 1.03 |
| Saves money | Lower end above zero | £71 (£51 to £90) |

## What I would do with this

**Use the ranking now. Trial the cut-off before relying on its saving.**

1. **Tighten** five segments that failed more often than average (0.66% a year) after correcting for multiple tests: hospitality with small-company accounts (2.21%) or micro accounts (1.26%), and manufacturing (1.83%), construction (1.13%) and wholesale and retail (1.09%) with small-company accounts.
2. **Look at loosening** three: information and communication with micro accounts (0.34%), professional services with micro accounts (0.29%), and real estate with small-company accounts (0.24%). Low insolvency is not enough on its own. Check defaults, pricing and security first.
3. **Send the rest of the riskiest 10% to a person.** Below the cut-off, the next 5.6% of companies hold another 22% of the failures. They fail at 2.5% a year, which is under the 3.08% break-even, so declining them all would cost more than it saves.
4. **Run the 3.08% cut-off as a trial on new customers**, because that is where the saving is unproven.

**Why two cut-offs.** The decline point comes from costs, and was fixed in advance: a £2,860 margin lost on a good borrower against £90,000 lost on a failure breaks even at a 3.08% risk. In the test year 4.4% of companies were above it. The 10% line has no such basis. It is a round reporting band named in the plan, and using it for manual review is my suggestion. A lender should set it by how many cases its team can read.

**What the decision costs.** The cut-off declines 4.4% of companies and avoids 32% of failures. About 20 good borrowers are turned away for each failure avoided, and the rule breaks even at about 31. On £100 million of equal-sized, unsecured 12-month loans to companies like these, the saving would be about £71,000. That rests on an assumed 90% loss when a borrower fails and a 2.86% margin. Across the 15 combinations tested, the saving per £100,000 ranged from £3 to £207.

![Decision page of the dashboard](stage4/preview/v6_dark_3_decision.png)

## Limits

**Do not use this model** to decide on a single company without review, for finance companies, sole traders or partnerships, for companies without recent accounts, or as a regulatory default model.

- **About half the market cannot be scored** (48% by weight), mostly because there are no recent accounts. Those companies need manual review.
- **79% of the test companies were also in training**, in earlier years. A lender's existing book looks like that. New customers do not.
- **Manufacturing risk is understated:** 0.94% predicted against 1.35% observed.
- **Insolvency is not loan default.** Many borrowers default without a formal insolvency, so real loss rates would be higher.
- **The 90% loss is partly judgement**, and it drives the size of the saving.
- **It is one test year.** Another economy could look different, and insolvencies recorded late may be missing from the final weeks.
- **It is a yearly ranking, not a live alarm.** Balance sheets are often more than a year old when a company fails.

## Tools

| Tool | What it did |
| --- | --- |
| Python | Fetched the records, read the accounts and ran the statistics |
| DuckDB (SQL) | Held the star schema and the quality checks |
| scikit-learn and LightGBM | Fitted the baseline and the chosen model |
| Power BI, DAX and Deneb | Built the report, its 42 measures and its charts |

## Check it yourself

`verify_results.py` recalculates the headline results from the published data and compares them with the recorded test result. It needs no key and no download.

```
pip install pandas numpy
python verify_results.py
```

| Folder | Contents |
| --- | --- |
| `stage0`, `stage0b`, `stage0c` | Feasibility check and the two trials |
| `stage1` | Frozen plan, deviations and [claims register](stage1/CLAIMS_REGISTER.csv), which traces the figures here to a script or source |
| `stage2` | Data pipeline, checks and results |
| `stage3` | Model code, locked model, its hashes and the test result |
| `stage4` | [Power BI report](stage4/README.md), its data and design documents |

**What is left out, and why.** The repository has no company names, register numbers or company-level scores that could be looked up, because publishing a failure risk against a real business could harm it. The database, the raw filings and the sample lists are therefore not here. Rebuilding them takes a free Companies House API key in `CH_API_KEY` and the numbered scripts in `stage2/etl`. A new run would use today's register, so its sample would differ.

The Stage 2 code was reformatted for publication. Rebuilding the database with it gave identical tables. The Stage 3 files are exactly as locked, so they still match the hashes in `stage3/locked/LOCK.json`.

Source: Companies House. The project is not connected with or endorsed by Companies House.
