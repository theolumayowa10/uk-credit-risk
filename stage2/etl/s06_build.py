"""Build the DuckDB star schema, run every data quality and leakage check, and halt on the first failed 'halt' check.
A failed build leaves no usable database: the file is written under a temporary name and only renamed when all checks pass.
Usage: s06_build.py <work.db> <out_dir> [--trial]     (--trial skips the minimum failure counts, for testing on a few companies)
"""

import sys, os, json, sqlite3, csv, collections, inspect, hashlib, duckdb, pandas as pd
from rules import *
import features, preprocess

work, out = sys.argv[1], sys.argv[2]
trial = '--trial' in sys.argv
os.makedirs(out, exist_ok=True)
MAIN_DB, SEALED = f'{out}/distress.duckdb', f'{out}/SEALED_test_outcomes.duckdb'
for f in (MAIN_DB, SEALED, MAIN_DB + '.building', SEALED + '.building'):
    if os.path.exists(f):
        os.remove(f)
w = sqlite3.connect(work)
w.row_factory = sqlite3.Row
CHECKS = []


def check(name, level, ok, detail):
    CHECKS.append((name, level, 'pass' if ok else 'FAIL', str(detail)))


# ---------- 1. read the working store ----------
frame = {r['sampling_group']: r for r in w.execute('select * from frame')}
ins = {r['company_number']: r for r in w.execute('select * from insolvency')}
fil = {r['company_number']: r for r in w.execute('select * from filings')}
doc = {r['doc_id']: r for r in w.execute('select * from document')}
par = {r['doc_id']: dict(r) for r in w.execute('select * from parsed')}
companies, rows, outcomes, pending, undated = [], [], [], collections.Counter(), 0
for s in w.execute('select * from sample order by company_number'):
    cn, inc, dis = s['company_number'], s['incorporated'], s['dissolved']
    if not any(in_scope(o, inc, dis, None, None) for o in OBS_DATES):
        continue
    i = ins.get(cn)
    if not i or i['status'] == -1:
        pending['insolvency record'] += 1
        continue
    q, m, lq = qualifying_start(i['body']), solvent_start(i['body']), liquidation_start(i['body'])
    undated += undated_qualifying(i['body'])
    if not (s['keep_if_not_insolvent'] or q):
        continue  # stood for by the one in six that was kept
    dates = [o for o in OBS_DATES if in_scope(o, inc, dis, q, m)]
    if not dates:
        continue
    f = frame[s['sampling_group']]
    diss = s['sampling_group'].startswith('diss')
    weight = f['n_frame'] / min(f['n_draw'], f['n_frame']) * (6 if diss and not q else 1)
    key = len(companies) + 1
    excl = finance_or_dormant_sic(s['sic_codes'])
    companies.append(
        (
            key,
            cn,
            s['company_type'],
            inc,
            (s['sic_codes'] or '').split('|')[0] or None,
            features.sic_section(s['sic_codes']),
        )
    )
    fl = fil.get(cn)
    items = json.loads(fl['body']) if fl and fl['status'] == 200 else []
    if not excl and (not fl or fl['status'] == -1):
        pending['filing list'] += 1
        continue
    for o in dates:
        a = latest_accounts(items, o)
        ft = b = p = None
        d = a['doc'].rsplit('/', 1)[1] if a and a['doc'] else None
        if excl:
            st = 'excluded_sector'
        elif not a:
            st = 'no_accounts_24_months'
        elif is_dormant(a['description']):
            st = 'latest_accounts_dormant'
        elif not d:
            st = 'no_document'
        elif d not in doc or doc[d]['status'].startswith('error'):
            pending['accounts file'] += 1
            continue
        elif doc[d]['status'] != 'tagged':
            st = 'no_tagged_version'
        elif d not in par:
            pending['accounts not yet read'] += 1
            continue
        elif par[d]['parse_status'] != 'ok':
            st = 'unreadable'
        else:
            p = par[d]
            bs = a['made_up'] or p['bs_date']
            if not bs or bs > a['date']:
                st = 'balance_sheet_date_invalid'
            else:
                ft, b = features.make(p, a, inc, s['sic_codes'], o)
                st = 'scored' if ft else 'figures_missing'
        okey = list(OBS_DATES).index(o) + 1
        ft = ft or {}
        b = b or {}
        rows.append(
            {
                'company_key': key,
                'obs_key': okey,
                'sector_code': features.sic_section(s['sic_codes']),
                'status_code': st,
                'is_scored': st == 'scored',
                'accounts_type': features.accounts_type(a['description']) if a else 'none',
                'accounts_filed_on': a['date'] if a else None,
                'balance_sheet_date': (a['made_up'] or (p or {}).get('bs_date')) if a else None,
                'tagged_balance_sheet_date': (p or {}).get('bs_date'),
                'doc_id': d,
                **{
                    k: b.get(k)
                    for k in (
                        'current_assets',
                        'creditors_1y',
                        'working_capital',
                        'fixed_assets',
                        'total_assets',
                        'net_assets',
                        'cash',
                        'employees',
                    )
                },
                'reading_flags': b.get('flags') or None,
                **{k: ft.get(k) for k in features.NAMES if k != 'sic_section'},
            }
        )
        end = window_end(o)
        y = outcome(q, o)
        outcomes.append(
            {
                'company_key': key,
                'obs_key': okey,
                'sampling_group': s['sampling_group'],
                'sampling_weight': weight,
                'failed': y,
                'failed_liquidation_only': outcome(lq, o),
                'failure_start': q if y else None,
                'struck_off_no_insolvency': int(bool(dis) and o < dis <= end and not y and not (m and m <= end)),
            }
        )

