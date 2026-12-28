"""Fetch metadata and tagged accounts for eligible companies. Resumable. Usage: t04_fetch.py <log.csv> <dir> <seconds>"""

import sys, csv, json, os, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor as T

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import ch

log, out, secs = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(out, exist_ok=True)
t = time.time()


def one(r):
    b = f"{out}/{r['company_number']}"
    if os.path.exists(b + '.json') or time.time() - t > secs:
        return None
    if not r['doc_meta']:
        json.dump({'status': 'no_document_link'}, open(b + '.json', 'w'))
        return 'no_link'
    s, m = ch.get(r['doc_meta'])
    if s != 200:
        return f'meta_error_{s}'
    k = next((x for x in ('application/xhtml+xml', 'application/xml') if x in m.get('resources', {})), None)
    st = 'no_tagged_version'
    if k:
        st = 'content_error'
        for i in range(4):
            ch._slot()
            try:
                with urllib.request.urlopen(
                    urllib.request.Request(m['links']['document'], headers={'Accept': k}), timeout=60
                ) as q:
                    open(b + '.doc', 'wb').write(q.read())
                    st = 'tagged'
                    break
            except Exception:
                time.sleep(3 * (i + 1))
        if st == 'content_error':
            return st
    json.dump(
        {'status': st, 'format': k, 'resources': list(m.get('resources', {})), 'created_at': m.get('created_at')},
        open(b + '.json', 'w'),
    )
    return st


R = [r for r in csv.DictReader(open(log)) if r['result'] == 'eligible']
with T(6) as p:
    x = [v for v in p.map(one, R) if v]
print(
    'fetched this run',
    len(x),
    'errors',
    sum('error' in v for v in x),
    'files held',
    len([f for f in os.listdir(out) if f.endswith('.json')]),
    'of',
    len(R),
)
