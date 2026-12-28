# API trial result (Stage 0b), 26 December 2026

**Verdict under the fixed rules: inconclusive. This is not a pass.**

| | Failed | Survivors | Gap (95% interval) |
| --- | --- | --- | --- |
| Accounts recovered, original run | 520 of 600 (86.7%) | 480 of 600 (80.0%) | +6.7 points (+2.5 to +10.9) |
| Accounts recovered, reader fault corrected | 529 of 600 (88.2%) | 491 of 600 (81.8%) | +6.3 points (+2.3 to +10.4) |

The 50% floor was met. The interval had to stay within 10 points either way, and its upper end does not, in either run. The correction was made after seeing results and is logged in DEVIATIONS.md.

The feared bias, failed companies being harder to recover, did not appear. The gap runs the other way: survivors are recovered less often.

## What explains the gap (exploratory, chosen after seeing results)

- **The API is not the cause.** A tagged version exists for 548 of 600 failed and 547 of 600 surviving companies: a gap of +0.2 points (-3.1 to +3.4).
- **Missing subtotals are the main cause.** Many small balance sheets show only cash, with no "current assets" line to tag. My rule counted these as not recovered, and survivors do this more often.
- **The subtotal can often be rebuilt from its parts.** Doing so gives 541 of 600 failed and 526 of 600 survivors: a gap of +2.5 points (-1.1 to +6.1). For failures from 2021 on, it is +3.9 points (+0.7 to +7.2).

These would meet the pass mark, but the rule was changed after seeing the data, so they cannot be used to claim a pass.

## Other findings that affect the design

- **Failure information is old.** The last accounts were filed a median 7.9 months before insolvency, and their balance sheet date was a median 17.4 months before it.
- **Many companies cannot be scored.** 96 of 698 insolvent companies (13.8%) and 230 of 830 survivors tried (27.7%) had no non-dormant accounts in the previous 24 months.
- **Start from 2021.** Among insolvent companies still on the register, accounts were recovered for 138 of 156 with an insolvency start from 2021 on, but only 7 of 44 before it. Overall 145 of 200 (72.5%).
- **Finding failures is slow.** 22,380 dissolved companies were checked to find 602 usable failures, about 37 checks each.

## Not tested

- Survivors here are companies active today. Later strike-offs were not included as survivors.
- Whether recovered figures are correct, only that they are present.

## Traceability

| Numbers | Script | Output |
| --- | --- | --- |
| Original run | t05_analyse.py | trial.json |
| Corrected run, months from filing | t05b_analyse_corrected.py | trial_corrected.json |
| Tagged versions, register check, balance sheet age | t07_exploratory.py | exploratory.json |
| Rebuilt subtotal, 2021 split | t08_components.py | components.json |
| Companies checked, no eligible accounts | t02, t03 | failed_draw_log.csv, survivor_draw_log.csv |

All fetched documents are in fetched_documents.tar.gz with a SHA-256 file.
