"""List every ltd/plc dissolved 2025-12-01..2026-11-30. Resumable. Usage: t01_list_dissolved.py <cache_dir> <out.csv>"""

import sys, csv, json, os, datetime as D
from concurrent.futures import ThreadPoolExecutor as T

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import ch

cache, out = sys.argv[1:3]
os.makedirs(cache, exist_ok=True)
days = [D.date(2025, 12, 1) + D.timedelta(i) for i in range(365)]


def lst(d, a, b):
    s, j = ch.get(
        f'{ch.A}/advanced-search/companies?company_type=ltd,plc&dissolved_from={d}&dissolved_to={d}&incorporated_from={a}&incorporated_to={b}&size=5000',
        8,
    )
    if s == 404:
        return []
    if s != 200 and a == b:
        raise RuntimeError(f'{d} {a} {b} {s}')
    if s != 200 or j['hits'] > len(j['items']):
        if a == b:
            raise RuntimeError(f'cannot split {d} {a}')
        m = a + (b - a) // 2
        return lst(d, a, m) + lst(d, m + D.timedelta(1), b)
    return [
        (
            i['company_number'],
            i.get('date_of_cessation') or f'none:{d}',
            i.get('date_of_creation'),
            i['company_type'],
            i['company_status'],
        )
        for i in j['items']
    ]


def day(d):
    f = f'{cache}/{d}.json'
    if not os.path.exists(f):
        try:
            r = lst(d, D.date(1840, 1, 1), d)
        except Exception as e:
            print(d, e, flush=True)
            return
        json.dump(r, open(f + '.t', 'w'))
        os.rename(f + '.t', f)


with T(5) as p:
    list(p.map(day, days))
miss = [d for d in days if not os.path.exists(f'{cache}/{d}.json')]
if miss:
    sys.exit(f'{len(miss)} days missing, run again: {miss[:5]}')
R = [tuple(x) for d in days for x in json.load(open(f'{cache}/{d}.json'))]
u = {r[0]: r for r in R}
w = csv.writer(open(out, 'w', newline=''))
w.writerow('company_number,dissolved,incorporated,type,status'.split(','))
w.writerows(sorted(u.values()))
print(len(R), len(u))
