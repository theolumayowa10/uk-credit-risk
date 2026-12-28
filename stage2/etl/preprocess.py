"""Medians and 1st/99th percentile caps, learned from training rows only."""

NUMERIC = [
    'wc_to_ta',
    'cash_to_ta',
    'tl_to_ta',
    'log_total_assets',
    'log_employees',
    'log_age',
    'change_na_to_ta',
    'months_since_balance_sheet',
]


def fit(con, table='fact_company_date', split='train'):
    return {
        c: con.execute(
            f"select quantile_cont({c},.01), median({c}), quantile_cont({c},.99) from {table} join dim_observation_date using(obs_key) "
            f"where split=? and is_scored",
            [split],
        ).fetchall()[0]
        for c in NUMERIC
    }
