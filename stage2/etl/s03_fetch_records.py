"""Fetch each sampled company's insolvency record and, where needed, its accounts filing list. Resumable.
Usage: s03_fetch_records.py <work.db> <seconds>"""

import sys, json, sqlite3, time
from concurrent.futures import ThreadPoolExecutor
import ch
from rules import OBS_DATES, in_scope, qualifying_start, solvent_start, finance_or_dormant_sic

work, secs = sys.argv[1], int(sys.argv[2])
t0 = time.time()
db = sqlite3.connect(work, timeout=60)
db.execute('pragma journal_mode=wal')
db.executescript(
    """create table if not exists insolvency(company_number text primary key, status int, body text, fetched_at text);
create table if not exists filings(company_number text primary key, status int, body text, fetched_at text);"""
)


def ever_in_scope(inc, dis, body=None):
    return any(in_scope(o, inc, dis, qualifying_start(body), solvent_start(body)) for o in OBS_DATES)


todo = db.execute(
    """select s.company_number, s.keep_if_not_insolvent, i.status, i.body, s.incorporated, s.dissolved, s.sic_codes from sample s left join insolvency i using(company_number)
  left join filings f using(company_number) where i.status is null or i.status=-1 or f.status=-1
  or (f.status is null and i.status in (200,404) and (s.keep_if_not_insolvent=1 or i.body like '%"cases"%')) order by s.run_order"""
).fetchall()
# Companies that were never in scope on any date, and excluded sectors, need no requests or no filing list
never = [r for r in todo if not ever_in_scope(r[4], r[5])]
todo = [r for r in todo if ever_in_scope(r[4], r[5])]
now = lambda: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def filings(cn):
    items, st = [], 0
    while True:
        s, j = ch.fetch(
            f'{ch.API}/company/{cn}/filing-history?category=accounts&items_per_page=100&start_index={st}', ch.MAIN
        )
        if s != 200:
            return (s, None) if not items else (-1, None)
        items += [
            {
                'date': i['date'],
                'description': i.get('description'),
                'made_up': (i.get('description_values') or {}).get('made_up_date') or i.get('action_date'),
                'paper': i.get('paper_filed'),
                'doc': (i.get('links') or {}).get('document_metadata'),
            }
            for i in j.get('items', [])
        ]
        st += 100
        if st >= j.get('total_count', 0) or not j.get('items'):
            return 200, json.dumps(items)


def one(r):
    cn, keep, s, body, inc, dis, sic = r
    if time.time() - t0 > secs:
        return None
    ins = None
    if s not in (200, 404):
        s, j = ch.fetch(f'{ch.API}/company/{cn}/insolvency', ch.MAIN)
        body = json.dumps(j) if s == 200 else None
        ins = (cn, s, body, now())
    if s == -1:
        return ins, None
    if (keep or qualifying_start(body)) and ever_in_scope(inc, dis, body) and not finance_or_dormant_sic(sic):
        fs, fb = filings(cn)
        return ins, (cn, fs, fb, now())
    return ins, None


n = 0
with ThreadPoolExecutor(12) as p:
    for a in range(0, len(todo), 240):
        if time.time() - t0 > secs:
            break
        for x in list(
            p.map(one, todo[a : a + 240])
        ):  # collect first, so the store is not locked while waiting on the network
            if not x:
                continue
            if x[0]:
                db.execute('insert or replace into insolvency values(?,?,?,?)', x[0])
                n += 1
            if x[1]:
                db.execute('insert or replace into filings values(?,?,?,?)', x[1])
        db.commit()
q = lambda s: db.execute(s).fetchone()[0]
print(
    now(),
    'looked up now',
    n,
    '| still to do at start',
    len(todo),
    '| never in scope',
    len(never),
    '| insolvency',
    q('select count(*) from insolvency where status<>-1'),
    'of',
    q('select count(*) from sample'),
    '| filing lists',
    q('select count(*) from filings where status<>-1'),
    '| errors',
    q('select (select count(*) from insolvency where status=-1)+(select count(*) from filings where status=-1)'),
    flush=True,
)
