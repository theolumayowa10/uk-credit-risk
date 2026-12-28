# Repeat trial result (Stage 0c), 26 December 2026

**Verdict under the rules frozen beforehand: pass.**

| | Failed | Survivors | Gap (95% interval) |
| --- | --- | --- | --- |
| Accounts recovered | 552 of 600 (92.0%) | 536 of 600 (89.3%) | +2.7 points (-0.6 to +6.0) |

The interval had to stay within 10 points either way, and at least 50% of failed companies had to be recovered. Both conditions were met.

## Checks

- No company in this trial, failed or surviving, was tried in the first one.
- The reader and protocol files match the SHA-256 values recorded before the draw.
- 25,380 dissolved companies were checked in unbroken random order. No API request was left unresolved.
- No change was made to the protocol, the measure or the pass mark after the draw began. There are no deviations to log.

## Both trials must be reported

| Trial | Measure | Gap (95% interval) | Verdict |
| --- | --- | --- | --- |
| First | Current assets total must be tagged | +6.7 points (+2.5 to +10.9) | Inconclusive |
| Repeat | Total or any of its parts, insolvency from 2021 on | +2.7 points (-0.6 to +6.0) | Pass |

The repeat used a measure suggested by the first trial's data, then tested it on fresh companies.

## What a pass does not show

- **It covers companies that filed accounts.** 88 of 690 insolvent companies (12.8%) and 239 of 839 survivors tried (28.5%) had no non-dormant accounts in the previous 24 months. The model could not score them, and the two groups differ.
- **It shows figures are present, not correct.** Wrong signs and rebuilt totals still need checks in Stage 2.
- **It does not show failure can be predicted.** That is the question for Stage 3.
- **Later strike-offs were not tested as survivors.** The full study must include them.
- **Failed companies here had already been dissolved.** Insolvencies still in progress were checked only as a side check in the first trial.
- **The warning may be late.** The last accounts were filed a median 8.7 months before insolvency began.

## Traceability

| Numbers | Script | Output |
| --- | --- | --- |
| Recovery, gap, verdict, months from filing | r05_analyse.py | repeat.json, repeat_failed.csv, repeat_survivors.csv |
| Failed companies checked | r02_draw_failed.py | failed_draw_log.csv |
| Survivors tried | r03_draw_survivors.py | survivor_draw_log.csv |

Fetched documents are in fetched_documents.tar.gz with a SHA-256 file.
