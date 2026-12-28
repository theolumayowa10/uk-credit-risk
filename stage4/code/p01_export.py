"""Export the tables behind the Power BI report. Company names and numbers are left out, because the report is about segments, not named companies.
Usage: p01_export.py <distress.duckdb> <locked_models.joblib> <test_result.json> <sealed.duckdb> <openings.log> <model_dir> <out_dir>
"""

import sys, os, json, hashlib, joblib, numpy as np, pandas as pd, duckdb

db, lock, result, sealed, log, model_dir, out = sys.argv[1:8]
sys.path.insert(0, model_dir)
os.makedirs(out, exist_ok=True)
from data import rows, matrix
from evaluate import logit, cutoff
from open_sealed import open_sealed

R = json.load(open(result))
L = joblib.load(lock)
c = duckdb.connect(db, read_only=True)
y = (
    open_sealed(sealed, log, 'p01_export.py', 'reporting only, after the verdict: build the Power BI tables')
    .execute('select * from test_outcome')
    .df()
)
f = rows(db, 'test').merge(y, on=['company_key', 'obs_key'], validate='one_to_one')
X = matrix(f, L['caps'])


def risk(k):
    a, b = L['calibration'][k]
    return 1 / (1 + np.exp(-(a + b * logit(L['models'][k].risk(X)))))


f['risk'], f['bench'] = risk(L['chosen']), risk('benchmark')
saved = pd.read_csv(result.replace('.json', '_risks.csv'))
assert (
    abs(saved.set_index('company_key').calibrated_risk.reindex(f.company_key).to_numpy() - f.risk.to_numpy()).max()
    < 1e-12
), 'risks differ from the scored test year'
W = f.sampling_weight
o = np.argsort(-f.risk.to_numpy(), kind='stable')
cum = np.empty(len(f))
cum[o] = np.cumsum(W.to_numpy()[o]) / W.sum()
f['band'] = np.minimum(np.ceil(cum * 10), 10).astype(int)
kept = {s['segment'] for s in R['segments']}
seg = f.sector_code + ' / ' + f.accounts_band
f['segment_code'] = np.where(seg.isin(kept), seg, 'Other')
size = pd.cut(
    f.total_assets, [-np.inf, 1e4, 1e5, 1e6, np.inf], labels=['Up to £10k', '£10k to £100k', '£100k to £1m', 'Over £1m']
).astype(str)
rng = np.random.default_rng(4)
ref = (
    rng.permutation(len(f)) + 1
)  # a new random reference, so rows cannot be matched to the DuckDB company key by position
fact = pd.DataFrame(
    {
        'company_ref': ref,
        'segment_code': f.segment_code,
        'sector_code': f.sector_code,
        'accounts_band': f.accounts_band,
        'size_band': size,
        'risk_band': f.band,
        'predicted_risk': f.risk,
        'benchmark_risk': f.bench,
        'failed': f.failed.astype(int),
        'companies_represented': W,
    }
).sort_values('company_ref')
name = dict(c.execute('select sector_code, sector_name from dim_sector').fetchall())
short = {
    'A': 'Agriculture',
    'B': 'Mining',
    'C': 'Manufacturing',
    'D': 'Energy',
    'E': 'Water and waste',
    'F': 'Construction',
    'G': 'Wholesale and retail',
    'H': 'Transport and storage',
    'I': 'Hospitality',
    'J': 'Information and communication',
    'L': 'Real estate',
    'M': 'Professional services',
    'N': 'Business support',
    'O': 'Public administration',
    'P': 'Education',
    'Q': 'Health and social work',
    'R': 'Arts and recreation',
    'S': 'Other services',
    'T': 'Households',
    'U': 'Extraterritorial',
    '?': 'Not stated',
    'K': 'Finance and insurance',
}
sector = pd.DataFrame(
    [(k, short[k], name[k]) for k in sorted(name)]
    + [('Other', 'Small segments combined', 'Segments with fewer than 30 test failures')],
    columns=['sector_code', 'sector', 'official_section_name'],
)
bandname = {
    'micro': 'Micro accounts',
    'small': 'Small-company accounts',
    'larger': 'Larger accounts',
    'other': 'Type not listed',
    'mixed': 'Mixed',
}
bands = pd.DataFrame(
    [(k, v, i) for i, (k, v) in enumerate(bandname.items(), 1)],
    columns=['accounts_band', 'accounts_type', 'sort_order'],
)
S = []
for s in R['segments']:
    sc, ab = s['segment'].split(' / ') if ' / ' in s['segment'] else ('Other', 'mixed')
    d = s['difference_points']
    avg = s['observed_pct'] - d[0]
    S.append(
        (
            s['segment'],
            sc,
            ab,
            'Small segments combined' if sc == 'Other' else f"{short[sc]}, {ab}",
            s['rows'],
            s['failures'],
            s['observed_pct'] / 100,
            max(0, avg + d[1]) / 100,
            (avg + d[2]) / 100,
            s['predicted_pct'] / 100,
            s['p_holm'],
            s['action'].capitalize(),
        )
    )
