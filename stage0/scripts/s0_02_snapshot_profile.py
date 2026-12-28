"""Stage 0: profile the Companies House company snapshot. Usage: python -I s0_02_snapshot_profile.py <snapshot.csv> <out.json> <out.duckdb>"""

import sys, json, duckdb

src, out, db = sys.argv[1:4]
c = duckdb.connect(db)
c.execute(
    f"""create or replace table snap as select * from read_csv('{src}', header=true, all_varchar=true, normalize_names=false, quote='"', escape='"', null_padding=true, strict_mode=false, parallel=false)"""
)
cols = [r[0] for r in c.execute("describe snap").fetchall()]
for x in cols:
    if x != x.strip():
        c.execute(f'alter table snap rename column "{x}" to "{x.strip()}"')
q = lambda s: [list(map(str, r)) for r in c.execute(s).fetchall()]
r = {
    "columns": [x.strip() for x in cols],
    "rows": q("select count(*),count(distinct CompanyNumber) from snap"),
    "status": q('select CompanyStatus,count(*) n from snap group by 1 order by n desc'),
    "dissolution_date_filled": q('select count(*) from snap where coalesce("DissolutionDate",\'\')<>\'\''),
    "company_category": q('select CompanyCategory,count(*) n from snap group by 1 order by n desc'),
    "accounts_category": q('select "Accounts.AccountCategory",count(*) n from snap group by 1 order by n desc'),
    "active_accounts_category": q(
        'select "Accounts.AccountCategory",count(*) n from snap where CompanyStatus=\'Active\' group by 1 order by n desc'
    ),
    "sic1_missing": q(
        """select count(*) filter("SICCode.SicText_1" is null or trim("SICCode.SicText_1") in ('','None Supplied')) from snap"""
    ),
    "incorporation_missing": q("select count(*) from snap where coalesce(IncorporationDate,'')=''"),
    "accounts_overdue_active": q(
        """select count(*) filter(try_strptime("Accounts.NextDueDate",'%d/%m/%Y')<date '2026-12-26'),count(*) from snap where CompanyStatus='Active'"""
    ),
    "last_made_up_range": q(
        """select min(d),max(d) from (select try_strptime("Accounts.LastMadeUpDate",'%d/%m/%Y') d from snap)"""
    ),
    "incorporation_max": q("select max(try_strptime(IncorporationDate,'%d/%m/%Y')) from snap"),
}
json.dump(r, open(out, 'w'), indent=1)
print(json.dumps(r)[:9000])
