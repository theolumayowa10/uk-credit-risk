# Data dictionary

Generated from the same definition as the Power BI model, so the two cannot disagree. "Hidden" fields are used by the model but not shown to report readers.

Every rate is weighted: each sampled company stands for several on the register. Counts marked "sampled" are not weighted.

## Tables

### Scored Companies

One row for each sampled company scored on 1 December 2025. Companies are shown by a random reference, never by name or number. Source file: `fact_scored_company.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Company Reference | `company_ref` | int64 | Yes | Random reference. It cannot be looked up on the register. |
| Segment Code | `segment_code` | string | Yes | Sector and accounts type, or Other for small segments. |
| Sector Code | `sector_code` | string | Yes | SIC 2007 section letter. Links to Sector. |
| Accounts Code | `accounts_band` | string | Yes | Accounts type code. Links to Accounts Type. |
| Total Assets Band | `size_band` | string | No | Total assets in the latest accounts filed before the scoring date. |
| Risk Band | `risk_band` | int64 | No | Ten bands holding a tenth of companies each, by weight. Band 1 is the riskiest. |
| Predicted Risk | `predicted_risk` | double | Yes | Calibrated chance of insolvency within 12 months, from the locked model. |
| Benchmark Risk | `benchmark_risk` | double | Yes | Same, from the benchmark that uses only sector, age and accounts type. |
| Failed | `failed` | int64 | Yes | 1 if a qualifying insolvency started within 12 months of the scoring date, otherwise 0. |
| Weight | `companies_represented` | double | Yes | How many companies on the register this sampled company stands for. |

### Sector

SIC 2007 sections. Row-level security filters this table. Source file: `dim_sector.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Sector Code | `sector_code` | string | Yes | SIC 2007 section letter. |
| Sector | `sector` | string | No | Short sector name used in the report. |
| Official Section Name | `official_section_name` | string | No | Section name in the SIC 2007 classification. |

### Accounts Type

Type of accounts filed, which is a rough guide to company size. Source file: `dim_accounts_type.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Accounts Code | `accounts_band` | string | Yes | Accounts type code. |
| Accounts Type | `accounts_type` | string | No | Micro, small-company or larger accounts. |
| Accounts Order | `sort_order` | int64 | Yes | Sort order. |

### Segment Results

Pre-registered segment decisions from the single test-year scoring. Fixed results that do not recalculate. Source file: `segment_result.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Segment Code | `segment_code` | string | Yes | Sector and accounts type. |
| Sector Code | `sector_code` | string | Yes | Links to Sector. |
| Accounts Code | `accounts_band` | string | Yes | Links to Accounts Type. |
| Segment | `segment` | string | No | Sector and accounts type in words. |
| Companies Sampled | `companies_sampled` | int64 | No | Sampled companies in the segment. |
| Failures Sampled | `failures_sampled` | int64 | No | Sampled companies that failed. |
| Observed Rate | `observed_rate` | double | No | Weighted share that failed. |
| Observed Low | `observed_low` | double | No | Lower end of the 95% interval. |
| Observed High | `observed_high` | double | No | Upper end of the 95% interval. |
| Predicted Rate | `predicted_rate` | double | No | Weighted average predicted risk. |
| Adjusted p-value | `holm_p_value` | double | No | p-value for a difference from the portfolio average, Holm-corrected. |
| Action | `action` | string | No | Tighten, Loosen or No change, under the pre-registered rule. |

### Success Tests

The pre-registered success rule and how the model did on the sealed year. Portfolio level only. Source file: `success_test.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Test Order | `test_order` | int64 | Yes | Sort order. |
| Test | `test` | string | No | Pre-registered test. |
| What Is Measured | `measure_name` | string | No | Metric used. |
| Estimate | `estimate` | double | Yes | Test-year estimate. |
| Low | `low` | double | Yes | Lower end of the 95% interval. |
| High | `high` | double | Yes | Upper end of the 95% interval. |
| Needed | `needed` | string | No | Threshold fixed before the data was fetched. |
| Held | `held` | string | No | Yes if the test passed. |
| Test-Year Result | `result_text` | string | No | Estimate with its 95% interval. |

### Gains Curve

Share of failures found when companies are ranked from riskiest to safest. Portfolio level only. Source file: `gains_curve.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Model | `model` | string | No | Chosen model or no-accounts benchmark. |
| Share of Companies | `share_of_companies` | double | No | Riskiest share of companies, by weight. |
| Share of Failures | `share_of_failures` | double | No | Share of all failures inside that group. |

