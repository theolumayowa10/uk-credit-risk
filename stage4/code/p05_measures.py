"""Recalculate every measure in SQL from the exported CSV files, compare with the locked Stage 3 results,
and write DAX queries with the expected answers. Usage: p05_measures.py <data_dir> <stage3 test_result.json> <out_dir>
"""

import sys, json, os, duckdb
from model_def import M

data, res, out = sys.argv[1:]
os.makedirs(out, exist_ok=True)
R = json.load(open(res))
H = R['headline']
c = duckdb.connect()
for f in os.listdir(data):
    if f.endswith('.csv'):
        c.execute(
            f"create table {f[:-4]} as select * from read_csv('{data}/{f}', header=true"
            + (", types={'held': 'VARCHAR'})" if f == 'success_test.csv' else ')')
        )
rate0 = c.execute('select portfolio_failure_rate from portfolio_base').fetchone()[0]
FT = c.execute('select sum(companies_represented*failed) from fact_scored_company').fetchone()[0]


def fixed_figures():
    t = {o: v for o, *v in c.execute('select test_order, estimate, low, high from success_test').fetchall()}
    g = dict(c.execute('select model, share_of_failures from gains_curve where share_of_companies=0.1').fetchall())
    return {
        'Tested AUC': t[1][0],
        'Tested AUC Gain': t[2][0],
        'Tested Saving': t[5][0],
        'Tested Saving Low': t[5][1],
        'Tested Saving High': t[5][2],
        'Model Share at 10%': g['Chosen model'],
        'Benchmark Share at 10%': g['No-accounts benchmark'],
        'Share Scored': coverage('Scored')['Coverage Share'],
    }


def measures(where='true', loss=0.9, margin=0.0286, tested=None):
    cut = margin / (margin + loss)
    t = cut if tested is None else tested
    cost = lambda r, k: f'100000*sum(w*case when {r}>{k} then (1-failed)*{margin} else failed*{loss} end)/sum(w)'
    q = f"""select sum(w), count(*), sum(failed), sum(w*failed), sum(w*predicted_risk)/sum(w), sum(w*failed)/sum(w), sum(w*failed) filter (risk_band=1)/nullif(sum(w*failed),0),
      coalesce(sum(w) filter (predicted_risk>{cut}),0)/sum(w), coalesce(sum(w*failed) filter (predicted_risk>{cut}),0)/nullif(sum(w*failed),0), sum(w*(1-failed)) filter (predicted_risk>{cut})/nullif(sum(w*failed) filter (predicted_risk>{cut}),0),
      {cost('predicted_risk', cut)}, {cost('benchmark_risk', cut)}, {cost('predicted_risk', t)}, {cost('benchmark_risk', t)} from (select *, companies_represented w from fact_scored_company) where {where}"""
    v = c.execute(q).fetchone()
    m = dict(
        zip(
            [
                'Companies',
                'Sampled Companies',
                'Sampled Failures',
                'Failures',
                'Predicted Failure Rate',
                'Observed Failure Rate',
                'Share of Failures in Riskiest 10%',
                'Share Declined',
                'Share of Failures Avoided',
                'Good Borrowers Declined per Failure Avoided',
                'Cost with Model',
                'Cost with Benchmark',
                'Cost at Tested Cut-off',
                'Benchmark Cost at Tested Cut-off',
            ],
            v,
        )
    )
    m |= {
        'Portfolio Failure Rate': rate0,
        'Portfolio Line': rate0,
        'Risk vs Portfolio': m['Observed Failure Rate'] / rate0,
        'Observed over Predicted': m['Observed Failure Rate'] / m['Predicted Failure Rate'],
        'Loss Used': loss,
        'Margin Used': margin,
        'Cut-off Used': cut,
        'Break-even Ratio': loss / margin,
        'Cost of Lending to All': 100000 * m['Observed Failure Rate'] * loss,
    }
    a = m['Cost of Lending to All']
    m |= {
        'Saving per £100k': a - m['Cost with Model'],
        'Saving vs Benchmark per £100k': m['Cost with Benchmark'] - m['Cost with Model'],
        'Saving at Tested Cut-off': a - m['Cost at Tested Cut-off'],
        'Benchmark Saving at Tested Cut-off': a - m['Benchmark Cost at Tested Cut-off'],
        'Share of All Failures': m['Failures'] / FT,
    } | fixed_figures()
    return m


def coverage(status=None):
    w = f"where status_name='{status}'" if status else ''
    a, f = c.execute(f'select sum(companies_represented), sum(failures_represented) from coverage {w}').fetchone()
    t = c.execute('select sum(companies_represented) from coverage').fetchone()[0]
    return {'Coverage Companies': a, 'Coverage Share': a / t, 'Coverage Failure Rate': f / a}


def trend(quarter=None, where='true'):
    q = f'quarter_order={quarter}' if quarter else 'true'
    f, n, k = c.execute(
        f'select sum(failures_represented), sum(companies_represented), sum(failures_sampled) from failure_trend where {q} and {where}'
    ).fetchone()
    return {
        'Quarterly Failure Rate': f / n if n else None,
        'Quarterly Portfolio Rate': c.execute(
            f'select max(portfolio_rate) from failure_trend where {q} and {where}'
        ).fetchone()[0],
        'Quarterly Sampled Failures': k,
    }


