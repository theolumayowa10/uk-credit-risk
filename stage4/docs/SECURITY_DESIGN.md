# Row-level security design

**Status: roles are defined in the model but have not been tested in Power BI.** The addresses in `security_access.csv` are placeholders on example.com.

## Roles

| Role | Who | What they see |
| --- | --- | --- |
| Portfolio view | Head of credit risk, model validation | Every sector |
| Sector lead | Someone responsible for one or more sectors | Only sectors listed against their sign-in address |

`Sector lead` compares `USERPRINCIPALNAME()` with the Sector Access table and filters Sector. That filter passes to Scored Companies, Segment Results, Coverage and Failure Trend. A person with no row in the table sees no sector data.

## What is not filtered

Portfolio-level results stay visible to everyone: success tests, gains curve, sensitivity checks and the portfolio failure rate. A sector lead needs them to compare with the whole book, and none gives a rate for a single sector or company. One line of fixed text does name a sector: the Overview headline gives the hospitality failure rate to every reader. Remove it, or move it to a measure, before giving sector leads access.

Small segments are grouped as "Small segments combined", which mixes sectors. Sector leads cannot see that row.

## Points to get right

- Microsoft applies row-level security only to people with the **Viewer** role. Workspace admins, members and contributors see everything, so sector leads must be viewers.
- Roles add up. Someone in both roles sees every sector, so nobody should hold both by accident.
- Assign Microsoft Entra security groups, not individuals. Microsoft 365 groups cannot be used.
- `USERPRINCIPALNAME()` returns the sign-in name, which can differ from the email address.
- The model contains no company names or numbers. Each row has a random reference, so a leak would not name a company. It would still show sector, size band and risk.

## Tests to run after publishing

| Test | Expected |
| --- | --- |
| View as Portfolio view | 8,667 sampled companies |
| View as Sector lead, hospitality.lead@example.com | 579 sampled companies, hospitality only |
| View as Sector lead, industry.lead@example.com | 2,750 sampled companies in manufacturing, construction, and wholesale and retail |
| View as Sector lead, an address not in the table | No companies |
| Portfolio Failure Rate under every role | 0.66% |

Source: [Row-level security with Power BI](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security), read 27 December 2026.
