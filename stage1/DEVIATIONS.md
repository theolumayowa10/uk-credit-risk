# Deviations from PREREGISTRATION.md

The pre-registration was frozen on 27 December 2026. Nothing in it has been changed. One extra check has been added.

| No. | Date | Section | What changed | Why | Known before or after test results? |
| --- | --- | --- | --- | --- | --- |
| 1 | 27 Dec 2026 | 13 | Extra check 4b: weights capped at 100. It affects ranking results only and cannot change the verdict. | Check 4 caps weights at the 99.5th percentile, but on the validation year that equals the largest weight (about 529), so the check changes nothing. | Before. The test year was still sealed. |
| 2 | 27 Dec 2026 | 7 and 8 | The sealed test file is opened a second time, by the Power BI export script. | The report has to show observed failures next to predicted risk. The verdict had already been recorded. Nothing is rescored, refitted or re-tuned, and the opening is logged. | After. It cannot change the verdict. |
| 3 | 27 Dec 2026 | 7 and 8 | The sealed test file is opened a third time, to count failures by quarter for a trend chart in the Power BI report. | The report needed a view over time. The chart is descriptive and was added after the results were known. Nothing is rescored, refitted or re-tuned, and the opening is logged. | After. It cannot change the verdict. |
