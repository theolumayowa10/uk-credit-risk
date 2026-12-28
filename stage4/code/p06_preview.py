"""Approximate picture of each page: real positions, titles, Deneb specs and data, but drawn by a browser and not by Power BI.
Usage: p06_preview.py <project_dir> <data_dir> <stage3 json> <vega node_modules> <out_dir>"""

import sys, base64, json, glob, os, subprocess, html, re

root, data, res, nm, out = sys.argv[1:]
os.makedirs(out, exist_ok=True)
sys.argv = ['x', data, res, '/tmp/tests']
import p05_measures as P
from model_def import T, M

c = P.c
e = html.escape


def fmt(v, f):
    if v is None:
        return ''
    if not f or isinstance(v, str):
        return str(v)
    p = f.split(';')[0]
    neg = v < 0
    d = len(p.split('.')[1].rstrip('%"x')) if '.' in p else 0
    s = f'{abs(v)*100:.{d}f}%' if '%' in p else f'{abs(v):,.{d}f}' if ',' in p else f'{abs(v):.{d}f}'
    return ('-' if neg else '') + ('£' if '£' in p else '') + s + ('x' if '"x"' in p else '')


def F(ref):
    k = 'Measure' if 'Measure' in ref else 'Column'
    t, n = ref[k]['Expression']['SourceRef']['Entity'], ref[k]['Property']
    return k, t, n, (M[n][1] if k == 'Measure' else next(x[3] for x in T[t][3] if x[1] == n))


def fixed(t):
    csv, _, _, cols = T[t]
    return [
        dict(zip([x[1] for x in cols], r))
        for r in c.execute('select ' + ','.join(x[0] for x in cols) + f' from {csv}').fetchall()
    ]


def rows(cols):
    """Evaluate the groupings that the report uses."""
    tabs = {t for k, t, n, _ in cols if k == 'Column'}
    if tabs == {'Sector'}:
        return [
            {'Sector': s} | P.measures(f"sector_code='{k}'")
            for k, s in c.execute(
                'select sector_code, sector from dim_sector where sector_code in (select sector_code from fact_scored_company)'
            ).fetchall()
        ]
    if tabs == {'Scored Companies'}:
        return [{'Risk Band': b} | P.measures(f'risk_band={b}') for b in range(1, 11)]
    if tabs == {'Coverage'}:
        return [
            {'Scoring Status': s} | P.coverage(s)
            for s, in c.execute('select distinct status_name from coverage').fetchall()
        ]
    if tabs == {'Tested Cut-off'}:
        b = P.measures()
        return [
            b
            | {
                'Tested Cut-off Value': k,
                **{n: x for n, x in P.measures(tested=k).items() if n.endswith('at Tested Cut-off')},
            }
            for k, in c.execute('select cutoff from scenario_cutoff order by 1').fetchall()
        ]
    if tabs == {'Loss Assumption', 'Margin Assumption'}:
        return [
            {
                'Loss if Failed': l,
                'Lending Margin': g,
                'Saving per £100k': P.measures(loss=l, margin=g)['Saving per £100k'],
            }
            for l, in c.execute('select * from scenario_loss').fetchall()
            for g, in c.execute('select * from scenario_margin').fetchall()
        ]
    if tabs == {'Failure Trend', 'Sector'}:
        return [
            {'Quarter Order': q, 'Quarter Start': l, 'Sector': n} | P.trend(q, f"sector_code='{k}'")
            for q, l, k, n in c.execute(
                'select distinct quarter_order, quarter_start, sector_code, sector from failure_trend join dim_sector using(sector_code) order by 1, 3'
            ).fetchall()
        ]
    if len(tabs) == 1:
        return [r | {'Portfolio Line': P.rate0} for r in fixed(tabs.pop())]
    return [P.measures()]


def keep(o, R):
    for fl in o.get('filterConfig', {}).get('filters', []):
        q = fl['filter']['Where'][0]['Condition']['Comparison']
        R = [x for x in R if x[q['Left']['Measure']['Property']] >= int(q['Right']['Literal']['Value'][:-1])]
    return R