# ---------- 2. write the star schema; test-year outcomes go to a separate file ----------
con = duckdb.connect(MAIN_DB + '.building')
test = [k + 1 for k, v in enumerate(OBS_DATES.values()) if v == 'test']


def put(c, name, data, cols=None):
    df = pd.DataFrame(data, columns=cols)
    c.register('df', df)
    c.execute(f'create table {name} as select * from df')
    c.unregister('df')


put(
    con,
    'dim_company',
    companies,
    ['company_key', 'company_number', 'company_type', 'incorporated_on', 'first_sic_code', 'sector_code'],
)
put(
    con,
    'dim_observation_date',
    [(i + 1, o, s, o, window_end(o)) for i, (o, s) in enumerate(OBS_DATES.items())],
    ['obs_key', 'observation_date', 'split', 'window_after', 'window_to'],
)
put(con, 'dim_sector', [(s, n) for s, _, _, n in features.SECTIONS], ['sector_code', 'sector_name'])
STATUS = {
    'scored': 'Scored',
    'excluded_sector': 'Excluded: finance, insurance or dormant code',
    'no_accounts_24_months': 'No accounts in the prior 24 months',
    'latest_accounts_dormant': 'Latest accounts are dormant',
    'no_document': 'No document held',
    'no_tagged_version': 'Paper or PDF only, no tagged version',
    'unreadable': 'Tagged file could not be read',
    'balance_sheet_date_invalid': 'Balance sheet date missing or after filing',
    'figures_missing': 'Needed figures not tagged',
}
put(con, 'dim_scoring_status', list(STATUS.items()), ['status_code', 'status_name'])
put(
    con,
    'dim_accounts_type',
    [
        (t, features.band(f'accounts-with-accounts-type-{t}') if t != 'none' else 'none')
        for t in sorted({r['accounts_type'] for r in rows})
    ],
    ['accounts_type', 'accounts_band'],
)
f = pd.DataFrame(rows)
f = f.drop(columns='accounts_band')
NUM = [
    c
    for c in f.columns
    if c
    not in (
        'sector_code',
        'status_code',
        'is_scored',
        'accounts_type',
        'accounts_filed_on',
        'balance_sheet_date',
        'tagged_balance_sheet_date',
        'doc_id',
        'reading_flags',
        'company_key',
        'obs_key',
    )
]
f[NUM] = f[NUM].astype(float)
put(con, 'fact_company_date', f)
con.execute(
    """alter table fact_company_date alter accounts_filed_on type date; alter table fact_company_date alter balance_sheet_date type date;
 alter table fact_company_date alter tagged_balance_sheet_date type date; alter table dim_company alter incorporated_on type date;
 alter table dim_observation_date alter observation_date type date; alter table dim_observation_date alter window_after type date; alter table dim_observation_date alter window_to type date;"""
)
o = pd.DataFrame(outcomes)
put(con, 'fact_outcome', o[~o.obs_key.isin(test)])
con.execute('alter table fact_outcome alter failure_start type date')
sealed = duckdb.connect(SEALED + '.building')
put(sealed, 'test_outcome', o[o.obs_key.isin(test)])
sealed.close()
params = preprocess.fit(con)
put(
    con,
    'preprocessing_from_training',
    [(k, *v) for k, v in params.items()],
    ['feature', 'cap_low_p01', 'median', 'cap_high_p99'],
)
q1 = lambda s: con.execute(s).fetchall()[0][0]

