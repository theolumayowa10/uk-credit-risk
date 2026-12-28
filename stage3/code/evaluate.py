"""Every metric in PREREGISTRATION.md sections 9 to 13, with sampling weights and bootstrap intervals.
The bootstrap draws companies with replacement inside each sampling group, 2,000 times."""
import numpy as np, pandas as pd
MARGIN, LOSS, LOAN, B, SEED = .0286, .90, 100_000, 2000, 20261228
cutoff = lambda m=MARGIN, l=LOSS: m / (m + l)
logit = lambda p: np.log(np.clip(p, 1e-9, 1 - 1e-9) / (1 - np.clip(p, 1e-9, 1 - 1e-9)))

class Ranked:
    """Weighted AUC that can be recalculated quickly for new weights. Ties count half."""
    def __init__(self, y, s): self.o = np.argsort(s, kind='stable'); self.y = y[self.o]; t = s[self.o]; self.start = np.flatnonzero(np.r_[True, t[1:] != t[:-1]])
    def auc(self, w):
        w = w[self.o]; a = np.add.reduceat(w * self.y, self.start); b = np.add.reduceat(w * (1 - self.y), self.start)
        return float((a * (np.cumsum(b) - b / 2)).sum() / (a.sum() * b.sum()))
def auc(y, s, w): return Ranked(y, s).auc(w)
def recalibrate(y, z, w):
    """Weighted logistic fit of the outcome on the model's log-odds. Returns intercept and slope."""
    a, b = 0., 1.; w = w / w.mean()
    for _ in range(50):
        p = 1 / (1 + np.exp(-np.clip(a + b * z, -30, 30))); g = w * (y - p); h = w * p * (1 - p)
        H = np.array([[h.sum(), (h * z).sum()], [(h * z).sum(), (h * z * z).sum()]]) + 1e-9 * np.eye(2); d = np.linalg.solve(H, [g.sum(), (g * z).sum()])
        a, b = a + d[0], b + d[1]
        if abs(d).max() < 1e-8: break
    return a, b
def cost(y, decline, w, m=MARGIN, l=LOSS): return float((w * np.where(decline, (1 - y) * m, y * l)).sum() / w.sum() * LOAN)
def average_precision(y, s, w):
    o = np.argsort(-s, kind='stable'); y, w = y[o], w[o]; t = np.cumsum(w * y); return float(((t / np.maximum(np.cumsum(w), 1e-12)) * w * y).sum() / t[-1])
def capture(y, s, w, share):
    o = np.argsort(-s, kind='stable'); c = np.cumsum(w[o]); k = c <= share * c[-1]; return float((w[o] * y[o])[k].sum() / (w * y).sum())
def draws(f, n=B, seed=SEED):
    """Weight multipliers, one row for each bootstrap sample. Companies are drawn within sampling groups."""
    r = np.random.default_rng(seed); g = f.sampling_group.to_numpy(); ix = [np.flatnonzero(g == k) for k in sorted(set(g))]
    for _ in range(n):
        m = np.zeros(len(f))
        for i in ix: m[i] = np.bincount(r.integers(0, len(i), len(i)), minlength=len(i))
        yield m
ci = lambda v: [float(x) for x in np.percentile(v, [2.5, 97.5])]

def headline(f, y, p, p0, w, n=B):
    """p and p0 are calibrated risks from the chosen model and the no-accounts benchmark."""
    z, dec, dec0, c = logit(p), p > cutoff(), p0 > cutoff(), np.zeros(len(y), bool); R, R0 = Ranked(y, p), Ranked(y, p0)
    def one(v):
        a, a0 = R.auc(v), R0.auc(v); k, k0, k1 = cost(y, dec, v), cost(y, dec0, v), cost(y, c, v)
        return [a, a0, a - a0, (v * y).sum() / (v * p).sum(), recalibrate(y, z, v)[1], k, k0, k1, k1 - k, k0 - k, average_precision(y, p, v), capture(y, p, v, .05), capture(y, p, v, .10),
                (v * dec).sum() / v.sum(), (v * y * dec).sum() / (v * y).sum(), (v * y * dec).sum() / max((v * dec).sum(), 1e-9)]
    names = ['auc', 'auc_benchmark', 'auc_gain', 'observed_over_predicted', 'calibration_slope', 'cost_model', 'cost_benchmark', 'cost_lend_to_all', 'saving_vs_lend_to_all', 'saving_vs_benchmark',
             'average_precision', 'failures_in_riskiest_5pct', 'failures_in_riskiest_10pct', 'share_declined', 'share_of_failures_declined', 'failure_rate_among_declined']
    est = one(w); bs = np.array([one(w * m) for m in draws(f, n)])
    return {k: [float(e), *ci(bs[:, i])] for i, (k, e) in enumerate(zip(names, est))}
def verdict(h):
    t = {'A_ranks_well': h['auc'][1] >= .70, 'B_accounts_add_value': h['auc_gain'][1] > .02,
         'C_risks_believable': .80 <= h['observed_over_predicted'][0] <= 1.25 and .80 <= h['calibration_slope'][0] <= 1.20,
         'D_saves_money': h['saving_vs_lend_to_all'][1] > 0 and h['saving_vs_benchmark'][1] > 0}
    v = 'success' if all(t.values()) else 'ranking only' if t['A_ranks_well'] and t['B_accounts_add_value'] else 'not successful'
    return {**{k: bool(x) for k, x in t.items()}, 'verdict': v}