### Sensitivity Checks

Pre-registered checks, plus one added before the test year was opened. Portfolio level only. Source file: `sensitivity_check.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Check Order | `check_order` | int64 | Yes | Sort order. |
| Check | `check_name` | string | No | What was changed. |
| AUC | `auc` | double | No | Ranking quality. |
| AUC Low | `auc_low` | double | No | Lower end of the 95% interval. |
| AUC High | `auc_high` | double | No | Upper end of the 95% interval. |
| Saving | `saving` | double | No | Saving against lending to everyone. Blank where the check distorts it. |
| Saving Low | `saving_low` | double | No | Lower end of the 95% interval. |
| Saving High | `saving_high` | double | No | Upper end of the 95% interval. |

### Coverage

All in-scope companies on 1 December 2025, by whether they could be scored. Source file: `coverage.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Sector Code | `sector_code` | string | Yes | Links to Sector. |
| Scoring Status | `status_name` | string | No | Scored, or the reason not. |
| Covered Companies | `companies_represented` | double | Yes | Companies on the register represented. |
| Covered Failures | `failures_represented` | double | Yes | Failures represented. |
| Covered Sample | `companies_sampled` | int64 | Yes | Sampled companies. |

### Failure Trend

Failures by quarter for scored companies in all four study years. Descriptive, added after the results were known. Source file: `failure_trend.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Quarter Order | `quarter_order` | int64 | Yes | Sort order, 1 to 16. |
| Quarter Start | `quarter_start` | string | No | First month of the three-month period. |
| Sector Code | `sector_code` | string | Yes | Links to Sector. |
| Accounts Code | `accounts_band` | string | Yes | Links to Accounts Type. |
| Trend Companies | `companies_represented` | double | Yes | Companies scored at the start of that study year. |
| Trend Failures | `failures_represented` | double | Yes | Failures in the quarter. |
| Trend Sampled Failures | `failures_sampled` | int64 | Yes | Sampled companies that failed in the quarter. |
| Portfolio Quarterly Rate | `portfolio_rate` | double | Yes | Rate for all scored companies in the quarter. |

### Portfolio Base

One row of whole-portfolio figures. Row-level security does not filter it, so a sector lead can still compare with the portfolio. Source file: `portfolio_base.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Companies Scored | `companies_scored` | int64 | Yes | Sampled companies scored. |
| Failures Scored | `failures_scored` | int64 | Yes | Sampled failures scored. |
| Portfolio Rate | `portfolio_failure_rate` | double | Yes | Weighted failure rate of all scored companies. |
| Scored On | `scored_on` | dateTime | Yes | Scoring date. |
| Failures To | `failures_to` | dateTime | Yes | End of the failure window. |
| Base Cut-off | `base_cutoff` | double | Yes | Pre-registered cut-off. |

### Loss Assumption

Loss choices for the scenario page. Not linked to other tables. Source file: `scenario_loss.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Loss if Failed | `loss_if_failed` | double | No | Share of the loan lost when a borrower fails. Base case 90%. |

### Margin Assumption

Margin choices for the scenario page. Not linked to other tables. Source file: `scenario_margin.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Lending Margin | `margin` | double | No | Yearly margin lost by declining a good borrower. Base case 2.86%. |

### Tested Cut-off

