"""Independent test of the accounts reader: last year's figure in one filing should equal the current figure in the previous filing.
Usage: s09_cross_year_check.py <work.db>"""

import sys, sqlite3
from balance import tidy

d = sqlite3.connect(sys.argv[1])
d.row_factory = sqlite3.Row
by = {}
for r in d.execute("select p.*, company_number from parsed p join document using(doc_id) where parse_status='ok'"):
    by.setdefault((r['company_number'], r['bs_date']), dict(r))
for k in ('current_assets', 'working_capital', 'net_assets', 'total_assets'):
    n = same = sign = 0
    for (cn, _), r in by.items():
        p = by.get((cn, r['prev_date']))
        if not p:
            continue
        a, b = tidy(r, 'prev_')[k], tidy(p)[k]
        if a is None or b is None:
            continue
        n += 1
        same += abs(a - b) <= 2
        sign += abs(a - b) > 2 and abs(a + b) <= 2
    print(f'{k}: {n} pairs, {same/n:.1%} equal, {sign/n:.2%} equal but opposite sign')
