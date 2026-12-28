"""Secondary check (no pass mark): insolvent ltd/plc companies still on the register. Usage: t06_registered_insolvent.py <snap.duckdb> <log.csv> <seconds>"""

import sys, csv, random, duckdb, collections

a = sys.argv[:]
d = a[0].rsplit('/', 1)[0]
ids = [
    r[0]
    for r in duckdb.connect(a[1], read_only=True)
    .execute(
        """select CompanyNumber from snap where CompanyCategory in('Private Limited Company','Public Limited Company') and CompanyStatus not in('Active','Active - Proposal to Strike off') and CompanyStatus is not null order by 1"""
    )
    .fetchall()
]
random.Random(20261226).shuffle(ids)
open('/tmp/tr/frame_reg.csv', 'w').write('company_number,status\n' + ''.join(f'{i},dissolved\n' for i in ids))
s = open(d + '/t02_draw_failed.py').read()
sys.argv = [a[0], '/tmp/tr/frame_reg.csv', a[2], a[3], '200']
exec(compile(s, d + '/t02', 'exec'))
