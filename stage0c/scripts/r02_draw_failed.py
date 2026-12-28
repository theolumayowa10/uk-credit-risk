"""Check randomly ordered dissolved companies for an insolvent case. Resumable, append-only log.
Usage: t02_draw_failed.py <frame.csv> <log.csv> <seconds> <target_eligible> <first_order> <earliest_ref_date>"""

import sys, csv, random, time, os, threading, datetime as D
from concurrent.futures import ThreadPoolExecutor as T

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import ch

frame, log, secs, target = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
FIRST, LO = int(sys.argv[5]), sys.argv[6]
Q = {
    'compulsory-liquidation',
    'creditors-voluntary-liquidation',
    'in-administration',
    'administration-order',
    'corporate-voluntary-arrangement',
    'administrative-receiver',
    'receivership',
}
S = {
    'wound-up-on',
    'ordered-to-wind-up-on',
    'administration-started-on',
    'voluntary-arrangement-started-on',
    'instrumented-on',
}
ids = sorted(r['company_number'] for r in csv.DictReader(open(frame)) if r['status'] == 'dissolved')
random.Random(20261226).shuffle(ids)
H = [
    'order',
    'company_number',
    'result',
    'case_types',
    'ref_date',
    'petition_date',
    'acc_date',
    'acc_made_up',
    'acc_desc',
    'acc_paper',
    'doc_meta',
    'n_dormant_24m',
]
done = set()
if os.path.exists(log):
    done = {int(r['order']) for r in csv.DictReader(open(log))}
new = not os.path.exists(log)
f = open(log, 'a', newline='')
w = csv.DictWriter(f, H)
if new:
    w.writeheader()


def latest(cn, ref):
    """latest non-dormant accounts filed in the 24 months before ref"""
    r = D.date.fromisoformat(ref)
    lo = (r - D.timedelta(730)).isoformat()
    best = None
    dorm = 0
    st = 0
    while True:
        s, j = ch.get(f'{ch.A}/company/{cn}/filing-history?category=accounts&items_per_page=100&start_index={st}')
        if s == 404:
            return 'no_history', None, 0
        if s != 200:
            return 'error', None, 0
        for i in j.get('items', []):
            d = i.get('description') or ''
            if not d.startswith(('accounts-with', 'accounts-amended-with')) or not lo <= i['date'] < ref:
                continue
            if 'dormant' in d:
                dorm += 1
                continue
            if best is None or i['date'] > best['date']:
                best = i
        st += 100
        if st >= j.get('total_count', 0) or not j.get('items'):
            break
    return ('eligible' if best else 'no_eligible_accounts'), best, dorm


def acc(b):
    return (
        dict(
            acc_date=b['date'],
            acc_made_up=(b.get('description_values') or {}).get('made_up_date') or b.get('action_date'),
            acc_desc=b['description'],
            acc_paper=b.get('paper_filed', ''),
            doc_meta=(b.get('links') or {}).get('document_metadata', ''),
        )
        if b
        else {}
    )


def one(k):
    cn = ids[k]
    s, j = ch.get(f'{ch.A}/company/{cn}/insolvency')
    r = dict(order=k, company_number=cn)
    if s == 404:
        return {**r, 'result': 'no_insolvency'}
    if s != 200:
        return {**r, 'result': 'error'}
    cs = j.get('cases', [])
    r['case_types'] = '|'.join(sorted({c['type'] for c in cs}))
    q = [c for c in cs if c['type'] in Q]
    if not q:
        return {**r, 'result': 'not_insolvent_case'}
    dt = [d['date'] for c in q for d in c.get('dates', []) if d['type'] in S]
    r['petition_date'] = min(
        [d['date'] for c in q for d in c.get('dates', []) if d['type'] == 'petitioned-on'], default=''
    )
    if not dt:
        return {**r, 'result': 'insolvent_no_start_date'}
    r['ref_date'] = min(dt)
    if r['ref_date'] < LO:
        return {**r, 'result': 'starts_before_window'}
    e, b, n = latest(cn, r['ref_date'])
    return {**r, 'result': e, 'n_dormant_24m': n, **acc(b)}


if __name__ == '__main__':
    t = time.time()
    k = FIRST
    el = sum(r['result'] == 'eligible' for r in csv.DictReader(open(log)))
    cnt = 0
    B = 60
    with T(12) as p:
        while time.time() - t < secs and el < target:
            todo = []
            while len(todo) < B:
                if k not in done:
                    todo.append(k)
                k += 1
            for r in p.map(one, todo):
                w.writerow(r)
                cnt += 1
                el += r['result'] == 'eligible'
            f.flush()
    f.close()
    import collections

    c = collections.Counter(r['result'] for r in csv.DictReader(open(log)))
    print(cnt, dict(c))
