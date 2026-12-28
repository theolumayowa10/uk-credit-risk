# API trial protocol (Stage 0b)

Written 26 December 2026, before any API key existed and before any API data was seen. It will not be edited after results are seen. Any change goes in DEVIATIONS.md with its date and reason.

## Question

Can accounts be recovered from the Companies House API about as often for companies that failed as for companies that survived? If not, a model built on that data would be biased, and the redesign stops.

## Groups: 600 companies in each

**Failed.** Companies dissolved between 1 December 2025 and 30 November 2026 that have an insolvent case.
- Source: Companies House advanced search, by dissolution date. The company snapshot cannot be used, because it lists live companies only.
- Draw: choose random dates (seed 20261226), list every company dissolved on each date, put the list in random order, and check each company's insolvency record until 600 qualify. If a day's list exceeds the search limit, split it by incorporation date so no company is dropped.
- Insolvent case: compulsory liquidation, creditors' voluntary liquidation, administration, corporate voluntary arrangement, administrative receivership or receivership. Members' voluntary (solvent) liquidation does not count.
- Reference date: the earliest start date recorded for the insolvent case. Companies without one are counted and reported.

**Survivors.** Companies with status "Active" in the 26 December 2026 snapshot (SHA-256 7b570c61842449d26d4ebfe05148470819f126e5aebbe1a7719ccedc6ae84333).
- Draw: simple random order, same seed. Each is given the reference date of one failed company and must have been incorporated before it.

Both groups: private and public limited companies only. To be eligible, a company must have filed at least one non-dormant set of accounts in the 24 months before its reference date. Draw until 600 eligible companies are found in each group.

## Measure

Take the latest non-dormant accounts filed before the reference date. They count as recovered only if:
1. the API offers a tagged (iXBRL or XBRL) version, and
2. it contains current assets, short-term creditors or net current assets, and net assets or equity.

Paper or PDF-only filings count as not recovered. Failed API requests are retried, then reported separately, never silently dropped.

Gap = recovery rate for failed companies minus recovery rate for survivors, with a 95% interval (Newcombe method).

## Pass mark

| Result | Condition | Consequence |
| --- | --- | --- |
| Pass | The whole 95% interval lies between -10 and +10 percentage points, and at least 50% of failed companies are recovered | Recommend Stage 1 |
| Stop | The whole interval lies outside -10 to +10, or the 95% interval for the failed group's recovery rate lies wholly below 50% | Recommend the sector-level fallback |
| Inconclusive | Anything else | Not a pass. Report it and ask Mayowa |

The 10-point margin and 50% floor are judgements, not published standards. They were fixed in advance so that results cannot influence them.

## Why 600

At 600 per group the gap is known to about plus or minus 5.7 points at worst (approximate calculation, both rates 50%). With no true gap, the trial would then pass about 87% of the time. With 100 per group the uncertainty would be about 13.9 points, wider than the margin itself.

## Also reported, with no pass mark

- The share of companies in each group excluded for having no eligible accounts, since the model could never score them.
- Recovery rates by accounts type, company age band and year of filing.
- Months between the last accounts filing and the insolvency start.
- A separate check of up to 200 insolvent companies still on the register, because the failed group above contains only cases that have ended in dissolution.

## Limits accepted now

- Failed companies here have completed insolvency and dissolution, so they lean towards older cases.
- Survivors are companies alive today. The full study must instead list everyone alive on the start date, including later strike-offs.

## Commitment for the full study

Failures will be over-sampled. Every company will carry its sampling weight (the inverse of its chance of selection). Calibration, expected cost and reported risk levels will use those weights, so predicted risks match the real failure rate, and will be checked against Insolvency Service totals.
