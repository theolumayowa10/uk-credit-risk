"""List every ltd/plc dissolved from 2 Dec 2022 to 26 Dec 2026, with SIC codes. Resumable, one file per day.
Usage: s01_list_dissolved.py <cache_dir> <seconds>"""

import sys, json, os, time, datetime as D
from concurrent.futures import ThreadPoolExecutor
import ch

cache, secs = sys.argv[1], int(sys.argv[2])
os.makedirs(cache, exist_ok=True)
t0 = time.time()
days = [D.date(2022, 12, 2) + D.timedelta(i) for i in range((D.date(2026, 12, 26) - D.date(2022, 12, 2)).days + 1)]


def part(d, a, b):
    s, j = ch.fetch(
        f'{ch.API}/advanced-search/companies?company_type=ltd,plc&dissolved_from={d}&dissolved_to={d}'
        f'&incorporated_from={a}&incorporated_to={b}&size=5000',
        ch.MAIN,
    )
    if s == 404:
        return []
    if s != 200 or j['hits'] > len(j['items']):  # too many results (or a server error): split by incorporation date
        if a == b:
            raise RuntimeError(f'cannot list {d} {a}')
        m = a + (b - a) // 2
        return part(d, a, m) + part(d, m + D.timedelta(1), b)
    return [
        [
            i['company_number'],
            i.get('date_of_cessation'),
            i.get('date_of_creation'),
            i['company_type'],
            i['company_status'],
            '|'.join(i.get('sic_codes') or []),
        ]
        for i in j['items']
    ]


def day(d):
    f = f'{cache}/{d}.json'
    if os.path.exists(f) or time.time() - t0 > secs:
        return
    try:
        r = part(d, D.date(1840, 1, 1), d)
    except RuntimeError as e:
        print(e, flush=True)
        return
    json.dump(r, open(f + '.t', 'w'))
    os.rename(f + '.t', f)


with ThreadPoolExecutor(6) as p:
    list(p.map(day, days))
left = [d for d in days if not os.path.exists(f'{cache}/{d}.json')]
print('days listed', len(days) - len(left), 'of', len(days))