Cut-offs for the saving curve. Not linked to other tables. Source file: `scenario_cutoff.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| Tested Cut-off Value | `cutoff` | double | No | Decline companies whose predicted risk is above this. |

### Sector Access

Which sectors each sector lead may see. The addresses are placeholders. Source file: `security_access.csv`.

| Column | Source column | Type | Hidden | Meaning |
| --- | --- | --- | --- | --- |
| User Email | `user_email` | string | Yes | Sign-in address. |
| Sector Code | `sector_code` | string | Yes | Sector the person may see. |

## Relationships

All are one-to-many and filter in one direction.

| From (many) | To (one) | Key |
| --- | --- | --- |
| Scored Companies | Sector | Sector Code |
| Scored Companies | Accounts Type | Accounts Code |
| Segment Results | Sector | Sector Code |
| Segment Results | Accounts Type | Accounts Code |
| Coverage | Sector | Sector Code |
| Failure Trend | Sector | Sector Code |
| Failure Trend | Accounts Type | Accounts Code |

## Measures

| Measure | Group | Meaning |
| --- | --- | --- |
| Companies | Risk | Companies on the register that the scored sample stands for. |
| Sampled Companies | Risk | Scored companies in the sample. |
| Sampled Failures | Risk | Sampled companies that failed. Shows how much evidence sits behind a rate. |
| Failures | Risk | Failures the sample stands for. |
| Predicted Failure Rate | Risk | Weighted average predicted risk. |
| Observed Failure Rate | Risk | Weighted share of companies that failed within 12 months. |
| Portfolio Failure Rate | Risk | Failure rate of all scored companies. Slicers and row-level security do not change it. |
| Portfolio Line | Risk | Portfolio rate for the segment chart. Blank where a segment is filtered out, so that slicers remove it from the chart. |
| Risk vs Portfolio | Risk | Observed failure rate as a multiple of the portfolio rate. |
| Quarterly Failure Rate | Risk | Share of companies that failed in the quarter. Use it with a quarter on the axis. |
| Quarterly Portfolio Rate | Risk | The same for all scored companies. Slicers do not change it. |
| Quarterly Sampled Failures | Risk | Sampled failures behind the quarterly rate. |
| Share of All Failures | Risk | Share of all represented failures that fall in the selection. |
| Share Scored | Reliability | Share of in-scope companies that could be scored. |
| Tested AUC | Reliability | Test-year ranking quality. Fixed. |
| Tested AUC Gain | Reliability | Test-year gain over the no-accounts benchmark. Fixed. |
| Tested Saving | Reliability | Test-year saving per £100,000 in the base case. Fixed. |
| Tested Saving Low | Reliability | Lower end of its 95% interval. |
| Tested Saving High | Reliability | Upper end of its 95% interval. |
| Model Share at 10% | Reliability | Failures found in the riskiest 10% by the model. Fixed. |
| Benchmark Share at 10% | Reliability | Same for the no-accounts benchmark. Fixed. |
| Observed over Predicted | Reliability | 1.00 means risks are right on average. Above 1 means risk is understated. |
| Share of Failures in Riskiest 10% | Reliability | Failures found in the riskiest tenth of the whole portfolio. |
| Coverage Companies | Reliability | In-scope companies represented. |
| Coverage Share | Reliability | Share of in-scope companies in each scoring status. |
| Coverage Failure Rate | Reliability | Failure rate in each scoring status. |
| Loss Used | Scenario | Selected loss, or 90% if none or several are selected. |
| Margin Used | Scenario | Selected margin, or 2.86% if none or several are selected. |
| Cut-off Used | Scenario | Decline above this risk. It is the point where expected loss equals lost margin. |
| Share Declined | Scenario | Share of scored companies declined at the cut-off. |
| Share of Failures Avoided | Scenario | Share of failures among the declined companies. |
| Good Borrowers Declined per Failure Avoided | Scenario | Good borrowers turned away for each failure avoided. |
| Break-even Ratio | Scenario | Most good borrowers that can be declined per failure avoided before the rule loses money. |
| Cost of Lending to All | Scenario | Expected loss per £100,000 lent when nobody is declined. |
| Cost with Model | Scenario | Expected loss plus lost margin per £100,000 when the model declines above the cut-off. |
| Saving per £100k | Scenario | Saving per £100,000 against lending to everyone. |
| Cost with Benchmark | Scenario | Same, using the no-accounts benchmark. |
| Saving vs Benchmark per £100k | Scenario | Saving per £100,000 against the no-accounts benchmark. |
| Benchmark Saving at Tested Cut-off | Scenario | Saving at each cut-off if the no-accounts benchmark made the decision. |
| Benchmark Cost at Tested Cut-off | Scenario | Benchmark cost per £100,000 at a cut-off on the curve. |
| Cost at Tested Cut-off | Scenario | Expected cost per £100,000 at a cut-off on the curve. |
| Saving at Tested Cut-off | Scenario | Saving per £100,000 at each cut-off on the curve. |

### Formulas

**Companies**

```dax
SUM ( 'Scored Companies'[Weight] )
```

**Sampled Companies**

```dax
COUNTROWS ( 'Scored Companies' )
```

**Sampled Failures**

```dax
SUM ( 'Scored Companies'[Failed] )
```

**Failures**

```dax
SUMX ( 'Scored Companies', 'Scored Companies'[Weight] * 'Scored Companies'[Failed] )
```

**Predicted Failure Rate**

```dax
DIVIDE ( SUMX ( 'Scored Companies', 'Scored Companies'[Weight] * 'Scored Companies'[Predicted Risk] ), [Companies] )
```

**Observed Failure Rate**

```dax
DIVIDE ( [Failures], [Companies] )
```

**Portfolio Failure Rate**

```dax
MAX ( 'Portfolio Base'[Portfolio Rate] )
```

**Portfolio Line**

```dax
IF ( NOT ISEMPTY ( 'Segment Results' ), [Portfolio Failure Rate] )
```

**Risk vs Portfolio**

```dax
DIVIDE ( [Observed Failure Rate], [Portfolio Failure Rate] )
```

**Quarterly Failure Rate**

```dax
DIVIDE ( SUM ( 'Failure Trend'[Trend Failures] ), SUM ( 'Failure Trend'[Trend Companies] ) )
```

**Quarterly Portfolio Rate**

```dax
MAX ( 'Failure Trend'[Portfolio Quarterly Rate] )
```

**Quarterly Sampled Failures**

```dax
SUM ( 'Failure Trend'[Trend Sampled Failures] )
```

**Share of All Failures**

```dax
DIVIDE ( [Failures], CALCULATE ( [Failures], REMOVEFILTERS ( 'Scored Companies' ), REMOVEFILTERS ( Sector ), REMOVEFILTERS ( 'Accounts Type' ) ) )
```

**Share Scored**

```dax
CALCULATE ( [Coverage Share], Coverage[Scoring Status] = "Scored" )
```

**Tested AUC**

```dax
CALCULATE ( MAX ( 'Success Tests'[Estimate] ), 'Success Tests'[Test Order] = 1 )
```

**Tested AUC Gain**

```dax
CALCULATE ( MAX ( 'Success Tests'[Estimate] ), 'Success Tests'[Test Order] = 2 )
```

**Tested Saving**

```dax
CALCULATE ( MAX ( 'Success Tests'[Estimate] ), 'Success Tests'[Test Order] = 5 )
```

**Tested Saving Low**

```dax
CALCULATE ( MAX ( 'Success Tests'[Low] ), 'Success Tests'[Test Order] = 5 )
```

**Tested Saving High**

```dax
CALCULATE ( MAX ( 'Success Tests'[High] ), 'Success Tests'[Test Order] = 5 )
```

**Model Share at 10%**

```dax
CALCULATE ( MAX ( 'Gains Curve'[Share of Failures] ), 'Gains Curve'[Model] = "Chosen model", 'Gains Curve'[Share of Companies] = 0.1 )
```

**Benchmark Share at 10%**

```dax
CALCULATE ( MAX ( 'Gains Curve'[Share of Failures] ), 'Gains Curve'[Model] = "No-accounts benchmark", 'Gains Curve'[Share of Companies] = 0.1 )
```

**Observed over Predicted**

```dax
DIVIDE ( [Observed Failure Rate], [Predicted Failure Rate] )
```

**Share of Failures in Riskiest 10%**

```dax
DIVIDE ( CALCULATE ( [Failures], 'Scored Companies'[Risk Band] = 1 ), [Failures] )
```

**Coverage Companies**

```dax
SUM ( Coverage[Covered Companies] )
```

**Coverage Share**

```dax
DIVIDE ( [Coverage Companies], CALCULATE ( [Coverage Companies], REMOVEFILTERS ( Coverage[Scoring Status] ) ) )
```

**Coverage Failure Rate**

```dax
DIVIDE ( SUM ( Coverage[Covered Failures] ), [Coverage Companies] )
```

**Loss Used**

```dax
SELECTEDVALUE ( 'Loss Assumption'[Loss if Failed], 0.9 )
```

**Margin Used**

```dax
SELECTEDVALUE ( 'Margin Assumption'[Lending Margin], 0.0286 )
```

**Cut-off Used**

```dax
DIVIDE ( [Margin Used], [Margin Used] + [Loss Used] )
```

**Share Declined**

```dax
VAR _cutoff = [Cut-off Used]
RETURN
    DIVIDE ( CALCULATE ( [Companies], 'Scored Companies'[Predicted Risk] > _cutoff ), [Companies] )