segment = pd.DataFrame(
    S,
    columns=[
        'segment_code',
        'sector_code',
        'accounts_band',
        'segment',
        'companies_sampled',
        'failures_sampled',
        'observed_rate',
        'observed_low',
        'observed_high',
        'predicted_rate',
        'holm_p_value',
        'action',
    ],
)
h, rule = R['headline'], R['rule']
g = lambda k, d=2: tuple(h[k])
tests = pd.DataFrame(
    [
        (1, 'A. Ranks well', 'AUC', *g('auc'), 'Lower end at least 0.70', rule['A_ranks_well']),
        (
            2,
            'B. Accounts add value',
            'AUC gain over no-accounts benchmark',
            *g('auc_gain'),
            'Lower end above 0.02',
            rule['B_accounts_add_value'],
        ),
        (
            3,
            'C. Risks are believable',
            'Observed over predicted failures',
            *g('observed_over_predicted'),
            '0.80 to 1.25',
            rule['C_risks_believable'],
        ),
        (
            4,
            'C. Risks are believable',
            'Calibration slope',
            *g('calibration_slope'),
            '0.80 to 1.20',
            rule['C_risks_believable'],
        ),
        (
            5,
            'D. Saves money',
            'Saving per £100,000 lent (£)',
            *g('saving_vs_lend_to_all'),
            'Lower end above 0',
            rule['D_saves_money'],
        ),
    ],
    columns=['test_order', 'test', 'measure_name', 'estimate', 'low', 'high', 'needed', 'held'],
)
tests['held'] = np.where(tests.held, 'Yes', 'No')
fmt = lambda v, m: f'£{v:,.0f}' if '£' in m else f'{v:.3f}' if 'AUC' in m else f'{v:.2f}'
tests['result_text'] = [
    f'{fmt(r.estimate, r.measure_name)} ({fmt(r.low, r.measure_name)} to {fmt(r.high, r.measure_name)})'
    for r in tests.itertuples()
]
G = [(m, 0.0, 0.0) for m in ('Chosen model', 'No-accounts benchmark')]
for m, s in (('Chosen model', f.risk), ('No-accounts benchmark', f.bench)):
    q = np.argsort(-s.to_numpy(), kind='stable')
    cw = np.cumsum(W.to_numpy()[q]) / W.sum()
    cf = np.cumsum((W * f.failed).to_numpy()[q]) / (W * f.failed).sum()
    G += [(m, i / 100, float(cf[min(np.searchsorted(cw, i / 100, 'right'), len(cw) - 1)])) for i in range(1, 101)]
