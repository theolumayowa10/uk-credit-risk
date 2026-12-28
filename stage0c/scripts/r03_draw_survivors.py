"""One eligible Active company per failed company's reference date (slot). Resumable.
Usage: t03_draw_survivors.py <snap.duckdb> <failed_log.csv> <log.csv> <seconds> <used_log.csv>"""

import sys, csv, random, time, os, duckdb
from concurrent.futures import ThreadPoolExecutor as T

sys.path.insert(0, __file__.rsplit('/', 1)[0])
db, flog, log, secs = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
used = {r['company_number'] for r in csv.DictReader(open(sys.argv[5]))}
A = sys.argv
sys.argv = ['x', '', '/dev/null', '0', '0']
import ch

src = open(__file__.rsplit('/', 1)[0] + '/r02_draw_failed.py').read()
ns = {'ch': ch}
exec('import datetime as D\n' + src[src.index('def latest(') : src.index('def one(')], ns)
latest, acc = ns['latest'], ns['acc']
c = duckdb.connect(db, read_only=True)
P = [
    tuple(map(str, r))
    for r in c.execute(
        """select CompanyNumber,try_strptime(IncorporationDate,'%d/%m/%Y')::date from snap where CompanyStatus='Active' and CompanyCategory in('Private Limited Company','Public Limited Company') and IncorporationDate<>'' order by 1"""
    ).fetchall()
]
P = [p for p in P if p[0] not in used]
random.Random(20261227).shuffle(P)
slots = [r for r in sorted(csv.DictReader(open(flog)), key=lambda r: int(r['order'])) if r['result'] == 'eligible'][
    :600
]
H = [
    'slot',
    'try',
    'company_number',
    'incorporated',
    'ref_date',
    'result',
    'acc_date',
    'acc_made_up',
    'acc_desc',
    'acc_paper',
    'doc_meta',
    'n_dormant_24m',
]
filled = (
    {int(r['slot']) for r in csv.DictReader(open(log)) if r['result'] == 'eligible'} if os.path.exists(log) else set()
)
new = not os.path.exists(log)
f = open(log, 'a', newline='')
w = csv.DictWriter(f, H)
if new:
    w.writeheader()
t = time.time()
STEP = 2000  # slot i owns candidates i, i+STEP, i+2*STEP ... so slots never share a company


def slot(i):
    if i in filled or time.time() - t > secs:
        return []
    out = []
    ref = slots[i]['ref_date']
    for n, (cn, inc) in enumerate(P[i::STEP]):
        if inc >= ref:
            continue
        e, b, d = latest(cn, ref)
        out.append(
            dict(
                slot=i,
                **{'try': n},
                company_number=cn,
                incorporated=inc,
                ref_date=ref,
                result=e,
                n_dormant_24m=d,
                **acc(b)
            )
        )
        if e == 'eligible':
            return out
    return out


with T(10) as p:
    for r in p.map(slot, range(len(slots))):
        w.writerows(r)
        f.flush()
f.close()
import collections

print(dict(collections.Counter(r['result'] for r in csv.DictReader(open(log)))), 'slots', len(slots))
