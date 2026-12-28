# Repeat trial protocol (Stage 0c)

Written 26 December 2026, after the first trial (stage0b) was inconclusive and before any company in this repeat was looked at. Not edited after results are seen; changes go in DEVIATIONS.md. Mayowa chose this repeat on 26 December 2026.

## Question

Same as the first trial: are usable accounts recovered from the Companies House API about as often for failed companies as for survivors?

## What is different from the first trial, and why

1. **Measure.** Current assets count as present if the total is tagged, or if any of its parts is tagged at the balance sheet date (cash, debtors, stock, short-term investments). Many small balance sheets show only the parts. Short-term creditors or net current assets, and net assets or equity, are still required.
2. **Window.** The insolvency must have started on or after 1 January 2021. Tagged accounts were rarely found for earlier cases, and the full study would not use them.
3. **Reader fault.** The label "Original" is no longer treated as a breakdown.

The reader is frozen: r05_analyse.py, SHA-256 97b607ebb590a7beeeede23dacf2b87ca5a8e9b34f410fb2bf1191a1d747617f.

## What is the same

Everything else in stage0b/TRIAL_PROTOCOL.md and clarifications 1 to 8 in its DEVIATIONS.md, including the pass mark:

| Result | Condition |
| --- | --- |
| Pass | The whole 95% interval for the gap lies between -10 and +10 points, and at least 50% of failed companies are recovered |
| Stop | The whole interval lies outside -10 to +10, or the failed group's 95% interval lies wholly below 50% |
| Inconclusive | Anything else. Not a pass |

## Fresh companies

- **Failed:** the same random list, continuing from position 22,380 (the first trial used 0 to 22,379), until 600 are eligible.
- **Survivors:** a new random order (seed 20261227), leaving out every company tried in the first trial. One per failed company's reference date.

No results are calculated until both groups have 600. There will be no third trial with another changed measure: if this is not a pass, the API design is dropped or its limit is accepted openly.

## Honest status

This measure was chosen because of the first trial's data. That is why it is tested on companies that played no part in choosing it. Both trials will be reported.
