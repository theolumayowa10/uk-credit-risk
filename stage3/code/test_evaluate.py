"""Compare the hand-written metrics with scikit-learn and with worked examples."""
import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.linear_model import LogisticRegression
from evaluate import *
r = np.random.default_rng(1); n = 4000; s = np.round(r.normal(size=n), 2); y = (r.random(n) < 1 / (1 + np.exp(3 - s))).astype(float); w = r.exponential(size=n) * 50; p = 1 / (1 + np.exp(3 - .7 * s))
assert abs(auc(y, s, w) - roc_auc_score(y, s, sample_weight=w)) < 1e-10
u = s + r.normal(size=n) * 1e-6; assert abs(average_precision(y, u, w) - average_precision_score(y, u, sample_weight=w)) < 1e-9
a, b = recalibrate(y, logit(p), w); m = LogisticRegression(alpha=1e-9, tol=1e-10, max_iter=1000).fit(logit(p)[:, None], y, sample_weight=w); assert abs(b - m.coef_[0, 0]) < 1e-3 and abs(a - m.intercept_[0]) < 1e-3
assert abs(cutoff() - .0308) < 5e-5
# two good borrowers and one failure: lending to all loses 90,000 / 3; declining the failure and one good loses 2,860 / 3
Y, W = np.array([0., 0., 1.]), np.ones(3); assert abs(cost(Y, np.array([0, 0, 0], bool), W) - 30000) < 1e-6 and abs(cost(Y, np.array([1, 0, 1], bool), W) - 2860 / 3) < 1e-6
assert abs(capture(np.array([1., 0, 0, 0, 1, 0, 0, 0, 0, 0]), -np.arange(10.), np.ones(10), .1) - .5) < 1e-9
print('all metric tests passed')