```

**Share of Failures Avoided**

```dax
VAR _cutoff = [Cut-off Used]
RETURN
    DIVIDE ( CALCULATE ( [Failures], 'Scored Companies'[Predicted Risk] > _cutoff ), [Failures] )
```

**Good Borrowers Declined per Failure Avoided**

```dax
VAR _cutoff = [Cut-off Used]
RETURN
    VAR _failures = CALCULATE ( [Failures], 'Scored Companies'[Predicted Risk] > _cutoff )
    VAR _companies = CALCULATE ( [Companies], 'Scored Companies'[Predicted Risk] > _cutoff )
    RETURN
        DIVIDE ( _companies - _failures, _failures )
```

**Break-even Ratio**

```dax
DIVIDE ( [Loss Used], [Margin Used] )
```

**Cost of Lending to All**

```dax
100000 * [Observed Failure Rate] * [Loss Used]
```

**Cost with Model**

```dax
VAR _loss = [Loss Used]
VAR _margin = [Margin Used]
VAR _cutoff = [Cut-off Used]
RETURN
    100000
        * DIVIDE (
            SUMX (
                'Scored Companies',
                'Scored Companies'[Weight]
                    * IF (
                        'Scored Companies'[Predicted Risk] > _cutoff,
                        ( 1 - 'Scored Companies'[Failed] ) * _margin,
                        'Scored Companies'[Failed] * _loss
                    )
            ),
            [Companies]
        )
