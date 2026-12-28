# Opening the dashboard

Open `UK Corporate Distress.pbix` in Power BI Desktop (September 2026 or later). The data is inside the file. The first time, you need an internet connection so that Power BI can load the Deneb visual.

Hold Ctrl and click to use the Light, Dark and page buttons in Power BI Desktop. In a published report, a normal click works.

To check the measures, open DAX query view, paste in `tests/measure_tests.dax` and run it. All 57 rows should say PASS.

| Folder | What is in it |
| --- | --- |
| `powerbi/` | The same report in Power BI's project format, so that the model and pages can be read as text |
| `preview/` | Pictures of the six pages |
| `data/` | The 14 tables behind the report. Companies have a random reference, not a name or register number |
| `docs/` | Data dictionary, refresh design and row-level security design |
| `tests/` | Expected answers for the measures |
| `code/` | Scripts that built the report |