gains = pd.DataFrame(G, columns=['model', 'share_of_companies', 'share_of_failures'])
sensitivity = pd.DataFrame(
    [
        (
            i,
            n,
            v['auc'][0],
            v['auc'][1],
            v['auc'][2],
            *(v['saving_vs_lend_to_all'] if not k.startswith('4b') else (None,) * 3),
        )
        for i, (n, k, v) in enumerate(
            [
                (
                    {
                        '1': 'Without real estate',
                        '2': 'Only companies not in training',
                        '3': 'Without strike-offs',
                        '4 ': 'Weights capped at 99.5th percentile',
                        '4b': 'Weights capped at 100 (added check)',
                        '5': 'Liquidation only',
                    }[k[:2] if k[0] == '4' else k[0]],
                    k,
                    v,
                )
                for k, v in R['sensitivity'].items()
            ],
            1,
        )
    ],
    columns=['check_order', 'check_name', 'auc', 'auc_low', 'auc_high', 'saving', 'saving_low', 'saving_high'],
)
cov = (
    c.execute(
        "select company_key, obs_key, sector_code, status_code, status_name from fact_company_date join dim_scoring_status using(status_code) where obs_key=4"
    )
    .df()
    .merge(y, on=['company_key', 'obs_key'], validate='one_to_one')
)
cov['fw'] = cov.sampling_weight * cov.failed
coverage = (
    cov.groupby(['sector_code', 'status_name'])
    .agg(
        companies_represented=('sampling_weight', 'sum'),
        failures_represented=('fw', 'sum'),
        companies_sampled=('failed', 'size'),
    )
    .reset_index()
)
base = pd.DataFrame(
    [(R['rows'], R['failures'], float((W * f.failed).sum() / W.sum()), '2025-12-01', '2026-12-01', cutoff())],
    columns=[
        'companies_scored',
        'failures_scored',
        'portfolio_failure_rate',
        'scored_on',
        'failures_to',
        'base_cutoff',
    ],
)
loss = pd.DataFrame({'loss_if_failed': [0.40, 0.50, 0.60, 0.75, 0.90, 1.0]})
margin = pd.DataFrame({'margin': [0.015, 0.02, 0.0286, 0.035, 0.05]})
cuts = pd.DataFrame(
    {'cutoff': [round(x, 4) for x in np.r_[np.arange(0.005, 0.08, 0.0025), np.arange(0.08, 0.1601, 0.01)]]}
)
access = pd.DataFrame(
    [
        ('hospitality.lead@example.com', 'I'),
        ('industry.lead@example.com', 'C'),
        ('industry.lead@example.com', 'F'),
        ('industry.lead@example.com', 'G'),
    ],
    columns=['user_email', 'sector_code'],
)
T = {
    'fact_scored_company': fact,
    'dim_sector': sector,
    'dim_accounts_type': bands,
    'segment_result': segment,
    'success_test': tests,
    'gains_curve': gains,
    'sensitivity_check': sensitivity,
    'coverage': coverage,
    'portfolio_base': base,
    'scenario_loss': loss,
    'scenario_margin': margin,
    'scenario_cutoff': cuts,
    'security_access': access,
}
for k, t in T.items():
    t.to_csv(f'{out}/{k}.csv', index=False, float_format='%.10g')
# ---- checks that halt the export
F = pd.read_csv(f'{out}/fact_scored_company.csv')
w = F.companies_represented
ok = {
    'rows match the scored test year': len(F) == R['rows'] and F.failed.sum() == R['failures'],
    'references are unique': F.company_ref.is_unique,
    'every sector is known': set(F.sector_code) <= set(sector.sector_code)
    and set(coverage.sector_code) <= set(sector.sector_code),
    'every accounts type is known': set(F.accounts_band) | set(segment.accounts_band) <= set(bands.accounts_band),
    'every segment is known': set(F.segment_code) == set(segment.segment_code),
    'no company number or key exported': not any(
        'number' in x or x == 'company_key' for t in T.values() for x in t.columns
    ),
    'observed over predicted agrees': abs(
        (w * F.failed).sum() / (w * F.predicted_risk).sum() - h['observed_over_predicted'][0]
    )
    < 1e-6,
    'share declined agrees': abs(w[F.predicted_risk > cutoff()].sum() / w.sum() - h['share_declined'][0]) < 1e-6,
    'gains agree at 10%': abs(
        gains[(gains.model == 'Chosen model') & (gains.share_of_companies == 0.1)].share_of_failures.iloc[0]
        - h['failures_in_riskiest_10pct'][0]
    )
    < 0.01,
}
for k, v in ok.items():
    print('pass' if v else 'FAIL', '|', k)
if not all(ok.values()):
    raise SystemExit('EXPORT HALTED')
json.dump(
    {
        k + '.csv': {'rows': len(t), 'sha256': hashlib.sha256(open(f'{out}/{k}.csv', 'rb').read()).hexdigest()}
        for k, t in T.items()
    },
    open(f'{out}/manifest.json', 'w'),
    indent=1,
)
for k in ('segment_result', 'success_test', 'sensitivity_check', 'portfolio_base'):
    print(T[k].to_string())
print(coverage.groupby('status_name')[['companies_represented', 'failures_represented']].sum())