```

**Saving per £100k**

```dax
[Cost of Lending to All] - [Cost with Model]
```

**Cost with Benchmark**

```dax
VAR _loss = [Loss Used]
VAR _margin = [Margin Used]
VAR _cutoff = [Cut-off Used]
RETURN
    100000
        * DIVIDE (
            SUMX (
                'Scored Companies',
                'Scored Companies'[Weight]
                    * IF (
                        'Scored Companies'[Benchmark Risk] > _cutoff,
                        ( 1 - 'Scored Companies'[Failed] ) * _margin,
                        'Scored Companies'[Failed] * _loss
                    )
            ),
            [Companies]
        )
```

**Saving vs Benchmark per £100k**

```dax
[Cost with Benchmark] - [Cost with Model]
```

**Benchmark Saving at Tested Cut-off**

```dax
[Cost of Lending to All] - [Benchmark Cost at Tested Cut-off]
```

**Benchmark Cost at Tested Cut-off**

```dax
VAR _loss = [Loss Used]
VAR _margin = [Margin Used]
VAR _cutoff = SELECTEDVALUE ( 'Tested Cut-off'[Tested Cut-off Value], [Cut-off Used] )
RETURN
    100000
        * DIVIDE (
            SUMX (
                'Scored Companies',
                'Scored Companies'[Weight]
                    * IF (
                        'Scored Companies'[Benchmark Risk] > _cutoff,
                        ( 1 - 'Scored Companies'[Failed] ) * _margin,
                        'Scored Companies'[Failed] * _loss
                    )
            ),
            [Companies]
        )
```

**Cost at Tested Cut-off**

```dax
VAR _loss = [Loss Used]
VAR _margin = [Margin Used]
VAR _cutoff = SELECTEDVALUE ( 'Tested Cut-off'[Tested Cut-off Value], [Cut-off Used] )
RETURN
    100000
        * DIVIDE (
            SUMX (
                'Scored Companies',
                'Scored Companies'[Weight]
                    * IF (
                        'Scored Companies'[Predicted Risk] > _cutoff,
                        ( 1 - 'Scored Companies'[Failed] ) * _margin,
                        'Scored Companies'[Failed] * _loss
                    )
            ),
            [Companies]
        )
```

**Saving at Tested Cut-off**

```dax
[Cost of Lending to All] - [Cost at Tested Cut-off]
```
