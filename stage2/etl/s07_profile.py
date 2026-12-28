"""Figures for the Stage 2 report, from the finished database. Test-year outcomes are not opened: only the counts that the build already printed are used.
Usage: s07_profile.py <distress.duckdb> <out_dir>"""

import sys, json, duckdb

c = duckdb.connect(sys.argv[1], read_only=True)
out = sys.argv[2]
q = lambda s: [dict(zip([d[0] for d in r.description], x)) for r in [c.execute(s)] for x in r.fetchall()]
R = {
    'tables': {
        t: c.execute(f'select count(*) from {t}').fetchall()[0][0]
        for (t,) in c.execute("select table_name from information_schema.tables order by 1").fetchall()
    }
}
R['rows_by_date'] = q(
    "select observation_date::varchar d, split, count(*) in_scope_rows, count(*) filter (is_scored) scored from fact_company_date join dim_observation_date using(obs_key) group by all order by 1"
)
R['status_train_validation'] = q(
    """select status_name, count(*) as n_rows, sum(failed) failures, round(100*sum(sampling_weight)/sum(sum(sampling_weight)) over (),2) weighted_share_pct,
  round(100*sum(failed*sampling_weight)/sum(sampling_weight),3) weighted_failure_rate_pct from fact_company_date join fact_outcome using(company_key,obs_key) join dim_scoring_status using(status_code) group by 1 order by 2 desc"""
)
R['failure_rate_by_date'] = q(
    """select observation_date::varchar d, split, count(*) as n_rows, sum(failed) failures, round(sum(sampling_weight)) companies_represented, round(sum(failed*sampling_weight)) failures_represented,
  round(100*sum(failed*sampling_weight)/sum(sampling_weight),3) weighted_failure_rate_pct, sum(struck_off_no_insolvency) struck_off, round(100*sum(struck_off_no_insolvency*sampling_weight)/sum(sampling_weight),2) weighted_strike_off_pct
  from fact_outcome join dim_observation_date using(obs_key) group by all order by 1"""
)
R['scored_failure_rate_by_date'] = q(
    """select observation_date::varchar d, count(*) as n_rows, sum(failed) failures, round(100*sum(failed*sampling_weight)/sum(sampling_weight),3) weighted_failure_rate_pct, max(sampling_weight) max_weight,
  round(sum(sampling_weight) filter (failed=1)) weighted_failures, round(pow(sum(failed*sampling_weight),2)/sum(failed*sampling_weight*sampling_weight)) effective_failures
  from fact_outcome join fact_company_date using(company_key,obs_key) join dim_observation_date using(obs_key) where is_scored group by all order by 1"""
)
R['failures_by_group'] = q(
    "select sampling_group, count(*) as n_rows, sum(failed) failures, sum(failed) filter (is_scored) scored_failures, max(sampling_weight) weight from fact_outcome join fact_company_date using(company_key,obs_key) group by 1 order by 1"
)
R['unscored_by_sector_train_validation'] = q(
    """select sector_name, count(*) as n_rows, sum(failed) failures, round(100*sum(failed*sampling_weight)/sum(sampling_weight),3) weighted_failure_rate_pct
  from fact_company_date join fact_outcome using(company_key,obs_key) join dim_sector using(sector_code) where not is_scored and status_code<>'excluded_sector' group by 1 order by 2 desc"""
)
R['caps_and_medians'] = q('from preprocessing_from_training')
json.dump(R, open(f'{out}/stage2_profile.json', 'w'), indent=1, default=str)
for k, v in R.items():
    print('\n##', k)
    if isinstance(v, list):
        [print(' ', *x.values(), sep=' | ') for x in v]
    else:
        print(v)
