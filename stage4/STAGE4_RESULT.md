# Stage 4 result: Power BI report

The report is built, and it was opened, refreshed and saved in Power BI Desktop on 28 December 2026. All six pages drew without errors and all 57 measure tests passed there. The pictures in `preview/` were drawn by a browser from the same files and data.

## What was built

| Part | Content |
| --- | --- |
| Data model | 14 data tables, a measures table, 7 relationships, 42 DAX measures |
| Page 1, Overview | Quarterly failure rate, sector ranking, failures found, segments to tighten and loosen, and where failures come from |
| Page 2, Reliability | Success tests, predicted against actual risk, stress checks, coverage, actual against predicted risk by sector, and failures by risk band |
| Page 3, Decision | Loss and margin choices, cut-off, saving, cost, break-even and failures avoided |
| Deneb | Eighteen visuals: three rows of number cards with small charts, three line charts, two tables, a grid, a band chart, two striped bars, a range chart, a donut, a bubble chart, columns, a gauge and a dot grid |
| Documents | Data dictionary, refresh design, row-level security design |

## Design

- The page backgrounds hold shapes and icons only. They are drawn from the measurements in `code/layout.py`. Every word and number is live in Power BI, in Segoe UI.
- Every page has a light and a dark copy. The Light and Dark buttons move between them, and filters carry over through synced slicers. The dark copies are hidden from readers' page tabs.
- One plain sentence under the title gives each page's answer. The figures in it are rounded and fixed for the base case, so they do not change with the filters.
- Page notes, including where not to use the model, sit in the tooltip of the information button at the bottom left.
- Rounded corners on the lines are styling only. Every data point is unchanged, but at a sharp peak the line passes slightly inside the point.
- The previews were drawn by a browser with Open Sans, because Segoe UI is not licensed for use outside Windows.
- `UK Corporate Distress.pbix` holds a fixed copy of the data. Refresh reloads that copy; it does not fetch new companies. The `.pbit` is the template it was made from.

To rebuild: `code/bg.sh`, then `code/build.sh <project> <previews> data`, then `code/p09_template.py`. The scripts still carry folder paths from the original machine, and the build also needs Microsoft's model library and report validator.

## What was checked

| Check | Result |
| --- | --- |
| Microsoft's model library loads the model | 0 errors |
| Report files against Microsoft's published schemas | 148 files, 0 errors |
| Template file | Its model loads in Microsoft's library with 0 errors, and the data packed inside unpacks to exactly the exported files. Its parts follow Microsoft's own sample files |
| Light and dark buttons | All lead to the matching page in the files. In Power BI Desktop, the Light button on the Decision page and the Overview tab were clicked and worked |
| Filters in Power BI Desktop | Construction was selected on the Overview page: the trend, sectors, segments and donut followed, and Reset cleared it. The size, loss and margin filters were not tried there |
| Microsoft's report validator | 0 errors |
| Measures recalculated in SQL against Stage 3 results | 141 comparisons, 0 mismatches |
| Deneb charts drawn with the real data | All eighteen draw, and they also run with one row or no rows. The quarterly chart was also checked with one sector selected, and the hover callouts were tested in Chrome |

The SQL check proves that the logic and the exported data are right. It does not run the DAX itself. `tests/measure_tests.dax` does that inside Power BI, with 57 expected answers. They were run there in a shortened form, with the expected answers rounded to nine significant figures and the same tolerance: 57 passed, 0 failed.

## What the pages show that Stage 3 did not stress

- **Manufacturing risk is understated.** Small manufacturers failed at 1.83% against a predicted 1.15%, and the prediction sits below the 95% interval (1.43% to 2.31%). The model is right on average, not in every sector.
- **Micro hospitality risk is overstated.** Predicted 1.77%, observed 1.26% (0.98% to 1.59%).
- **The saving changes little for cut-offs from about 2% to 5%.** Below about 1.25%, the rule loses money. The cut-off stays at the pre-registered 3.08%; moving it to a better-looking point now would be tuning on the test year.
- **Just over half of in-scope companies can be scored (52% by weight).**

## Choices to know about

- **Some Overview figures do not follow the filters.** The share of failures in the riskiest 10%, the ranking score, the saving and the Failures found card are results for the whole test, so they stay the same when one sector or size is selected.
- The sector ranking hides sectors with fewer than 30 sampled failures. This is a display choice made after the results were known. Water and waste would otherwise have shown second, at 1.35% on 15 failures. Hospitality ranks first either way.
- **Quarterly trend chart, added after the results.** It covers all four study years and is descriptive only. Hospitality rests on 21 to 68 sampled failures a quarter, so its ups and downs are partly noise and should not be read as a trend. The sealed test file was opened a third time for it (DEVIATIONS.md, entry 3).
- Page 1 lists the eight segments with an action and only counts the other 12. Their figures are in `data/segment_result.csv`.
- One check on page 2, the tighter weight cap, gives an AUC (0.824) and no saving, so it is marked "AUC only".
- On page 3, the dashed line (no accounts data) is not drawn where it falls below the chart's lowest value.
- The intervals apply to the base case only. Changing loss or margin on page 3 gives a new estimate without an interval.
- Exporting the data opened the sealed test file a second time, for reporting only (DEVIATIONS.md, entry 2).
- The refresh design needs a monthly scoring script that does not exist yet.