# ---------- 3. data quality ----------
check('DQ01 nothing left to fetch', 'halt', not pending, dict(pending) or 'complete')
for t, k in (
    ('dim_company', 'company_key'),
    ('dim_company', 'company_number'),
    ('dim_sector', 'sector_code'),
    ('dim_scoring_status', 'status_code'),
    ('dim_accounts_type', 'accounts_type'),
    ('dim_observation_date', 'obs_key'),
    ('fact_company_date', 'company_key, obs_key'),
    ('fact_outcome', 'company_key, obs_key'),
):
    n = q1(f'select count(*) from (select {k} from {t} group by all having count(*)>1)')
    check(f'DQ02 unique key: {t}({k})', 'halt', n == 0, f'{n} duplicated')
for d, k in (
    ('dim_company', 'company_key'),
    ('dim_sector', 'sector_code'),
    ('dim_scoring_status', 'status_code'),
    ('dim_accounts_type', 'accounts_type'),
    ('dim_observation_date', 'obs_key'),
):
    n = q1(f'select count(*) from fact_company_date anti join {d} using({k})')
    check(f'DQ03 every fact row matches {d}', 'halt', n == 0, f'{n} orphans')
n = q1(
    "select count(*) from (from fact_company_date semi join (from dim_observation_date where split<>'test') using(obs_key)) a full join fact_outcome b using(company_key,obs_key) where a.is_scored is null or b.failed is null"
)
check('DQ04 each train and validation row has one outcome', 'halt', n == 0, f'{n} unmatched')
kept = collections.Counter()
g_of = {}
for s in w.execute('select sampling_group, count(*) n from sample group by 1'):
    kept[s['sampling_group']] = s['n']
bad = {g: (kept[g], r['n_draw'], r['n_frame']) for g, r in frame.items() if kept[g] != min(r['n_draw'], r['n_frame'])}
check('DQ05 sample size equals planned draw in every group', 'halt', trial or not bad, bad or dict(kept))
st = collections.Counter(d['status'] for d in doc.values())
ps = collections.Counter(p['parse_status'] for p in par.values())
check('DQ06 every accounts file matches its recorded hash', 'halt', not ps['hash_mismatch'], dict(ps))
check(
    'DQ07 tagged files that cannot be read, 1% at most',
    'halt',
    sum(v for k, v in ps.items() if k != 'ok') <= 0.01 * max(1, sum(ps.values())),
    dict(ps),
)
sc = q1('select count(*) from fact_company_date where is_scored')
share = lambda c: q1(f'select count(*) from fact_company_date where is_scored and ({c})') / max(sc, 1)
n = q1(
    "select count(*) from fact_company_date where is_scored and (current_assets is null or working_capital is null or net_assets is null or abs(total_assets-fixed_assets-current_assets)>1 or abs(working_capital-(current_assets-creditors_1y))>1)"
)
check('DQ08 scored rows have the needed figures and add up', 'halt', n == 0, f'{n} of {sc} break')
x = share("tagged_balance_sheet_date is distinct from balance_sheet_date")
check('DQ09 tagged balance sheet date differs from the register, 5% at most', 'halt', x <= 0.05, f'{x:.2%}')
x = share("contains(reading_flags,'do_not_reconcile')")
check('DQ10 net assets do not reconcile, 10% at most', 'halt', x <= 0.10, f'{x:.2%}')
n = q1(
    "select count(*) from fact_company_date where is_scored and (balance_sheet_date>accounts_filed_on or log_age is null)"
)
check('DQ11 dates in order on scored rows', 'halt', n == 0, n)
nq = sum(
    1
    for i in ins.values()
    if i['body'] and any(c.get('type') in QUALIFYING for c in json.loads(i['body']).get('cases', []))
)
check(
    'DQ12 qualifying insolvencies with no usable start date, 1% at most',
    'halt',
    undated <= 0.01 * max(nq, 1),
    f'{undated} of {nq}',
)
x = q1(
    "select count(*) filter (accounts_band='other')/greatest(count(*),1) from fact_company_date join dim_accounts_type using(accounts_type) where is_scored"
)
check('DQ13 accounts type not in the micro/small/larger list, 1% at most', 'halt', x <= 0.01, f'{x:.2%}')
allo = o.merge(f[['company_key', 'obs_key', 'is_scored']], on=['company_key', 'obs_key'])
allo['split'] = allo.obs_key.map(lambda k: list(OBS_DATES.values())[k - 1])
fails = allo[allo.is_scored & (allo.failed == 1)].groupby('split').size().to_dict()
check(
    'DQ14 minimum scoreable failures (1,000 train, 500 validation, 500 test)',
    'halt',
    trial or (fails.get('train', 0) >= 1000 and fails.get('validation', 0) >= 500 and fails.get('test', 0) >= 500),
    fails,
)
for c in (
    'working_capital_sign_wrong',
    'net_assets_sign_wrong',
    'working_capital_differs',
    'working_capital_unchecked',
    'current_assets_from_parts',
):
    x = share(f"contains(reading_flags,'{c}')")
    check(f'DQ15 reported: {c}', 'report', True, f'{x:.2%} of scored rows')