def cost_grid(y, p, p0, w):
    out = []
    for l in (.40, .60, .75, .90, 1.0):
        for m in (.015, .0286, .05):
            c = cutoff(m, l); a, b, e = cost(y, p > c, w, m, l), cost(y, p0 > c, w, m, l), cost(y, np.zeros(len(y), bool), w, m, l)
            out.append({'loss': l, 'margin': m, 'cutoff': c, 'share_declined': float((w * (p > c)).sum() / w.sum()), 'saving_vs_lend_to_all': e - a, 'saving_vs_benchmark': b - a})
    return out
def by_part(f, y, p, w, col):
    out = []
    for k, i in f.groupby(col).indices.items():
        v = w[i]; n1 = int(y[i].sum())
        out.append({'part': str(k), 'rows': len(i), 'failures': n1, 'observed_pct': float(100 * (v * y[i]).sum() / v.sum()), 'predicted_pct': float(100 * (v * p[i]).sum() / v.sum()),
                    'auc': auc(y[i], p[i], v) if n1 >= 30 and n1 < len(i) else None})
    return sorted(out, key=lambda r: -r['rows'])
def segments(f, y, p, w, n=B):
    """Section 12: tighten, loosen or no change, by sector and accounts type, with Holm correction."""
    from scipy.stats import norm
    s = (f.sector_code + ' / ' + f.accounts_band).to_numpy().astype(object); fails = pd.Series(y).groupby(s).sum(); s = np.where(np.isin(s, fails[fails >= 30].index), s, 'Other')
    names = sorted(set(s)); I = np.array([s == k for k in names], float)
    rate = lambda v: (I @ (v * y)) / np.maximum(I @ v, 1e-9) - (v * y).sum() / v.sum()
    avg = (w * y).sum() / w.sum(); est = rate(w); bs = np.array([rate(w * m) for m in draws(f, n)]); pv = 2 * norm.sf(abs(est / bs.std(0)))
    o = np.argsort(pv); adj = np.empty(len(pv)); run = 0
    for r, i in enumerate(o): run = max(run, min(1, pv[i] * (len(pv) - r))); adj[i] = run
    pred = (I @ (w * p)) / (I @ w) - (w * p).sum() / w.sum(); out = []
    for i, k in enumerate(names):
        a = 'no change' if k == 'Other' or adj[i] >= .05 or np.sign(est[i]) != np.sign(pred[i]) else 'tighten' if est[i] > 0 else 'loosen'
        out.append({'segment': k, 'rows': int(I[i].sum()), 'failures': int((I[i] * y).sum()), 'observed_pct': float(100 * (est[i] + avg)), 'difference_points': [float(100 * est[i]), *[100 * x for x in ci(bs[:, i])]],
                    'predicted_pct': 100 * float((I[i] @ (w * p)) / (I[i] @ w)), 'p_holm': float(adj[i]), 'action': a})
    return sorted(out, key=lambda r: -r['observed_pct'])
def full_report(f, p, p0, trained_companies, n=B):
    """f holds outcomes, weights and sampling groups. Everything reported on the test year comes from this one function."""
    y, w = f.failed.to_numpy(float), f.sampling_weight.to_numpy(float); h = headline(f, y, p, p0, w, n)
    def sub(keep, y2=None, w2=None):
        g = f[keep].reset_index(drop=True); a = (y if y2 is None else y2)[keep]; b = (w if w2 is None else w2)[keep]
        r = headline(g, a, p[keep], p0[keep], b, 500); return {'rows': int(keep.sum()), 'failures': int(a.sum()), **{k: r[k] for k in ('auc', 'auc_gain', 'observed_over_predicted', 'calibration_slope', 'saving_vs_lend_to_all', 'saving_vs_benchmark')}}
    every = np.ones(len(f), bool); cap = np.percentile(w, 99.5)
    sens = {'1 without real estate': sub((f.sector_code != 'L').to_numpy()), '2 without companies also in training': sub(~f.company_key.isin(trained_companies).to_numpy()),
            '3 without strike-offs in the window': sub((f.struck_off_no_insolvency == 0).to_numpy()), '4 weights capped at the 99.5th percentile': sub(every, w2=np.minimum(w, cap)),
            '4b weights capped at 100 (added before the test year was opened, see DEVIATIONS.md)': sub(every, w2=np.minimum(w, 100.)),
            '5 failure as liquidation only': sub(every, y2=f.failed_liquidation_only.to_numpy(float))}
    g = f.assign(size=pd.cut(f.total_assets, [-np.inf, 1e4, 1e5, 1e6, np.inf], labels=['up to 10k', '10k to 100k', '100k to 1m', 'over 1m']).astype(str))
    return {'rows': len(f), 'failures': int(y.sum()), 'headline': h, 'rule': verdict(h), 'cost_grid': cost_grid(y, p, p0, w), 'by_sector': by_part(f, y, p, w, 'sector_code'),
            'by_accounts_type': by_part(f, y, p, w, 'accounts_band'), 'by_size': by_part(g, y, p, w, 'size'), 'segments': segments(f, y, p, w, n), 'sensitivity': sens}
