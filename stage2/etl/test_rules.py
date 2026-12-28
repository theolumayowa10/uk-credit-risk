"""Known-answer tests for the pre-registered definitions. Run: python3 test_rules.py"""

import json
from rules import *
from balance import tidy
from xbrl import read

C = lambda *cs: json.dumps({'cases': [{'type': t, 'dates': [{'type': a, 'date': b} for a, b in d]} for t, d in cs]})
cvl = C(('creditors-voluntary-liquidation', [('wound-up-on', '2024-03-01')]))
assert qualifying_start(cvl) == '2024-03-01' == liquidation_start(cvl)
# petition date is not a start; the order date is
assert (
    qualifying_start(
        C(('compulsory-liquidation', [('petitioned-on', '2023-01-01'), ('ordered-to-wind-up-on', '2023-02-01')]))
    )
    == '2023-02-01'
)
assert undated_qualifying(C(('compulsory-liquidation', [('petitioned-on', '2023-01-01')])))
# solvent liquidation and a receiver-manager alone are not failure
mvl = C(('members-voluntary-liquidation', [('declaration-solvent-on', '2024-01-01'), ('wound-up-on', '2024-01-05')]))
assert qualifying_start(mvl) is None and solvent_start(mvl) == '2024-01-01'
assert qualifying_start(C(('receiver-manager', [('instrumented-on', '2024-01-01')]))) is None
# earliest of several cases
assert (
    qualifying_start(
        C(
            ('creditors-voluntary-liquidation', [('wound-up-on', '2025-01-01')]),
            ('in-administration', [('administration-started-on', '2024-06-01')]),
        )
    )
    == '2024-06-01'
)
# window edges: the observation date itself is excluded, the same day a year later is included
o = '2023-12-01'
assert [outcome(d, o) for d in ('2023-12-01', '2023-12-02', '2024-12-01', '2024-12-02', None)] == [0, 1, 1, 0, 0]
assert in_scope(o, '2023-12-01', None, None, None) and not in_scope(o, '2023-12-02', None, None, None)
assert not in_scope(o, '2010-01-01', o, None, None) and in_scope(o, '2010-01-01', '2023-12-02', None, None)
assert not in_scope(o, '2010-01-01', None, o, None) and not in_scope(o, '2010-01-01', None, None, o)
F = lambda d, k='accounts-with-accounts-type-micro-entity', m=None: {'date': d, 'description': k, 'made_up': m}
assert latest_accounts([F('2023-12-01'), F('2023-11-30'), F('2022-11-30')], o)['date'] == '2023-11-30'
assert (
    latest_accounts([F('2021-11-30')], o) is None
    and latest_accounts([F('2023-05-01', 'change-account-reference-date-company-current-extended')], o) is None
)
assert (
    finance_or_dormant_sic('64209|70100')
    and finance_or_dormant_sic('99999')
    and not finance_or_dormant_sic('99999|56101')
    and not finance_or_dormant_sic('')
)
# balance sheet: a shortfall tagged as positive is corrected
t = tidy({'current_assets': 100, 'creditors_1y': 300, 'net_current_assets': 200, 'fixed_assets': 50, 'net_assets': 150})
assert (t['working_capital'], t['net_assets'], t['total_assets']) == (-200, -150, 150), t
t = tidy({'current_assets': 100, 'creditors_1y': -40, 'net_current_assets': 60, 'net_assets': 60})
assert t['working_capital'] == 60 and not t['flags'], t
# reader: prior-year restatements ignored, maturity labels understood
X = b'''<xbrli:context id="a"><xbrli:period><xbrli:instant>2023-03-31</xbrli:instant></xbrli:period></xbrli:context>
<xbrli:context id="p"><xbrli:period><xbrli:instant>2022-03-31</xbrli:instant></xbrli:period></xbrli:context>
<xbrli:context id="w"><xbrli:scenario><xbrldi:explicitMember dimension="x">c:WithinOneYear</xbrldi:explicitMember></xbrli:scenario><xbrli:period><xbrli:instant>2023-03-31</xbrli:instant></xbrli:period></xbrli:context>
<ix:nonFraction name="c:CurrentAssets" contextRef="a" scale="3">1,2</ix:nonFraction><ix:nonFraction name="c:CurrentAssets" contextRef="p">7</ix:nonFraction>
<ix:nonFraction name="c:Creditors" contextRef="w">(5)</ix:nonFraction><ix:nonFraction name="c:Equity" contextRef="a" sign="-">9</ix:nonFraction>'''
r = read(X)
assert (
    r['bs_date'],
    r['prev_date'],
    r['current_assets'],
    r['prev_current_assets'],
    r['creditors_1y'],
    r['equity'],
) == ('2023-03-31', '2022-03-31', 12000, 7, -5, -9), r
print('all definition tests passed')
