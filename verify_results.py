"""Recalculate the headline results from the published data and compare them with the recorded test result.

Needs only pandas and numpy: no API key, no download, and none of the project's own metric code.
Usage: python verify_results.py
"""

import json
import pathlib
import sys

import numpy as np
import pandas as pd

HERE = pathlib.Path(__file__).parent
rows = pd.read_csv(HERE / "stage4/data/fact_scored_company.csv")
recorded = json.loads((HERE / "stage3/outputs/test_result.json").read_text())

weight = rows.companies_represented.to_numpy()
failed = rows.failed.to_numpy()
risk = rows.predicted_risk.to_numpy()
benchmark = rows.benchmark_risk.to_numpy()

LOSS, MARGIN = 0.90, 0.0286  # fixed in PREREGISTRATION.md, section 11
CUT_OFF = MARGIN / (MARGIN + LOSS)


def auc(score):
    """Weighted chance that a failed company is ranked above a surviving one. Ties count half."""
    d = pd.DataFrame({"s": score, "bad": weight * failed, "good": weight * (1 - failed)}).groupby("s").sum()
    good_below = d.good.cumsum() - d.good
    return (d.bad * (good_below + d.good / 2)).sum() / (d.bad.sum() * d.good.sum())


def cost(declined):
    """Expected cost per 100,000 pounds lent: failures let through plus margin given up."""
    lost = np.where(declined, (1 - failed) * MARGIN, failed * LOSS)
    return np.average(lost, weights=weight) * 100_000


def calibration_slope():
    """Weighted logistic regression of the outcome on the log-odds of the predicted risk."""
    x = np.column_stack([np.ones(len(risk)), np.log(risk / (1 - risk))])
    b = np.array([0.0, 1.0])
    for _ in range(50):
        p = 1 / (1 + np.exp(-x @ b))
        b = b + np.linalg.solve((x * (weight * p * (1 - p))[:, None]).T @ x, x.T @ (weight * (failed - p)))
    return b[1]


declined = risk > CUT_OFF
order = np.argsort(-risk)
top_tenth = np.cumsum(weight[order]) / weight.sum() <= 0.10
bad = weight * failed

mine = {
    "auc": auc(risk),
    "auc_benchmark": auc(benchmark),
    "auc_gain": auc(risk) - auc(benchmark),
    "observed_over_predicted": bad.sum() / (weight * risk).sum(),
    "calibration_slope": calibration_slope(),
    "cost_model": cost(declined),
    "cost_lend_to_all": cost(np.zeros(len(risk), bool)),
    "saving_vs_lend_to_all": cost(np.zeros(len(risk), bool)) - cost(declined),
    "failures_in_riskiest_10pct": bad[order][top_tenth].sum() / bad.sum(),
    "share_declined": weight[declined].sum() / weight.sum(),
    "share_of_failures_declined": bad[declined].sum() / bad.sum(),
}

wrong = 0
print(f"{'measure':<30}{'recalculated':>14}{'recorded':>14}")
for name, value in mine.items():
    entry = recorded["headline"][name]
    expected = entry[0] if isinstance(entry, list) else entry
    same = abs(value - expected) <= 1e-3 * max(1, abs(expected))
    wrong += not same
    print(f"{name:<30}{value:>14.4f}{expected:>14.4f}  {'match' if same else 'DIFFERENT'}")
print("All match." if not wrong else f"{wrong} differ.")
sys.exit(bool(wrong))
