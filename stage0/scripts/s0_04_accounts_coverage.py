"""Stage 0: coverage of usable figures, joined to the snapshot. Usage: python -I s0_04_accounts_coverage.py <accounts.csv> <snap.duckdb> <out.json>"""

import sys, json, duckdb

acc, db, out = sys.argv[1:4]
c = duckdb.connect(db, read_only=True)
c.execute(f"create temp table a0 as select * from read_csv('{acc}',header=true,all_varchar=true)")
c.execute(
    """create temp table a as select a0.*, (lower(coalesce(dormant,'')) in ('true','1') or lower(coalesce(dormant,'')) like 'the company was dormant%') is_dormant, s."Accounts.AccountCategory" cat, s.CompanyStatus st, s.CompanyCategory cc, s."SICCode.SicText_1" sic,
 try_strptime(s."Accounts.LastMadeUpDate",'%d/%m/%Y')::date snap_md
 from (select *, row_number() over (partition by company_number,bs_date order by file desc) rn from a0) a0 left join snap s on s.CompanyNumber=a0.company_number where rn=1"""
)
R = {}
q = lambda k, s: R.__setitem__(k, [list(map(str, r)) for r in c.execute(s).fetchall()])
has = lambda x: f"count(cur_{x})"
liq = "((cur_cred_1y is not null or cur_cred_nodim is not null or cur_nca is not null) and cur_ca is not null)"
lev = "(coalesce(cur_na,cur_eq) is not null and (cur_talcl is not null or cur_ta is not null or (cur_ca is not null)))"
cols = f"""count(*) n, count(*) filter({liq}) liquidity, count(*) filter({lev}) leverage, count(*) filter({liq} and {lev}) liq_and_lev,
 count(*) filter(cur_cash is not null) cash, count(*) filter(try_cast(cur_emp as double) is not null) employees, count(*) filter(cur_turnover is not null) turnover,
 count(*) filter(coalesce(cur_pl,cur_pbt) is not null) profit, count(*) filter(cur_ebit is not null) op_profit, count(*) filter(cur_interest is not null) interest,
 count(*) filter(cur_ebit is not null and cur_interest is not null) interest_cover, count(*) filter({liq.replace('cur_','prior_')} and {liq}) liquidity_two_years"""
R['column_order'] = (
    'group,n,liquidity,leverage,both,cash,employees,turnover,profit,op_profit,interest,interest_cover,liquidity_two_years'
)
q('files_raw', "select count(*),count(distinct company_number) from a0")
q('distinct_company_balance_dates', "select count(*),count(distinct company_number) from a")
q('all', f"select 'all',{cols} from a")
q('dormant_flag', "select lower(dormant),count(*) from a group by 1 order by 2 desc")
q('non_dormant', f"select 'non-dormant',{cols} from a where not is_dormant")
q('non_dormant_by_category', f"select cat,{cols} from a where not is_dormant group by 1 order by n desc")
q('pl_not_delivered_non_dormant', "select pl_not_delivered,count(*) from a where not is_dormant group by 1")
q(
    'snapshot_match',
    "select count(*) filter(st is not null), count(*) filter(snap_md=try_cast(bs_date as date)), count(*) from a",
)
q('bs_month', "select substr(bs_date,1,7),count(*) from a group by 1 order by 2 desc limit 8")
q('schema', "select schema,count(*) from a group by 1 order by 2 desc limit 12")
q(
    'balance_check',
    """select count(*) n, count(*) filter(abs(ca-abs(cr)-n)<=2) ok from (select try_cast(cur_ca as double) ca, try_cast(cur_cred_1y as double) cr, try_cast(cur_nca as double) n from a) where ca is not null and cr is not null and n is not null""",
)
q(
    'negative_equity_non_dormant',
    "select count(*) filter(try_cast(coalesce(cur_na,cur_eq) as double)<0), count(coalesce(cur_na,cur_eq)) from a where not is_dormant",
)
# snapshot side: do failed companies have accounts at all?
S = """case when CompanyStatus='Liquidation' then 'Liquidation' when CompanyStatus='Active' then 'Active' when CompanyStatus like 'Active - Proposal%' then 'Strike-off proposed'
 when CompanyStatus ilike '%administration%' or CompanyStatus ilike '%administrative%' then 'Administration/admin receiver' else 'Other' end"""
q(
    'status_x_accounts',
    f"""select {S} s, count(*) n, count(*) filter("Accounts.AccountCategory"='NO ACCOUNTS FILED') none_filed, count(*) filter("Accounts.AccountCategory"='DORMANT') dormant,
 count(*) filter("Accounts.AccountCategory"='MICRO ENTITY') micro, count(*) filter("Accounts.AccountCategory" in('FULL','GROUP','MEDIUM','SMALL')) larger,
 count(*) filter(try_strptime("Accounts.LastMadeUpDate",'%d/%m/%Y')>=date '2024-01-01') accounts_since_2024
 from snap group by 1 order by n desc""",
)
P = """CompanyCategory in ('Private Limited Company','Public Limited Company') and CompanyStatus='Active' and "Accounts.AccountCategory" not in ('NO ACCOUNTS FILED','DORMANT','ACCOUNTS TYPE NOT AVAILABLE')"""
q(
    'active_trading_ltd_plc_with_accounts',
    f"""select count(*), count(*) filter(left("SICCode.SicText_1",2) in ('64','65','66')) finance, count(*) filter(left("SICCode.SicText_1",2)='68') real_estate, count(*) filter(coalesce("SICCode.SicText_1",'') in ('','None Supplied')) no_sic from snap where {P}""",
)
q(
    'active_trading_by_category',
    f"""select "Accounts.AccountCategory",count(*) n from snap where {P} group by 1 order by n desc""",
)
q(
    'liquidation_last_accounts_year',
    """select year(try_strptime("Accounts.LastMadeUpDate",'%d/%m/%Y')) y,count(*) from snap where CompanyStatus='Liquidation' group by 1 order by 1 desc limit 12""",
)
q(
    'malformed_rows',
    "select CompanyName,CompanyNumber from snap where CompanyStatus is null or IncorporationDate is null",
)
q(
    'net_current_assets_sign',
    """with b as (select try_cast(cur_ca as double) ca, abs(try_cast(cur_cred_1y as double)) cr, try_cast(cur_nca as double) n from a where not is_dormant)
 select count(*) comparable, count(*) filter(abs(ca-cr-n)<=2) agrees, count(*) filter(abs(ca-cr-n)>2 and abs(ca-cr+n)<=2) sign_reversed, count(*) filter(ca-cr<-2) truly_negative, count(*) filter(ca-cr<-2 and abs(ca-cr+n)<=2) negative_tagged_positive from b where ca is not null and cr is not null and n is not null""",
)
json.dump(R, open(out, 'w'), indent=1)
for k, v in R.items():
    print(k)
    [print('  ', r) for r in (v if isinstance(v, list) else [v])]
