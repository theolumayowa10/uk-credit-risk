"""Exploratory: could the missing subtotal be rebuilt from its parts? Usage: t08_components.py <corrected_prefix> <t05b path> <reg_log> <reg_docs> <out.json>"""

import sys, csv, re, json, importlib.util, collections

a = sys.argv[:]
sp = importlib.util.spec_from_file_location('m', a[2])
m = importlib.util.module_from_spec(sp)
sys.argv = ['x', 'none']
sp.loader.exec_module(m)
base = dict(m.G)


def derived(d):
    ok, _ = m.usable(d)
    if ok:
        return True
    # current assets may instead be shown only as cash, debtors, stock or short-term investments
    m.G = dict(base)
    m.G.update({'CashBankOnHand': 'ca', 'Debtors': 'ca', 'TotalInventories': 'ca', 'CurrentAssetInvestments': 'ca'})
    r = m.usable(d)[0]
    m.G = dict(base)
    return r


O = {}
N = {}


def run(R, dd):
    return [r['status'] == 'tagged' and derived(open(f"{dd}/{r['company_number']}.doc", 'rb').read()) for r in R]


T = {k: list(csv.DictReader(open(f'{a[1]}_{k}.csv'))) for k in ('failed', 'survivors')}
V = {'failed': run(T['failed'], '/tmp/tr/docs_failed'), 'survivors': run(T['survivors'], '/tmp/tr/docs_surv')}
for nm, c in (('all', ''), ('ref_2021_on', '2021')):
    p = [
        (sum(v for r, v in zip(T[k], V[k]) if r['ref_date'] >= c), sum(r['ref_date'] >= c for r in T[k]))
        for k in ('failed', 'survivors')
    ]
    O['rebuilt_' + nm] = dict(failed=p[0], survivors=p[1], gap_ci=m.gap(*p[0], *p[1]))
G = m.load(a[3], a[4])[:200]
O['registered_ref_2021_on'] = [
    sum(r['recovered'] for r in G if r['ref_date'] >= '2021'),
    sum(r['ref_date'] >= '2021' for r in G),
]
O['registered_ref_before_2021'] = [
    sum(r['recovered'] for r in G if r['ref_date'] < '2021'),
    sum(r['ref_date'] < '2021' for r in G),
]
json.dump(O, open(a[5], 'w'), indent=1)
print(json.dumps(O))
