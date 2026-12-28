"""Fetch the tagged accounts each scored row needs. Resumable; can run beside s03.
Usage: s04_fetch_accounts.py <work.db> <docs_dir> <seconds>"""

import sys, json, sqlite3, time, os, gzip, hashlib
from concurrent.futures import ThreadPoolExecutor
import ch
from rules import *

work, docs, secs = sys.argv[1], sys.argv[2], int(sys.argv[3])
t0 = time.time()
os.makedirs(docs, exist_ok=True)
db = sqlite3.connect(work, timeout=60)
db.execute(
    'create table if not exists document(doc_id text primary key, company_number text, status text, format text, bytes int, sha256 text, fetched_at text)'
)
have = {r[0] for r in db.execute("select doc_id from document where status not like 'error%'")}
need = {}
for cn, inc, dis, sic, ins, fil in db.execute(
    """select s.company_number, incorporated, dissolved, sic_codes, i.body, f.body from sample s
      join insolvency i using(company_number) join filings f using(company_number) where i.status<>-1 and f.status=200"""
):
    if finance_or_dormant_sic(sic):
        continue
    q, m, items = qualifying_start(ins), solvent_start(ins), json.loads(fil)
    for obs in OBS_DATES:
        if not in_scope(obs, inc, dis, q, m):
            continue
        a = latest_accounts(items, obs)
        if a and not is_dormant(a['description']) and a['doc']:
            need[a['doc'].rsplit('/', 1)[1]] = (cn, a['doc'])
todo = [(d, *v) for d, v in need.items() if d not in have]
now = lambda: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def one(x):
    d, cn, url = x
    if time.time() - t0 > secs:
        return None
    for k in (
        'application/xhtml+xml',
        'application/xml',
    ):  # ask for the tagged version directly, then the older tagged format
        s, b = ch.fetch(url + '/content', ch.DOC, {'Accept': k}, raw=True)
        if s != 406:
            break
    if s in (404, 406):
        return d, cn, 'no_tagged_version', None, None, None, now()
    if s != 200:
        return d, cn, 'error_content', k, None, None, now()
    with open(f'{docs}/{d}.gz', 'wb') as f:
        f.write(gzip.compress(b, 6))
    return d, cn, 'tagged', k, len(b), hashlib.sha256(b).hexdigest(), now()


n = 0
with ThreadPoolExecutor(12) as p:
    for a in range(0, len(todo), 120):
        if time.time() - t0 > secs:
            break
        r = [x for x in p.map(one, todo[a : a + 120]) if x]
        n += len(r)
        db.executemany('insert or replace into document values(?,?,?,?,?,?,?)', r)
        db.commit()
print(
    now(),
    'fetched now',
    n,
    '| needed so far',
    len(need),
    '| held',
    db.execute("select status,count(*) from document group by 1").fetchall(),
    flush=True,
)