if __name__ == '__main__':
    rows = []

    def check(name, got, want, tol=1e-6):
        rows.append((name, got, want, abs(got - want) <= tol * max(1, abs(want))))

    b = measures() | coverage() | trend()
    assert set(b) == set(M), set(b) ^ set(M)
    for m, k in {
        'Observed over Predicted': 'observed_over_predicted',
        'Share of Failures in Riskiest 10%': 'failures_in_riskiest_10pct',
        'Share Declined': 'share_declined',
        'Share of Failures Avoided': 'share_of_failures_declined',
        'Cost with Model': 'cost_model',
        'Cost with Benchmark': 'cost_benchmark',
        'Cost of Lending to All': 'cost_lend_to_all',
        'Saving per £100k': 'saving_vs_lend_to_all',
        'Saving vs Benchmark per £100k': 'saving_vs_benchmark',
    }.items():
        check(m, b[m], H[k][0])
    check(
        'Good Borrowers Declined per Failure Avoided',
        b['Good Borrowers Declined per Failure Avoided'],
        1 / H['failure_rate_among_declined'][0] - 1,
    )
    check('Tested Saving', b['Tested Saving'], b['Saving per £100k'])
    check('Model Share at 10%', b['Model Share at 10%'], b['Share of Failures in Riskiest 10%'], 0.01)
    check('Sampled Companies', b['Sampled Companies'], R['rows'])
    check('Sampled Failures', b['Sampled Failures'], R['failures'])
    for g in R['cost_grid']:
        m = measures(loss=g['loss'], margin=g['margin'])
        n = f"loss {g['loss']:.0%}, margin {g['margin']:.2%}: "
        check(n + 'Saving per £100k', m['Saving per £100k'], g['saving_vs_lend_to_all'])
        check(n + 'Share Declined', m['Share Declined'], g['share_declined'])
        check(n + 'Saving vs Benchmark', m['Saving vs Benchmark per £100k'], g['saving_vs_benchmark'])
    for s in R['by_sector']:
        m = measures(f"sector_code='{s['part']}'")
        check(f"sector {s['part']}: Observed Failure Rate", m['Observed Failure Rate'], s['observed_pct'] / 100)
        check(f"sector {s['part']}: Predicted Failure Rate", m['Predicted Failure Rate'], s['predicted_pct'] / 100)
    for code, o, p in c.execute('select segment_code, observed_rate, predicted_rate from segment_result').fetchall():
        m = measures(f"segment_code='{code}'")
        check(f'segment {code}: Observed Failure Rate', m['Observed Failure Rate'], o)
        check(f'segment {code}: Predicted Failure Rate', m['Predicted Failure Rate'], p)
    check(
        'last four quarters: failures',
        sum(trend(i)['Quarterly Sampled Failures'] for i in range(13, 17)),
        R['failures'],
    )
    check('last four quarters: rate', sum(trend(i)['Quarterly Failure Rate'] for i in range(13, 17)), rate0)
    bad = [r for r in rows if not r[3]]
    with open(out + '/measure_check.csv', 'w') as f:
        f.write(
            'check,sql_from_csv,stage3_result,match\n'
            + ''.join(f'"{n}",{g:.8f},{w:.8f},{"yes" if ok else "NO"}\n' for n, g, w, ok in rows)
        )
    # DAX queries that return PASS or FAIL inside Power BI
    f = lambda v: repr(float(v))
    row = (
        lambda label, m, v, filt='': f'    ROW ( "Test", "{label}", "Power BI", '
        + (f'CALCULATE ( [{m}], {filt} )' if filt else f'[{m}]')
        + f', "Expected", {f(v)} )'
    )
    T = [row(m, m, v) for m, v in b.items()]
    grid = lambda l, g: f"'Loss Assumption'[Loss if Failed] = {l}, 'Margin Assumption'[Lending Margin] = {g}"
    T += [
        row(f'{m}, loss 60%, margin 1.5%', m, measures(loss=0.6, margin=0.015)[m], grid(0.6, 0.015))
        for m in ('Cut-off Used', 'Share Declined', 'Saving per £100k', 'Saving vs Benchmark per £100k')
    ]
    T += [
        row(f'{m}, hospitality', m, measures("sector_code='I'")[m], "Sector[Sector Code] = \"I\"")
        for m in (
            'Companies',
            'Share of All Failures',
            'Predicted Failure Rate',
            'Observed Failure Rate',
            'Risk vs Portfolio',
            'Portfolio Failure Rate',
            'Saving per £100k',
        )
    ]
    T += [
        row(
            'Saving at Tested Cut-off, 1%',
            'Saving at Tested Cut-off',
            measures(tested=0.01)['Saving at Tested Cut-off'],
            "'Tested Cut-off'[Tested Cut-off Value] = 0.01",
        )
    ]
    assert c.execute('select count(*) from scenario_cutoff where cutoff=0.01').fetchone()[0] == 1
    T += [
        row(
            f'{m}, hospitality, quarter 16',
            m,
            trend(16, "sector_code='I'")[m],
            "Sector[Sector Code] = \"I\", 'Failure Trend'[Quarter Order] = 16",
        )
        for m in trend()
    ]
    body = ',\n'.join(T)
    open(out + '/measure_tests.dax', 'w').write(
        f"""// Paste into DAX query view in Power BI Desktop and press Run. Every row should say PASS.
// Expected values come from p05_measures.py, not from Power BI.
EVALUATE
VAR _tests =
  UNION (
{body}
  )
RETURN
  ADDCOLUMNS (
    _tests,
    "Result", IF ( ABS ( [Power BI] - [Expected] ) <= 0.000001 * MAX ( 1, ABS ( [Expected] ) ), "PASS", "FAIL" )
  )
ORDER BY [Result], [Test]
"""
    )
    print(f'{len(rows)} comparisons, {len(bad)} mismatches; {len(T)} DAX tests written; {len(M)} measures covered')
    print(bad)
    print({k: round(v, 4) for k, v in b.items()})
    print('hospitality', measures("sector_code='I'")['Risk vs Portfolio'])
    print(coverage('Scored'))
    sys.exit(bool(bad))
