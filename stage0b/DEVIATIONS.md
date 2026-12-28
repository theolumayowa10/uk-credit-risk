# Deviations and clarifications

The protocol file is unchanged. These points were settled on 26 December 2026, before any insolvency record or accounts availability had been examined for the sample.

1. **Dates (improves on the protocol).** The protocol says to choose random dissolution dates. Listing is cheap, so every date in the window is listed and the random order (seed 20261226) covers the whole window. This avoids over-representing quiet days.
2. **Search limit.** Lists over 5,000 results are split by incorporation date until each part fits.
3. **Company types.** API types `ltd` and `plc`, matching "Private Limited Company" and "Public Limited Company" in the snapshot.
4. **Insolvent case types.** compulsory-liquidation, creditors-voluntary-liquidation, in-administration, administration-order, corporate-voluntary-arrangement, administrative-receiver, receivership. `receiver-manager` alone is counted separately and does not qualify, because it can concern a single charged asset.
5. **Start dates.** wound-up-on, ordered-to-wind-up-on, administration-started-on, voluntary-arrangement-started-on, instrumented-on. The petition date is kept but not used as the start.
6. **What counts as an accounts filing.** Category "accounts" with a description beginning "accounts-with" or "accounts-amended-with". Changes of accounting date are not accounts. Dormant accounts are identified from the description.
7. **Survivor dates.** Each failed company's reference date is one slot. Random survivors are tried until one is eligible for that slot, so the two groups share the same dates.
8. **Restored companies.** 4,051 of 735,448 listed companies are no longer dissolved (restored to the register). They are left out of the draw, leaving 731,397.
9. **How "contains the figures" is judged (settled before any survivor was drawn).** All three figures must carry the latest balance sheet date found among the key tags, without breakdown members. Creditors may be untagged by maturity or tagged as due within one year. Older taxonomy names are accepted. The same code runs on both groups. A company that leaves a line blank because it is zero counts as not recovered, in both groups. The reader was tested on 85 failed-company documents and 300 random filings from the December bulk files; two faults were fixed (creditors tagged with two maturity labels; tags written without a prefix).

## Added after results were seen (26 December 2026)

10. **Reader fault found after the first result.** One software house labels ordinary balance sheet figures with the member "Original", which the reader treated as a breakdown. The first run (t05_analyse.py) is kept as the result under the fixed rules. A corrected run (t05b_analyse_corrected.py) ignores that label in both groups. The verdict is the same in both.
11. **Exploratory checks.** t07 and t08 were chosen after seeing the results. They explain the gap but do not change the verdict.
12. **Run interruptions.** The failed-company draw was stopped twice by the working environment (a lost folder connection and a two-hour limit) and resumed from its log. No order number was repeated or skipped.
