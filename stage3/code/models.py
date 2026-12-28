"""The two kinds of model, kept apart from the fitting script so that saved models can be loaded safely."""
from sklearn.linear_model import LogisticRegression
from lightgbm import LGBMClassifier
SEED = 20261228

class Logistic:
    """Logistic regression with an L2 penalty on standardised inputs. Weights are scaled to average one so the penalty means the same on any sample."""
    def __init__(self, cols, alpha): self.cols, self.alpha = cols, alpha
    def fit(self, X, y, w): Z = X[self.cols]; self.mu, self.sd = Z.mean(), Z.std().replace(0, 1); self.m = LogisticRegression(alpha=self.alpha, max_iter=5000).fit((Z - self.mu) / self.sd, y, sample_weight=w / w.mean()); return self
    def risk(self, X): return self.m.predict_proba((X[self.cols] - self.mu) / self.sd)[:, 1]
class Boosted:
    def __init__(self, **k): self.k = k
    def fit(self, X, y, w): self.m = LGBMClassifier(random_state=SEED, deterministic=True, force_row_wise=True, n_jobs=4, verbose=-1, subsample_freq=1, **self.k).fit(X, y, sample_weight=w / w.mean()); return self
    def risk(self, X): return self.m.predict_proba(X)[:, 1]
