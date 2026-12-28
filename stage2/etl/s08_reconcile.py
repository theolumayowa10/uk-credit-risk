"""Compare the failures this sample represents with official insolvency counts, and explain the difference.
Windows ending 1 December 2025 or earlier only, so no test-year outcome is used. Usage: s08_reconcile.py <work.db>"""

import sys, sqlite3, collections
from rules import *

d = sqlite3.connect(sys.argv[1])
d.row_factory = sqlite3.Row
fr = {r['sampling_group']: r['n_frame'] / r['n_draw'] for r in d.execute('select * from frame')}
got = collections.defaultdict(float)
n = collections.Counter()
for r in d.execute('select s.*, i.body from sample s join insolvency i using(company_number) where i.status=200'):
    q = qualifying_start(r['body'])
    if not q:
        continue
    for o, sp in OBS_DATES.items():
        if sp == 'test' or not outcome(q, o):
            continue
        why = (
            'in scope'
            if in_scope(o, r['incorporated'], r['dissolved'], q, solvent_start(r['body']))
            else (
                'incorporated after the observation date'
                if r['incorporated'] > o
                else 'solvent liquidation came first' if solvent_start(r['body']) else 'other'
            )
        )
        got[o, why] += fr[r['sampling_group']]
        got[o, 'all first qualifying insolvencies'] += fr[r['sampling_group']]
        n[o, why] += 1
for k, v in sorted(got.items()):
    print(*k, round(v), 'from', n[k] or '', 'sampled')
