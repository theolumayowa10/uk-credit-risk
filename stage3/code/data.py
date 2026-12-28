"""Load scored rows and turn them into model inputs. Capping and filling follow PREREGISTRATION.md section 6."""
import duckdb, numpy as np, pandas as pd
NUM = ['wc_to_ta', 'cash_to_ta', 'tl_to_ta', 'log_total_assets', 'log_employees', 'log_age', 'change_na_to_ta', 'months_since_balance_sheet']
FLAGS = {'missing_total_assets': 'log_total_assets', 'missing_ratios': 'wc_to_ta', 'missing_cash': 'cash_to_ta', 'missing_employees': 'log_employees', 'missing_change': 'change_na_to_ta'}
YESNO = ['negative_net_assets', 'filed_late_9m']
SECTORS = list('ABCDEFGHIJLMNOPQRSTU')          # 'Not stated' is the comparison group; finance is out of scope
BENCHMARK = ['log_age'] + [f'sector_{s}' for s in SECTORS] + ['band_micro', 'band_larger']
ALL = NUM + list(FLAGS) + YESNO + [f'sector_{s}' for s in SECTORS] + ['band_micro', 'band_larger']

def rows(db, split):
    """Scored rows for one split. Outcomes are attached for train and validation only; the main database holds no test outcomes."""
    c = duckdb.connect(db, read_only=True)
    f = c.execute("""select f.*, a.accounts_band, o.observation_date::varchar obs, o.split from fact_company_date f join dim_observation_date o using(obs_key)
        join dim_accounts_type a using(accounts_type) where is_scored and o.split=? order by company_key, obs_key""", [split]).df()
    if split == 'test': return f
    y = c.execute('select * from fact_outcome').df(); return f.merge(y, on=['company_key', 'obs_key'], validate='one_to_one')
def stored_caps(db):
    return {r[0]: r[1:] for r in duckdb.connect(db, read_only=True).execute('select feature, cap_low_p01, median, cap_high_p99 from preprocessing_from_training').fetchall()}
def caps_from(f): return {c: tuple(f[c].quantile([.01, .5, .99])) for c in NUM}
def matrix(f, caps):
    X = pd.DataFrame(index=f.index)
    for c in NUM: lo, med, hi = caps[c]; X[c] = f[c].clip(lo, hi).fillna(med)
    for k, c in FLAGS.items(): X[k] = f[c].isna().astype(float)
    for c in YESNO: X[c] = f[c].astype(float)
    for s in SECTORS: X[f'sector_{s}'] = (f.sector_code == s).astype(float)
    X['band_micro'] = (f.accounts_band == 'micro').astype(float); X['band_larger'] = f.accounts_band.isin(['larger']).astype(float)
    return X[ALL]
