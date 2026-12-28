"""Features fixed in PREREGISTRATION.md section 6. This function is given only what a lender could read on the day:
the filing, the figures in it, the incorporation date and the SIC code. It never receives register status, dissolution, insolvency or weights.
"""

import math
from datetime import date
from balance import tidy

SECTIONS = [
    ('A', 1, 3, 'Agriculture, forestry and fishing'),
    ('B', 5, 9, 'Mining and quarrying'),
    ('C', 10, 33, 'Manufacturing'),
    ('D', 35, 35, 'Electricity, gas and steam'),
    ('E', 36, 39, 'Water supply, sewerage and waste'),
    ('F', 41, 43, 'Construction'),
    ('G', 45, 47, 'Wholesale and retail trade'),
    ('H', 49, 53, 'Transportation and storage'),
    ('I', 55, 56, 'Accommodation and food service'),
    ('J', 58, 63, 'Information and communication'),
    ('K', 64, 66, 'Financial and insurance'),
    ('L', 68, 68, 'Real estate'),
    ('M', 69, 75, 'Professional, scientific and technical'),
    ('N', 77, 82, 'Administrative and support services'),
    ('O', 84, 84, 'Public administration'),
    ('P', 85, 85, 'Education'),
    ('Q', 86, 88, 'Health and social work'),
    ('R', 90, 93, 'Arts, entertainment and recreation'),
    ('S', 94, 96, 'Other services'),
    ('T', 97, 98, 'Households as employers'),
    ('U', 99, 99, 'Extraterritorial bodies'),
    ('?', None, None, 'Not stated or dormant code'),
]


def sic_section(sics):
    c = (sics or '').split('|')[0]
    if not c[:2].isdigit() or c == '99999':
        return '?'
    return next((s for s, a, b, _ in SECTIONS if a and a <= int(c[:2]) <= b), '?')


BANDS = {
    'micro-entity': 'micro',
    'total-exemption-full': 'small',
    'total-exemption-small': 'small',
    'small': 'small',
    'unaudited-abridged': 'small',
    'audited-abridged': 'small',
    'partial-exemption': 'small',
    'full': 'larger',
    'medium': 'larger',
    'group': 'larger',
    'audit-exemption-subsiduary': 'larger',
    'audit-exemption-subsidiary': 'larger',
    'filing-exemption-subsidiary': 'larger',
    'initial': 'small',
    'interim': 'larger',
}


def accounts_type(desc):
    return (desc or '').split('accounts-type-', 1)[1] if 'accounts-type-' in (desc or '') else 'not-stated'


def band(desc):
    return BANDS.get(accounts_type(desc), 'other')


NAMES = [
    'wc_to_ta',
    'cash_to_ta',
    'tl_to_ta',
    'negative_net_assets',
    'log_total_assets',
    'log_employees',
    'log_age',
    'change_na_to_ta',
    'months_since_balance_sheet',
    'filed_late_9m',
    'accounts_band',
    'sic_section',
]
days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days


def add_months(d, n):
    y, m = divmod(int(d[:4]) * 12 + int(d[5:7]) - 1 + n, 12)
    m += 1
    last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return f'{y}-{m:02d}-{min(int(d[8:10]), last):02d}'


def make(parsed, filing, incorporated, sics, obs):
    """Returns (features, balance sheet) or (None, balance sheet) when the pre-registered minimum figures are missing."""
    b = tidy(parsed)
    if b['current_assets'] is None or b['working_capital'] is None or b['net_assets'] is None:
        return None, b
    ta, na = b['total_assets'], b['net_assets']
    q = lambda x: x / ta if x is not None and ta > 0 else None
    p = tidy(parsed, 'prev_') if parsed.get('prev_date') else {'net_assets': None}
    bs = filing['made_up'] or parsed['bs_date']
    e = b['employees']
    return {
        'wc_to_ta': q(b['working_capital']),
        'cash_to_ta': q(b['cash']),
        'tl_to_ta': q(ta - na),
        'negative_net_assets': int(na < 0),
        'log_total_assets': math.log(ta) if ta >= 1 else None,
        'log_employees': math.log(e + 1) if e is not None and e >= 0 else None,
        'log_age': math.log(max(days(incorporated, obs), 1) / 365.25),
        'change_na_to_ta': q(na - p['net_assets']) if p['net_assets'] is not None else None,
        'months_since_balance_sheet': days(bs, obs) / 30.4375,
        'filed_late_9m': int(filing['date'] > add_months(bs, 9)),
        'accounts_band': band(filing['description']),
        'sic_section': sic_section(sics),
    }, b
