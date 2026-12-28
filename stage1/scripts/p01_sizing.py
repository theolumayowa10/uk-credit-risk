"""Stage 1 sizing from trial logs only: when did insolvencies start, by current register status?"""

import csv, duckdb, collections, json

W = [
    ('2022-12-01', '2023-11-30'),
    ('2023-12-01', '2024-11-30'),
    ('2024-12-01', '2025-11-30'),
    ('2025-12-01', '2026-11-30'),
]
c = duckdb.connect('/tmp/s0/s0.duckdb', read_only=True)
O = {}
T = "CompanyCategory in('Private Limited Company','Public Limited Company')"
O['frame'] = dict(
    c.execute(
        f"""select case when CompanyStatus='Active' then 'active' when CompanyStatus like 'Active - Prop%' then 'strike_off_proposed' else 'insolvency_status' end s,count(*) from snap where {T} and CompanyStatus is not null group by 1"""
    ).fetchall()
)
O['insolvency_status_detail'] = c.execute(
    f"select CompanyStatus,count(*) from snap where {T} and CompanyStatus not like 'Active%' group by 1 order by 2 desc"
).fetchall()


def tab(R):
    n = len(R)
    o = {'checked': n}
    for a, b in W:
        x = [r for r in R if r['ref_date'] and a <= r['ref_date'] <= b]
        o[a] = {'insolvent': len(x), 'with_accounts': sum(r['result'] == 'eligible' for r in x)}
    o['solvent_only'] = sum(r['result'] == 'not_insolvent_case' for r in R)
    return o


rd = lambda p: list(csv.DictReader(open(p)))
O['on_register_insolvent'] = tab(rd('/tmp/tr/reg.csv'))
O['dissolved_dec25_nov26'] = tab(rd('/tmp/tr/failed.csv') + rd('/tmp/tr2/failed.csv'))
json.dump(O, open('out2/sizing.json', 'w'), indent=1, default=str)
print(json.dumps(O, default=str))
