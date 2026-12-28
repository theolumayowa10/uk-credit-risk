# Scheduled refresh design

**Status: design only.** Nothing here has been published or scheduled. The report currently shows one fixed study: companies scored on 1 December 2025 and followed to 1 December 2026.

The single-file report, `UK Corporate Distress.pbit`, holds a fixed copy of the data, so its refresh reloads that copy. The design below uses the folder version of the model, which reads the files through the `DataFolder` parameter.

## Two clocks

Scores and results cannot refresh together. A new score is available on the day it is made, but whether it was right is known 12 months later.

| What | How often | Rule |
| --- | --- | --- |
| New company data and scores | Monthly | The locked model scores new data. It is never refitted during a refresh. |
| Reliability page | Yearly | Updated only when a full 12 months of outcomes exist. Until then it stays labelled with its test date. |
| Model refit | When needed | A separate project with its own pre-registration and sealed test year. |

## Monthly run

1. **Fetch** new records from the Companies House API, within its limit of 600 requests per 5 minutes.
2. **Check** with the halting rules from Stage 2. If any rule fails, stop. The report keeps last month's data.
3. **Score** with the locked model, after confirming its file hash.
4. **Export** to a new dated folder and write row counts and SHA-256 values to `manifest.json`.
5. **Swap** the dated folder into the live location only when every check has passed, so Power BI never reads a half-written set.
6. **Refresh** the semantic model.

Before step 1 can run, a monthly scoring script must be written. Stage 3 code scores the study sample only.

## Where the files live

| Option | Gateway | Best for |
| --- | --- | --- |
| Local or network folder (as built) | Yes | Trying the report out |
| SharePoint folder | No | A small team. The file step in Power Query must change from `File.Contents` to a SharePoint source. |
| Fabric lakehouse or warehouse | No | A lender's production use |

I recommend SharePoint for a portfolio demonstration and Fabric for a lender.

## Power BI settings

- Set the `DataFolder` parameter to the live folder.
- Schedule one refresh each month-end run, with a second attempt a few hours later. The service sets schedules by day and time, so a refresh started by the pipeline through the REST API fits a monthly run better.
- Turn on failure emails and add a second contact. Microsoft states that refreshes started by a program do not send these emails, so the pipeline must send its own.
- Microsoft limits scheduled refreshes to 8 a day on shared capacity and 48 on Premium, PPU or Fabric. This design needs far fewer.
- Microsoft pauses the schedule after two months without a visit to the report.

## When to stop using the scores

These limits are proposals, not tested results.

- Scored coverage falls more than 5 points below 52% of in-scope companies.
- Average predicted risk moves more than 25% in a month without a known reason.
- At the yearly check, observed over predicted failures falls outside 0.80 to 1.25, which is the pre-registered range.

Source: [Data refresh in Power BI](https://learn.microsoft.com/en-us/power-bi/connect-data/refresh-data), read 27 December 2026.
