"""Exploratory only, chosen after seeing results. Usage: t07_exploratory.py <t05b path> <reg_log> <reg_docs> <corrected_prefix> <out.json>"""

import sys, csv, json, importlib.util, collections, datetime as D

a = sys.argv[:]
sp = importlib.util.spec_from_file_location('m', a[1])
m = importlib.util.module_from_spec(sp)
sys.argv = ['x', 'none']
sp.loader.exec_module(m)
R = {k: list(csv.DictReader(open(f'{a[4]}_{k}.csv'))) for k in ('failed', 'survivors')}
O = {}


def cmp(name, f, den=lambda r: True):
    F, S = [[r for r in R[k] if den(r)] for k in ('failed', 'survivors')]
    x, y = sum(map(f, F)), sum(map(f, S))
    O[name] = dict(failed=[x, len(F)], survivors=[y, len(S)], gap_ci=m.gap(x, len(F), y, len(S)))


cmp('tagged_version_exists', lambda r: r['status'] == 'tagged')
cmp('all_figures_given_tagged', lambda r: r['recovered'] == 'True', lambda r: r['status'] == 'tagged')
cmp('recovered_ref_date_2021_on', lambda r: r['recovered'] == 'True', lambda r: r['ref_date'] >= '2021')
cmp('tagged_ref_date_2021_on', lambda r: r['status'] == 'tagged', lambda r: r['ref_date'] >= '2021')
G = m.load(a[2], a[3])[:200]
O['registered_insolvent'] = dict(
    n=len(G),
    recovered=sum(r['recovered'] for r in G),
    ci=m.wil(sum(r['recovered'] for r in G), len(G)),
    tagged=sum(r['status'] == 'tagged' for r in G),
    why=collections.Counter(r['why'] for r in G).most_common(),
    draw=collections.Counter(r['result'] for r in csv.DictReader(open(a[2]))),
)
F = [r for r in R['failed']]
O['failed_accounts_age_months'] = {}
v = sorted(
    (D.date.fromisoformat(r['ref_date']) - D.date.fromisoformat(r['acc_made_up'])).days / 30.44
    for r in F
    if r['acc_made_up']
)
O['failed_accounts_age_months'] = {
    q: round(v[int(p * (len(v) - 1))], 1) for q, p in (('p10', 0.1), ('median', 0.5), ('p90', 0.9))
}
A = list(csv.DictReader(open('/tmp/tr/failed.csv')))
O['ref_before_2021'] = sum(r['ref_date'] < '2021' for r in F)
json.dump(O, open(a[5], 'w'), indent=1)
print(json.dumps(O))