def boxcss(vc):
    g = lambda o, k: val(vc[o][0]['properties'][k]['solid']['color'])
    f = f"background:{g('background', 'color')};" if prop(vc, 'background', 'show') == 'true' else ''
    return f + (
        f"border:1px solid {g('border', 'color')};border-radius:{prop(vc, 'border', 'radius')[:-1]}px;"
        if prop(vc, 'border', 'show') == 'true'
        else ''
    )


def val(x):
    return x['expr']['Literal']['Value'].strip("'").replace("''", "'")


def prop(o, k, p):
    return (
        val(o[k][0]['properties'][p])
        if k in o and p in o[k][0]['properties'] and 'expr' in o[k][0]['properties'][p]
        else None
    )


order = json.load(open(root + '/Distress.Report/definition/pages/pages.json'))['pageOrder']
js = ''.join(
    '<script>' + open(f'{nm}/{p}').read().replace('</script', '<\\/script') + '</script>'
    for p in ('vega/build/vega.min.js', 'vega-lite/build/vega-lite.min.js')
)
for i, pid in enumerate(order, 1):
    H = []
    specs = []
    bg = json.load(open(f'{root}/Distress.Report/definition/pages/{pid}/page.json'))['objects']['background'][0][
        'properties'
    ]['image']['image']['url']['expr']['ResourcePackageItem']['ItemName']
    bg = (
        'data:image/png;base64,'
        + base64.b64encode(
            open(f'{root}/Distress.Report/StaticResources/RegisteredResources/{bg}', 'rb').read()
        ).decode()
    )
    for f in sorted(glob.glob(f'{root}/Distress.Report/definition/pages/{pid}/visuals/*/visual.json')):
        o = json.load(open(f))
        v = o['visual']
        p = o['position']
        vc = v['visualContainerObjects']
        ty = v['visualType']
        title, sub = prop(vc, 'title', 'text'), prop(vc, 'subTitle', 'text')
        pad = ' '.join(prop(vc, 'padding', k)[:-1] + 'px' for k in ('top', 'right', 'bottom', 'left'))
        q = v.get('query', {}).get('queryState', {})
        pr = [x for r in q.values() for x in r['projections']]
        cols = [F(x['field']) for x in pr]
        heads = [x.get('displayName', c_[2]) for x, c_ in zip(pr, cols)]
        b = (f'<h3>{e(title)}</h3>' if title else '') + (f'<h4>{e(sub)}</h4>' if sub else '')
        if ty == 'textbox':
            b += ''.join(
                f'<p style="text-align:{x.get("horizontalTextAlignment", "left")}">'
                + ''.join(
                    f'<span style="font:{r["textStyle"]["fontSize"]} {r["textStyle"]["fontFamily"]};color:{r["textStyle"]["color"]}">{e(r["value"])}</span>'
                    for r in x['textRuns']
                    if 'textStyle' in r
                )
                + '</p>'
                for x in v['objects']['general'][0]['properties']['paragraphs']
            )
        elif ty == 'slicer':
            it = v['objects']['items'][0]['properties']
            b += f'<div class=s style="background:{val(it["background"]["solid"]["color"])};color:{val(it["fontColor"]["solid"]["color"])}">All<span>⌄</span></div>'
        elif ty == 'actionButton':
            t = v['objects']['text'][1]['properties']
            fl = v['objects']['fill']
            bgc = val(fl[1]['properties']['fillColor']['solid']['color']) if len(fl) > 1 else 'transparent'
            b += f'<div class=a style="background:{bgc};border-radius:7px;color:{val(t["fontColor"]["solid"]["color"])};font-family:{val(t["fontFamily"])}">{e(val(t["text"]))}</div>'
        elif ty == 'cardVisual':
            r = rows(cols)[0]
            k = v['objects']
            col = lambda n: val(k[n][0]['properties']['fontColor']['solid']['color'])
            b += f'<div class=c><i style="color:{col("label")}">{e(heads[0])}</i><b style="color:{col("value")}">{fmt(r[cols[0][2]], cols[0][3])}</b></div>'
        else:
            u = v['objects']['vega'][0]['properties']
            sp = json.loads(val(u['jsonSpec']))
            names = {c_[2] for c_ in cols}
            used = set(re.findall(r"datum\['([^']+)'\]", json.dumps(sp, ensure_ascii=False))) | set(
                re.findall(r'"field": "([^"]+)"', json.dumps(sp, ensure_ascii=False))
            )
            made = set(re.findall(r'"as": "([^"]+)"', json.dumps(sp))) | {
                'a',
                'b',
                'Chosen model',
                'No-accounts benchmark',
            }
            assert used <= names | made, used - names - made
            specs.append(
                (
                    'v' + o['name'],
                    sp,
                    json.loads(val(u['jsonConfig'])),
                    keep(o, [{k: x for k, x in r.items() if k in names} for r in rows(cols)]),
                )
            )
            b += f'<div class=v id=v{o["name"]}></div>'
        H.append(
            f'<div class=b data-k="{ty}" style="z-index:{p["z"]};{boxcss(vc)}left:{p["x"]}px;top:{p["y"]}px;width:{p["width"]}px;height:{p["height"]}px;padding:{pad}">{b}</div>'
        )
    face = ''.join(
        f"@font-face{{font-family:'{n}';src:url(data:font/woff2;base64,{base64.b64encode(open(f'{nm}/@fontsource/open-sans/files/open-sans-latin-{k}-normal.woff2', 'rb').read()).decode()});size-adjust:95%}}"
        for n, k in (('Segoe UI', 400), ('Segoe UI Semibold', 600))
    )
    page = (
        '''<meta charset=utf-8><style>'''
        + face
        + '''*{box-sizing:border-box}body{margin:0;width:1440px;height:1024px;background:url('''
        + bg
        + ''') 0 0/100% 100%;font:9pt Segoe UI;color:#16191f;position:relative}.b{position:absolute;overflow:hidden;display:flex;flex-direction:column}p{margin:0;line-height:1.35}h3{font:12pt Segoe UI Semibold;margin:0 0 10px}.v{flex:1;min-height:0;width:100%}
.c{flex:1;display:flex;flex-direction:column;justify-content:center}.c b{display:block;font:22pt/1.25 Segoe UI Semibold}.c i{font-style:normal;font-size:10pt}.l{margin-bottom:5px;color:#868c98}.s{border:1px solid #8f8f98;margin:6px 0;padding:6px 14px;border-radius:9px;font-size:10pt;display:flex;justify-content:space-between}.a{flex:1;display:flex;align-items:center;justify-content:center;font-size:11pt;text-align:center}</style><body>'''
        + ''.join(H)
        + js
        + '<script>Promise.all(["12px Segoe UI","12px Segoe UI Semibold"].map(f=>document.fonts.load(f))).then(()=>{for(const [id,s,cfg,d] of '
        + json.dumps(specs, ensure_ascii=False)
        + '''){const el=document.getElementById(id);s.config=cfg;s.width=el.clientWidth;s.height=el.clientHeight;s.datasets={dataset:d};try{new vega.View(vega.parse(vegaLite.compile(s).spec),{renderer:'svg',container:el}).runAsync().catch(x=>{el.textContent='ERROR '+x})}catch(x){el.textContent='ERROR '+x}}
document.querySelectorAll('.b').forEach(b=>{if(b.scrollHeight>b.clientHeight+1||b.scrollWidth>b.clientWidth+1)document.title+=' OVERFLOW:'+b.dataset.k+':'+b.scrollHeight+'>'+b.clientHeight})})</script>'''
    )
    h = f'{out}/page{i}.html'
    open(h, 'w').write(page)
    base = [
        'google-chrome',
        '--headless=new',
        '--no-sandbox',
        '--disable-gpu',
        '--hide-scrollbars',
        '--window-size=1440,1024',
        '--virtual-time-budget=4000',
    ]
    subprocess.run(
        base + ['--force-device-scale-factor=2', f'--screenshot={out}/page{i}.png', 'file://' + h],
        capture_output=True,
        timeout=90,
    )
    d = subprocess.run(base + ['--dump-dom', 'file://' + h], capture_output=True, text=True, timeout=90).stdout
    print(i, re.findall(r'<title>(.*?)</title>', d), re.findall(r'>ERROR [^<]*', d))
    os.remove(h)
