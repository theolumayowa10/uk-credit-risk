"""Export quarterly failure counts for the trend chart: scored companies only, all four study years, no company identifiers.
Usage: p08_trend.py <distress.duckdb> <sealed.duckdb> <openings.log> <model_dir> <data_dir>"""

import sys, json, hashlib, duckdb, pandas as pd

db, sealed, log, model_dir, out = sys.argv[1:]
sys.path.insert(0, model_dir)
from open_sealed import open_sealed

c = duckdb.connect(db, read_only=True)
q = 'select company_key, obs_key, sampling_weight, failed, failure_start from '
y = pd.concat(
    [
        c.execute(q + 'fact_outcome where obs_key < 4').df(),
        open_sealed(
            sealed,
            log,
            'p08_trend.py',
            'reporting only, after the verdict: quarterly failure counts for the Power BI trend chart',
        )
        .execute(q + 'test_outcome')
        .df(),
    ]
)
f = (
    c.execute(
        'select company_key, obs_key, sector_code, accounts_band, observation_date from fact_company_date join dim_accounts_type using(accounts_type) join dim_observation_date using(obs_key) where is_scored'
    )
    .df()
    .merge(y, on=['company_key', 'obs_key'], validate='one_to_one')
)
s, o = pd.to_datetime(f.failure_start), pd.to_datetime(f.observation_date)
f['m'] = ((s.dt.year - o.dt.year) * 12 + s.dt.month - o.dt.month).where(f.failed == 1)
assert f.loc[f.failed == 1, 'm'].between(0, 12).all()
f['k'] = f.m.clip(upper=11) // 3  # a failure on the closing 1 December belongs to the last quarter
K = ['obs_key', 'sector_code', 'accounts_band']
T = []
for k in range(4):
    g = f.assign(hit=(f.k == k).astype(int))
    g['fw'] = g.hit * g.sampling_weight
    g = (
        g.groupby(K)
        .agg(
            companies_represented=('sampling_weight', 'sum'),
            failures_represented=('fw', 'sum'),
            failures_sampled=('hit', 'sum'),
        )
        .reset_index()
    )
    g['quarter_order'] = (g.obs_key - 1) * 4 + k + 1
    T.append(g)
t = pd.concat(T)
t['quarter_start'] = [
    (pd.Timestamp('2022-12-01') + pd.DateOffset(months=3 * (i - 1))).strftime('%b %Y') for i in t.quarter_order
]
p = t.groupby('quarter_order')[['failures_represented', 'companies_represented']].sum()
t['portfolio_rate'] = t.quarter_order.map(p.failures_represented / p.companies_represented)
t = t[
    [
        'quarter_order',
        'quarter_start',
        'sector_code',
        'accounts_band',
        'companies_represented',
        'failures_represented',
        'failures_sampled',
        'portfolio_rate',
    ]
].sort_values(['quarter_order', 'sector_code', 'accounts_band'])
t.to_csv(f'{out}/failure_trend.csv', index=False, float_format='%.10g')
b = pd.read_csv(f'{out}/portfolio_base.csv').iloc[0]
last = t[t.quarter_order > 12]
assert (
    last.failures_sampled.sum() == b.failures_scored
    and abs(
        last.failures_represented.sum() / last[last.quarter_order == 13].companies_represented.sum()
        - b.portfolio_failure_rate
    )
    < 1e-7
), 'does not add up to the test-year result'
m = json.load(open(f'{out}/manifest.json'))
m['failure_trend.csv'] = {
    'rows': len(t),
    'sha256': hashlib.sha256(open(f'{out}/failure_trend.csv', 'rb').read()).hexdigest(),
}
json.dump(m, open(f'{out}/manifest.json', 'w'), indent=1)
print(len(t), 'rows; the four test-year quarters add up to the test-year result')
print(p.failures_represented.div(p.companies_represented).round(5).tolist())
z = t.groupby(['sector_code', 'quarter_order']).sum(numeric_only=True)
z['r'] = 1000 * z.failures_represented / z.companies_represented
print(z.r.unstack().loc[['I', 'C', 'F', 'G', 'H', 'N']].round(1).to_string())
print(z.failures_sampled.unstack().loc[['I', 'C', 'F']].to_string())
