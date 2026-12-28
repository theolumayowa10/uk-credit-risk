"""Score one year with the locked models and produce every pre-registered result.
  m02_score.py rehearse <distress.duckdb> <locked_models.joblib> <out.json>
  m02_score.py TEST <distress.duckdb> <locked_models.joblib> <out.json> <sealed.duckdb> <openings.log> <LOCK.json>
The TEST mode refuses to run if any locked file has changed, or if the sealed file has been opened before."""
import sys, os, json, hashlib, joblib, numpy as np
from data import rows, matrix; from evaluate import full_report, logit
mode, db, lock, out = sys.argv[1:5]; assert mode in ('rehearse', 'TEST'); here = os.path.dirname(os.path.abspath(__file__))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
if mode == 'TEST':
    sealed, log, manifest = sys.argv[5:8]
    for name, h in json.load(open(manifest))['files'].items():
        p = {'distress.duckdb': db, 'locked_models.joblib': lock, 'SEALED_test_outcomes.duckdb': sealed}.get(name, f'{here}/{name}')
        assert sha(p) == h, f'{name} has changed since it was locked'
    assert not os.path.exists(log), 'the sealed test file has already been opened'
L = joblib.load(lock); f = rows(db, 'validation' if mode == 'rehearse' else 'test'); X = matrix(f, L['caps']); risk = {}
for k, m in L['models'].items(): a, b = L['calibration'][k]; risk[k] = 1 / (1 + np.exp(-(a + b * logit(m.risk(X)))))
if mode == 'TEST':
    from open_sealed import open_sealed
    y = open_sealed(sealed, log, 'm02_score.py', 'single pre-registered scoring of the test year').execute('select * from test_outcome').df()
    f = f.merge(y, on=['company_key', 'obs_key'], how='left', validate='one_to_one'); assert f.failed.notna().all()
f['calibrated_risk'] = risk[L['chosen']]; R = {'mode': mode, 'chosen_model': L['chosen'], **full_report(f, risk[L['chosen']], risk['benchmark'], L['trained_companies'])}
json.dump(R, open(out, 'w'), indent=1); f[['company_key', 'obs_key', 'calibrated_risk']].to_csv(out.replace('.json', '_risks.csv'), index=False)
print(R['mode'], R['chosen_model'], R['rows'], R['failures'])
for k, v in R['headline'].items(): print(f'{k:30s} {v[0]:10.4f}  ({v[1]:.4f} to {v[2]:.4f})')
print(R['rule'])
for s in ('by_accounts_type', 'by_size', 'by_sector', 'segments', 'cost_grid'): print('\n' + s); [print('  ', {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items()}) for r in R[s]]
print('\nsensitivity'); [print('  ', k, {a: ([round(x, 3) for x in b] if isinstance(b, list) else b) for a, b in v.items()}) for k, v in R['sensitivity'].items()]
