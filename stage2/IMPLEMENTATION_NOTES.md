# Stage 2 implementation notes

Written on 27 December 2026, before any model was fitted. The pre-registration is unchanged. These are choices it left open, not departures from it.

1. **Balance sheet with an impossible date** (missing, or later than its filing date): not scored, and counted.
2. **Year-on-year change** is net assets minus the previous year's net assets, divided by current total assets.
3. **Total assets of zero or less:** ratios are left missing and take the pre-registered missing flag.
4. **Short-term creditors not tagged:** worked back from net current assets, with the sign tested against total assets less current liabilities where that is tagged.
5. **Net assets that do not reconcile:** flagged when they miss the rebuilt balance sheet by more than £2 and more than 5% of total assets. Flagged rows stay in.
6. **Accounts type bands:** micro is "micro-entity". Small is total exemption, small, abridged, partial exemption and initial. Larger is full, medium, group, interim and exempt subsidiary.
7. **First SIC code 99999 with other codes listed, or no code:** sector is "Not stated".
8. **Test-year weights and sampling groups** are sealed with the test outcomes, because the group name alone would give away most answers.
9. **The check that medians and caps use training data only** already runs here, on a table of training medians and caps. Stage 3 must use that table.
10. **Restored companies** (dissolved, then put back on the register) are sampled by their current register position.
11. **Limits for the data quality checks** (1%, 5% and 10%) were written into the build before the full data was seen. They are judgements.