check(
    'DQ16 reported: total assets zero or below, ratios left missing',
    'report',
    True,
    f"{share('total_assets<=0'):.2%} of scored rows",
)
for c in NUM[8:]:
    check(f'DQ17 reported: missing {c}', 'report', True, f'{share(c + " is null"):.2%} of scored rows')

# ---------- 4. leakage, numbered as in PREREGISTRATION.md section 7 ----------
n = q1(
    'select count(*) from fact_company_date join dim_observation_date using(obs_key) where accounts_filed_on>=observation_date'
)
check('LK1 accounts filed before the observation date', 'halt', n == 0, f'{n} breaches')
args = set(inspect.signature(features.make).parameters)
cols = {r[0] for r in con.execute('describe fact_company_date').fetchall()} | {
    r[0] for r in con.execute('describe dim_company').fetchall()
}
forbidden = [
    c
    for c in cols
    if any(
        t in c for t in ('dissol', 'insolv', 'sampling', 'weight', 'group', 'failed', 'failure', 'struck', 'register')
    )
]
check(
    'LK2 feature code is given no status, dissolution, insolvency, group or weight',
    'halt',
    args == {'parsed', 'filing', 'incorporated', 'sics', 'obs'} and not forbidden,
    f'inputs {sorted(args)}; forbidden columns {forbidden}',
)
con.execute(
    "begin; update fact_company_date set "
    + ', '.join(f'{c}=1e9' for c in preprocess.NUMERIC)
    + " where obs_key in (select obs_key from dim_observation_date where split<>'train')"
)
same = preprocess.fit(con) == params
con.execute('rollback')
check(
    'LK3 medians and caps do not move when validation and test rows are corrupted',
    'halt',
    same,
    'unchanged' if same else 'CHANGED',
)
od = list(OBS_DATES)
check(
    'LK4 no failure window passes the next observation date',
    'halt',
    all(window_end(a) <= b for a, b in zip(od, od[1:])),
    [window_end(a) for a in od],
)
started = {}
for c in companies:
    started[c[0]] = qualifying_start(ins[c[1]]['body'])
n = sum(1 for r in outcomes if started[r['company_key']] and started[r['company_key']] <= od[r['obs_key'] - 1])
check('LK5 no insolvency started on or before the observation date', 'halt', n == 0, f'{n} breaches')
n = q1("select count(*) from fact_outcome join dim_observation_date using(obs_key) where split='test'")
check('LK6 no test outcome in the main database', 'halt', n == 0, f'{n} rows')

# ---------- 5. finish or halt ----------
put(con, 'audit_checks', CHECKS, ['check_name', 'level', 'result', 'detail'])
put(
    con,
    'audit_sampling_frame',
    [tuple(r) for r in frame.values()],
    ['sampling_group', 'companies_in_frame', 'companies_drawn'],
)
con.close()
with open(f'{out}/checks.csv', 'w', newline='') as h:
    c = csv.writer(h)
    c.writerow(['check', 'level', 'result', 'detail'])
    c.writerows(CHECKS)
failed = [c for c in CHECKS if c[1] == 'halt' and c[2] == 'FAIL']
for c in CHECKS:
    print(c[2], '|', c[0], '|', c[3])
if failed:
    os.remove(MAIN_DB + '.building')
    os.remove(SEALED + '.building')
    raise SystemExit(f'BUILD HALTED: {len(failed)} check(s) failed. No database was written.')
os.rename(MAIN_DB + '.building', MAIN_DB)
os.rename(SEALED + '.building', SEALED)
for p in (MAIN_DB, SEALED):
    print(hashlib.sha256(open(p, 'rb').read()).hexdigest(), os.path.basename(p))
