"""Stage 3, up to the locked models. Uses training and validation data only; the sealed test file is never opened here.
Usage: m01_fit.py <distress.duckdb> <out_dir>"""
import sys, json, os, joblib, numpy as np
from sklearn.metrics import log_loss
from data import *; from evaluate import *; from models import Logistic, Boosted, SEED
db, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); R = {}
tr, va = rows(db, 'train'), rows(db, 'validation'); caps = stored_caps(db); assert set(tr.obs) == {'2022-12-01', '2023-12-01'} and set(va.obs) == {'2024-12-01'}
y, w = tr.failed.to_numpy(int), tr.sampling_weight.to_numpy(float); yv, wv = va.failed.to_numpy(int), va.sampling_weight.to_numpy(float)
early, late = (tr.obs == '2022-12-01').to_numpy(), (tr.obs == '2023-12-01').to_numpy()
caps22 = caps_from(tr[early]); X22, X23 = matrix(tr[early], caps22), matrix(tr[late], caps22); X, Xv = matrix(tr, caps), matrix(va, caps)

# ---- extra leakage check: any single input that is too good to be true
s = {}
for c in NUM + YESNO:
    for n, f, yy, ww in (('train', tr, y, w), ('validation', va, yv, wv)):
        x = f[c].fillna(caps[c][1] if c in caps else 0).to_numpy(float); a = auc(yy, x, ww); s.setdefault(c, {})[n] = max(a, 1 - a)
R['single_feature_auc'] = s; print('strongest single input', max((v[k], c, k) for c, v in s.items() for k in v))
# ---- settings: fit on the 2022 date, score the 2023 date, weighted log loss
def tune(make, grid):
    t = [(log_loss(y[late], np.clip(make(g).fit(X22, y[early], w[early]).risk(X23), 1e-9, 1 - 1e-9), sample_weight=w[late]), g) for g in grid]
    return min(t, key=lambda x: x[0]), [{'log_loss': a, 'setting': g} for a, g in t]
alphas = [float(a) for a in np.logspace(-2, 4, 25)]; rs = np.random.default_rng(SEED)
pick = lambda *a: a[int(rs.integers(len(a)))]
grid = [dict(num_leaves=pick(4, 8, 15, 31), learning_rate=float(10 ** rs.uniform(-2, -1)), n_estimators=int(rs.integers(50, 601)), min_child_samples=pick(50, 100, 200, 400),
             min_child_weight=float(10 ** rs.uniform(-1, 1.5)), subsample=float(rs.uniform(.6, 1)), colsample_bytree=float(rs.uniform(.5, 1)), reg_lambda=float(10 ** rs.uniform(-1, 2))) for _ in range(40)]
(l0, a0), T0 = tune(lambda a: Logistic(BENCHMARK, a), alphas); (l1, a1), T1 = tune(lambda a: Logistic(ALL, a), alphas); (l2, g2), T2 = tune(lambda g: Boosted(**g), grid)
base = float(w[early] @ y[early] / w[early].sum()); R['tuning'] = {'log_loss_constant_rate': log_loss(y[late], np.full(late.sum(), base), sample_weight=w[late]), 'benchmark': [l0, a0], 'logistic': [l1, a1], 'boosted': [l2, g2], 'all': {'benchmark': T0, 'logistic': T1, 'boosted': T2}}
print({k: v for k, v in R['tuning'].items() if k != 'all'})
# ---- extra leakage check: with outcomes shuffled, the models should learn nothing
sh = np.random.default_rng(SEED); A = {'logistic': [], 'boosted': []}
for _ in range(20):
    ys = sh.permutation(y); A['logistic'].append(auc(yv, Logistic(ALL, a1).fit(X, ys, w).risk(Xv), wv)); A['boosted'].append(auc(yv, Boosted(**g2).fit(X, ys, w).risk(Xv), wv))
R['shuffled_outcome_auc'] = {k: {'mean': float(np.mean(v)), 'min': min(v), 'max': max(v)} for k, v in A.items()}; print('shuffled', R['shuffled_outcome_auc'])
# ---- refit on all training rows, recalibrate on validation
models, risk, cal = {'benchmark': Logistic(BENCHMARK, a0), 'logistic': Logistic(ALL, a1), 'boosted': Boosted(**g2)}, {}, {}
for k, m in models.items():
    z = logit(m.fit(X, y, w).risk(Xv)); cal[k] = recalibrate(yv, z, wv); risk[k] = 1 / (1 + np.exp(-(cal[k][0] + cal[k][1] * z)))
    R[f'raw_{k}'] = {'auc_train': auc(y, m.risk(X), w), 'auc_validation': auc(yv, z, wv), 'calibration': cal[k], 'mean_raw_risk': float(wv @ m.risk(Xv) / wv.sum())}; print(k, R[f'raw_{k}'])
# ---- choose between logistic and boosted on validation only
P = {k: Ranked(yv, risk[k]) for k in risk}; bs = np.array([[P['boosted'].auc(v) - P['logistic'].auc(v), cost(yv, risk['boosted'] > cutoff(), v) - cost(yv, risk['logistic'] > cutoff(), v)] for v in (wv * q for q in draws(va))])
d = P['boosted'].auc(wv) - P['logistic'].auc(wv); dc = cost(yv, risk['boosted'] > cutoff(), wv) - cost(yv, risk['logistic'] > cutoff(), wv)
win = 'boosted' if ci(bs[:, 0])[0] > .01 and dc <= 0 else 'logistic'; R['choice'] = {'auc_difference': [d, *ci(bs[:, 0])], 'cost_difference': [dc, *ci(bs[:, 1])], 'chosen': win}; print(R['choice'])
lin = models['logistic']; R['logistic_effects'] = sorted(({'input': c, 'effect_per_sd': float(b)} for c, b in zip(lin.cols, lin.m.coef_[0])), key=lambda r: -abs(r['effect_per_sd']))
R['boosted_gain'] = sorted(({'input': c, 'share': float(g)} for c, g in zip(ALL, models['boosted'].m.booster_.feature_importance('gain') / models['boosted'].m.booster_.feature_importance('gain').sum())), key=lambda r: -r['share'])
joblib.dump({'models': models, 'calibration': cal, 'chosen': win, 'caps': caps, 'cutoff': cutoff(), 'trained_companies': sorted(set(tr.company_key.tolist()))}, f'{out}/locked_models.joblib')
json.dump(R, open(f'{out}/fit_report.json', 'w'), indent=1)
