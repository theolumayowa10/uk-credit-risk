# Stage 3 result: the model passes its pre-registered test

**The sealed test year was opened once, on 27 December 2026 at 21:25 UTC. Verdict under the pre-registered rule: success.** Every locked file matched its hash, and nothing was refitted afterwards.

The test covers 8,667 companies that could be scored on 1 December 2025. Of these, 1,850 entered insolvency by 1 December 2026.

| Success test | Needed | Test year | Held? |
| --- | --- | --- | --- |
| A. Ranks well (AUC) | Lower end at least 0.70 | 0.832 (0.819 to 0.844) | Yes |
| B. Accounts add value (AUC gain over the no-accounts benchmark) | Lower end above 0.02 | +0.154 (0.139 to 0.169) | Yes |
| C. Risks are believable: observed over predicted | 0.80 to 1.25 | 1.00 (0.95 to 1.05) | Yes |
| C. Risks are believable: calibration slope | 0.80 to 1.20 | 1.03 (0.97 to 1.09) | Yes |
| D. Saves money, per £100,000 lent | Lower end above zero | £71 (£51 to £90) | Yes |

Ranges are 95% intervals. Unlike the validation year, this year played no part in choosing or calibrating the model.

## What it means for a lender

At the pre-registered cut-off of 3.08% risk:

- The model declines 4.4% of companies and catches 32% of failures.
- 4.8% of declined companies fail within a year. About 20 good borrowers are turned away for each failure avoided, against a break-even of about 31.
- Expected cost falls from £593 to £522 per £100,000 lent, or 12%.
- The riskiest 10% of companies contain 54% of failures.

**The saving is real but small: 0.07% of the amount lent.** The ranking is the stronger result.

## Where to tighten and loosen

These follow the pre-registered rule, against an average failure rate of 0.66%.

| Action | Segment | Observed failure rate | Predicted |
| --- | --- | --- | --- |
| Tighten | Accommodation and food, small-company accounts | 2.21% | 2.20% |
| Tighten | Manufacturing, small-company accounts | 1.83% | 1.15% |
| Tighten | Accommodation and food, micro accounts | 1.26% | 1.77% |
| Tighten | Construction, small-company accounts | 1.13% | 1.13% |
| Tighten | Wholesale and retail, small-company accounts | 1.09% | 0.94% |
| Loosen | Information and communication, micro accounts | 0.34% | 0.40% |
| Loosen | Professional and technical, micro accounts | 0.29% | 0.34% |
| Loosen | Real estate, small-company accounts | 0.24% | 0.35% |

Four of the five "tighten" segments also came out that way on the validation year. Construction with small-company accounts did not. Of the "loosen" segments, only professional and technical did.

"Small-company accounts" means the type of accounts filed. "Loosen" rests on low insolvency only. It says nothing about loan default, pricing or security.

## Where it is weak

1. **Companies not also in training.** Ranking holds, with an AUC of 0.811 (0.786 to 0.837), but the saving is £31 with a range of −£2 to £62. It is not proven for borrowers the model has never seen.
2. **The saving depends on assumptions.** It stays positive across all 15 loss and margin combinations, but ranges from £3 to £207. The 90% loss figure is partly judgement.
3. **Manufacturing risk is understated:** 0.94% predicted, 1.35% observed.
4. **The benchmark lends to everyone** at the base-case cut-off, so test D has one real comparison, not two.
5. **About half the market cannot be scored,** by weight in the training and validation years. Those companies go to manual review.
6. **One test year.** It cannot show how the model behaves in a different economy, and insolvencies recorded late may be missing from its final weeks.

## Sensitivity checks

| Check | AUC | Saving per £100,000 |
| --- | --- | --- |
| Main result | 0.832 | £71 (£51 to £90) |
| 1. Without real estate | 0.826 | £82 (£59 to £105) |
| 2. Without companies also in training | 0.811 | £31 (−£2 to £62) |
| 3. Without strike-offs in the window | 0.830 | £81 (£59 to £102) |
| 4. Weights capped at the 99.5th percentile | 0.832 | No change, because the cap equals the largest weight |
| 4b. Weights capped at 100 (added before opening) | 0.824 | Not meaningful, because the cap distorts the failure rate |
| 5. Failure as liquidation only | 0.833 | £54 (£34 to £74) |

Full output is in `outputs/test_result.txt` and `outputs/test_result.json`. The single opening is recorded in `outputs/openings.log`.
