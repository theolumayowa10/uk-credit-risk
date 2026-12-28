"""Colours and Vega-Lite specifications for the Deneb visuals. Each visual is drawn on a fixed pixel grid that matches its size on the page.
Field names match the names Power BI passes to Deneb."""

import json
import layout as Z

INK, TEXT, SOFT, FAINT, EDGE, GRID, TILE = '#18181b', '#2f2f33', '#77777e', '#a6a6ad', '#ebebee', '#efeff1', '#f5f5f6'
GRN, GRN_T, GRN_B, RED_T, RED_B = '#1f9a52', '#2a8c56', '#e9f5ee', '#cb4343', '#fdecec'
SB, FONT = 'Segoe UI Semibold', 'Segoe UI'
CONFIG = {
    'font': FONT,
    'background': 'transparent',
    'view': {'stroke': None},
    'text': {'font': FONT, 'fontSize': 12.5, 'color': INK},
}
Q = lambda f, **k: {'field': f, 'type': 'quantitative', **k}
N = lambda f: {'field': f, 'type': 'nominal'}
C = lambda x: (
    {'value': x} if isinstance(x, (int, float)) else {'value': {'expr': x}}
)  # a pixel, or an expression that gives one
calc = lambda n, e: {'calculate': e, 'as': n}
only = lambda e: {'filter': e}
agg = lambda op, f, n, by=None: {
    'joinaggregate': [{'op': op, 'field': f, 'as': n}],
    **({'groupby': [by]} if by else {}),
}
rank = lambda f, n, order='descending', by=None: {
    'window': [{'op': 'row_number', 'as': n}],
    'sort': [{'field': f, 'order': order}],
    **({'groupby': [by]} if by else {}),
}
tip = lambda *a: [
    {'field': f, 'title': t, **({'type': 'quantitative', 'format': p} if p else {'type': 'nominal'})} for f, t, p in a
]
ONE = {'data': {'values': [{'z': 0}]}}


def width(e, size):
    return f"{size} * (0.56 * length({e}) - 0.26 * length(replace({e}, /[^iljtfrI.,:' ]/g, '')) + 0.1 * length(replace({e}, /[^A-Zmw%£+]/g, '')))"  # estimated text width, since Vega cannot measure it


def base(layer, t=()):
    return {
        '$schema': 'https://vega.github.io/schema/vega-lite/v6.json',
        'data': {'name': 'dataset'},
        'width': 'container',
        'height': 'container',
        'padding': 0,
        'autosize': {'type': 'fit', 'contains': 'padding'},
        **({'transform': list(t)} if t else {}),
        'layer': layer,
    }


def fmt(e, f):
    return f"format({e}, '{f}')"


def mark(m, x, y, x2=None, y2=None, t=None, **enc):
    return {
        **({'transform': t} if t else {}),
        'mark': m,
        'encoding': {
            'x': C(x),
            'y': C(y),
            **({'x2': C(x2)} if x2 is not None else {}),
            **({'y2': C(y2)} if y2 is not None else {}),
            **enc,
        },
    }


def text(x, y, e, t=None, size=12.5, color=INK, align='left', font=FONT, **enc):
    """e is a Vega expression that gives the words"""
    return mark(
        {
            'type': 'text',
            'align': align,
            'baseline': 'middle',
            'fontSize': size,
            'font': font,
            **({'color': color} if isinstance(color, str) else {}),
            'text': {'expr': e},
        },
        x,
        y,
        t=t,
        **({'color': color} if not isinstance(color, str) else {}),
        **enc,
    )


def word(x, y, s, **k):
    return {**ONE, **text(x, y, repr(s), **k)}


def line(x, y, x2, y2, color=EDGE, w=1, t=None, **m):
    return mark({'type': 'rule', 'color': color, 'strokeWidth': w, **m}, x, y, x2, y2, t)


def box(x, y, x2, y2, color, r=6, t=None, **m):
    return mark(
        {
            'type': 'rect',
            'cornerRadius': r,
            **({'color': color} if isinstance(color, (str, dict)) and 'value' not in color else {}),
            **m,
        },
        x,
        y,
        x2,
        y2,
        t,
        **({'color': color} if isinstance(color, dict) and 'value' in color else {}),
    )


def fixed(l):
    return {**ONE, **l}


def path(x, y, order, t=None, **m):
    return {
        **({'transform': t} if t else {}),
        'mark': {'type': 'line', 'strokeJoin': 'round', 'strokeCap': 'round', **m},
        'encoding': {'x': Q(x, scale=None, axis=None), 'y': Q(y, scale=None, axis=None), 'order': Q(order)},
    }


def head(title, w, pills=()):
    out, x = [word(22, 30, title, size=15, font=SB)], w - 20
    for p, wd in pills:
        out += [word(x - wd / 2, 30, p, size=11.5, color=SOFT, align='center')] if p else []
        x -= wd + 8
    return out


def ring(x, y, t):
    """White ring with a soft halo, as in the reference"""
    p = lambda s, **m: mark(
        {'type': 'point', 'shape': 'circle', 'filled': True, 'opacity': 1, 'size': s, **m}, x, y, t=t
    )
    return [
        p(1150, color='#d7d7da', opacity=0.75),
        p(760, color='#FFFFFF'),
        p(210, fill='#FFFFFF', stroke=INK, strokeWidth=3),
    ]


DARK = {'gradient': 'radial', 'stops': [{'offset': 0, 'color': '#57575b'}, {'offset': 1, 'color': '#37373a'}]}


def bubble(x, y, t, title, rows, w=172):
    """Dark tooltip centred on x with its top at y. Values are Vega expressions."""
    L = f'({x}) - {w / 2}'
    h = 34 + 21 * len(rows)
    out = [
        box(L, y, f'({x}) + {w / 2}', f'({y}) + {h}', DARK, 9, t),
        text(f'{L} + 14', f'({y}) + 17', title, t, 10.5, '#c9c9cd'),
    ]
    for i, (a, b, c) in enumerate(rows):
        yy = f'({y}) + {39 + 21 * i}'
        out += [
            line(f'{L} + 15', yy + ' - 5', f'{L} + 15', yy + ' + 5', c, 2.5, t),
            text(f'{L} + 24', yy, a, t, 11.5, c),
            text(f'({x}) + {w / 2 - 14}', yy, b, t, 11.5, c, 'right'),
        ]
    return out


def stem(x, y0, y1, t):
    return mark(
        {
            'type': 'rect',
            'color': {
                'x1': 0,
                'y1': 0,
                'x2': 0,
                'y2': 1,
                'gradient': 'linear',
                'stops': [
                    {'offset': 0, 'color': '#4a4a4e'},
                    {'offset': 0.55, 'color': '#a9a9ad'},
                    {'offset': 1, 'color': 'rgba(200,200,204,0)'},
                ],
            },
        },
        f'({x}) - 0.8',
        y0,
        f'({x}) + 0.8',
        y1,
        t,
    )


tone = lambda test, a, b, c=None, test2=None: {
    'condition': [{'test': test, 'value': a}] + ([{'test': test2, 'value': b}] if test2 else []),
    'value': c if test2 else b,
}


def tiles(items, t):
    """Words on the three grey tiles of the background"""
    return [
        m
        for (x, y, w, h), (l, v) in zip(Z.TILES, items)
        for m in (text(x + 13, y + 21, repr(l), t, 11.5, SOFT), text(x + 13, y + 45, v, t, 17))
    ]


# ---- small charts for the number cards; cx, cy is the middle
TAU = 6.283185


def arc(x, y, r1, r2, a0, a1, color, t=None, **m):
    return {
        **({'transform': t} if t else {}),
        'mark': {
            'type': 'arc',
            'innerRadius': r1,
            'outerRadius': r2,
            **({'color': color} if isinstance(color, str) else {}),
            **m,
        },
        'encoding': {
            'x': C(x),
            'y': C(y),
            'theta': C(a0),
            'theta2': C(a1),
            **({'color': color} if not isinstance(color, str) else {}),
        },
    }


def m_ring(cx, cy, e, col=INK, t=None):
    return [
        arc(cx, cy, 17, 23, 0, TAU, '#ededf0', t),
        arc(cx, cy, 17, 23, 0, f'{TAU} * clamp({e}, 0.001, 1)', col, t, cornerRadius=3),
    ]


def m_bars(cx, cy, a, b, col=INK, t=None):
    """Two columns on one scale: grey a, coloured b"""
    f = lambda e: f'{cy} + 23 - 46 * ({e}) / max({a}, {b}, 1e-9)'
    return [
        box(f'{cx} - 17', f(a), f'{cx} - 4', f'{cy} + 23', '#d9d9de', 4, t),
        box(f'{cx} + 4', f(b), f'{cx} + 17', f'{cy} + 23', col, 4, t),
    ]


def m_range(cx, cy, lo, hi, e, col=GRN, t=None):
    """95% interval with its estimate; all three already on a 0 to 1 scale"""
    f = lambda v: f'{cx} - 32 + 64 * clamp({v}, 0, 1)'
    return [
        line(f'{cx} - 32', cy, f'{cx} + 32', cy, '#ededf0', 6, t, strokeCap='round'),
        line(f(lo), cy, f(hi), cy, '#bfe3cd', 6, t, strokeCap='round'),
        mark(
            {
                'type': 'point',
                'filled': True,
                'size': 90,
                'opacity': 1,
                'fill': '#FFFFFF',
                'stroke': col,
                'strokeWidth': 2.6,
            },
            f(e),
            cy,
            t=t,
        ),
    ]


# ---- number cards: five cards in one visual
def cards(items, t=()):
    out = []
    for i, (label, value, good, note, col, mini) in enumerate(items):
        x = i * (Z.KW + 12)
        out += [
            word(x + 20, 27, label, size=12.5, color=SOFT),
            text(x + 20, 59, value, size=29),
            text(x + 20, 91, good, size=12, color=col, font=SB),
            mark(
                {
                    'type': 'text',
                    'align': 'left',
                    'baseline': 'middle',
                    'fontSize': 12,
                    'color': SOFT,
                    'text': {'expr': repr(note)},
                    'dx': {'expr': width(good, 12.4)},
                },
                x + 26,
                91,
            ),
            *mini(x + Z.KW - 48, 64),
        ]
    return base(out, t)


d = lambda n: f"datum['{n}']"
SAV, ALLC = d('Saving per £100k'), d('Cost of Lending to All')
KPI1 = cards(
    [
        (
            'Companies scored',
            fmt(d('Companies') + ' / 1e6', '.2f') + " + 'm'",
            fmt(d('Share Scored'), '.0%'),
            'of scope',
            GRN_T,
            lambda x, y: m_ring(x, y, d('Share Scored')),
        ),
        (
            'Failed within a year',
            fmt(d('Observed Failure Rate'), '.2%'),
            fmt(d('Predicted Failure Rate'), '.2%'),
            'predicted',
            GRN_T,
            lambda x, y: m_bars(x, y, d('Predicted Failure Rate'), d('Observed Failure Rate')),
        ),
        (
            'Failures in riskiest 10%',
            fmt(d('Model Share at 10%'), '.0%'),
            "'+' + " + fmt(f"100 * ({d('Model Share at 10%')} - {d('Benchmark Share at 10%')})", '.0f'),
            'points',
            GRN_T,
            lambda x, y: m_ring(x, y, d('Model Share at 10%'), GRN),
        ),
        (
            'Ranking score (AUC)',
            fmt(d('Tested AUC'), '.3f'),
            "'+' + " + fmt(d('Tested AUC Gain'), '.3f'),
            'gain',
            GRN_T,
            lambda x, y: m_bars(x, y, f"{d('Tested AUC')} - {d('Tested AUC Gain')}", d('Tested AUC')),
        ),
        (
            'Saving per £100k',
            "'£' + " + fmt(d('Tested Saving'), '.0f'),
            f"'£' + {fmt(d('Tested Saving Low'), '.0f')} + ' to £' + {fmt(d('Tested Saving High'), '.0f')}",
            '',
            GRN_T,
            lambda x, y: m_range(
                x - 8,
                y,
                d('Tested Saving Low') + ' / 110',
                d('Tested Saving High') + ' / 110',
                d('Tested Saving') + ' / 110',
            ),
        ),
    ]
)
KPI3 = cards(
    [
        (
            'Saving per £100k',
            "'£' + " + fmt(SAV, ',.0f'),
            fmt(f'{SAV} / {ALLC}', '.0%'),
            'lower cost',
            GRN_T,
            lambda x, y: m_bars(x, y, ALLC, f'{ALLC} - {SAV}', GRN),
        ),
        (
            'Decline above',
            fmt(d('Cut-off Used'), '.2%'),
            fmt(d('Loss Used'), '.0%'),
            'loss',
            SOFT,
            lambda x, y: m_range(x - 8, y, '0', d('Cut-off Used') + ' / 0.1', d('Cut-off Used') + ' / 0.1', INK),
        ),
        (
            'Companies declined',
            fmt(d('Share Declined'), '.1%'),
            fmt('1 - ' + d('Share Declined'), '.1%'),
            'approved',
            GRN_T,
            lambda x, y: m_ring(x, y, d('Share Declined')),
        ),
        (
            'Failures avoided',
            fmt(d('Share of Failures Avoided'), '.0%'),
            fmt('1 - ' + d('Share of Failures Avoided'), '.0%'),
            'missed',
            RED_T,
            lambda x, y: m_ring(x, y, d('Share of Failures Avoided'), GRN),
        ),
        (
            'Good firms per failure',
            fmt(d('Good Borrowers Declined per Failure Avoided'), '.1f'),
            fmt(d('Break-even Ratio'), '.1f'),
            'break-even',
            GRN_T,
            lambda x, y: m_bars(x, y, d('Break-even Ratio'), d('Good Borrowers Declined per Failure Avoided')),
        ),
    ]
)
tx = lambda k: f'(datum.i - 1) * {Z.KW + 12} + {k}'
okc = tone("datum.Held == 'Yes'", GRN_T, RED_T)
on01 = lambda f: f"({d(f)} - datum.a) / (datum.z - datum.a)"
KPI2 = base(
    [
        text(tx(20), 27, 'datum.short', color=SOFT),
        text(tx(20), 59, 'datum.big', size=29),
        text(tx(20), 91, "datum.Held == 'Yes' ? 'Passed' : 'Failed'", size=12, color=okc, font=SB),
        text(tx(68), 91, 'datum.range', size=12, color=SOFT),
        *m_range(f'({tx(Z.KW - 56)})', 64, on01('Low'), on01('High'), on01('Estimate')),
    ],
    [
        rank('Test Order', 'i', 'ascending'),
        calc('big', "split(datum['Test-Year Result'], ' (')[0]"),
        calc('range', "replace(split(datum['Test-Year Result'], ' (')[1], ')', '')"),
        calc('a', "[0.75, 0.1, 0.85, 0.85, 0][datum['Test Order'] - 1]"),
        calc('z', "[0.9, 0.2, 1.15, 1.2, 110][datum['Test Order'] - 1]"),
        calc(
            'short',
            "{'AUC': 'Ranking score (AUC)', 'AUC gain over no-accounts benchmark': 'Gain from accounts', 'Observed over predicted failures': 'Actual / predicted', 'Saving per £100,000 lent (£)': 'Saving per £100k'}[datum['What Is Measured']] || datum['What Is Measured']",
        ),
    ],
)

# ---- main line charts
W, H, L, R_, TOP, BOT = Z.MW, Z.MH, 66, Z.MW - 24, 100, 314


def grid(ys):
    return [fixed(line(L - 4, y, R_, y, '#e9e9ec', 1, strokeDash=[5, 5])) for y in ys]


def legend(items, t):  # a blank name leaves no gap
    """Name and value pairs on one line; each pair starts where the one before it ends"""
    out, x = [], '22'
    for l, v, c, col, *dot_ in items:
        a = f'({x} + 9)'
        b = f'({a} + {width(l, 12.5)} + 6)'
        out += [
            mark(
                {
                    'type': 'point',
                    'filled': True,
                    'size': {'expr': f"{l} == ' ' ? 0 : 22"},
                    'opacity': 1,
                    'color': dot_[0] if dot_ else c,
                },
                f'{x} + 2',
                66,
                t=t,
            ),
            text(a, 66, l, t, 12.5, c),
            text(b, 66, v, t, 12.5, col, font=SB),
        ]
        x = f"({l} == ' ' ? {x} : {b} + {width(v, 12.9)} + 18)"
    return out


def rounded(xf, yf, order, where, by=None, r=0.09, **m):
    """A straight-segment line with rounded corners, as in the reference. The curve only trims each corner; the points themselves do not move."""
    lag = {
        'window': [
            {'op': 'lag', 'field': xf, 'as': 'xa'},
            {'op': 'lag', 'field': yf, 'as': 'ya'},
            {'op': 'lead', 'field': xf, 'as': 'xb'},
            {'op': 'lead', 'field': yf, 'as': 'yb'},
        ],
        'sort': [{'field': order}],
        **({'groupby': [by]} if by else {}),
    }
    bez = (
        lambda c, a, b: f"datum.{c} + pow(1 - datum.u, 2) * {r} * ((isValid(datum.{a}) ? datum.{a} : datum.{c}) - datum.{c}) + pow(datum.u, 2) * {r} * ((isValid(datum.{b}) ? datum.{b} : datum.{c}) - datum.{c})"
    )
    l = path(
        'cx_',
        'cy_',
        'ord_',
        [
            *([only(where)] if where else []),
            lag,
            calc('u', '[0, 0.25, 0.5, 0.75, 1]'),
            {'flatten': ['u']},
            calc('cx_', bez(xf, 'xa', 'xb')),
            calc('cy_', bez(yf, 'ya', 'yb')),
            calc('ord_', f"datum['{order}'] * 10 + datum.u"),
        ],
        **m,
    )
    if by:
        l['encoding']['detail'] = N(by)
    return l


def hover(half, t, key='q', y0=TOP - 6, y1=BOT + 8, w=W):
    return {
        **mark(
            {'type': 'rect', 'opacity': 0}, f'max(0, datum.px - {half})', y0, f'min({w}, datum.px + {half})', y1, t=t
        ),
        'params': [
            {'name': 'h', 'select': {'type': 'point', 'fields': [key], 'on': 'pointerover', 'clear': 'pointerout'}}
        ],
    }


at_ = lambda default, key='q': f'(isValid(h.{key}) ? h.{key}[0] : {default})'  # the hovered point, or a default


def callout(x, y, t, title, rows, w=176):
    """Stem, ring and dark box. The box sits at the top of the chart, clear of the lines, or beside the point when the point is near the top."""
    h = 34 + 21 * len(rows)
    high = f'({y} < {h + 118})'
    bx = f'clamp({x} + ({high} ? ({x} > {W / 2} ? -{w / 2 + 30} : {w / 2 + 30}) : 0), {w / 2 + 12}, {W - w / 2 - 12})'
    return [
        stem(x, f'{high} ? {y} : {TOP - 6 + h}', BOT + 6, t),
        *ring(x, y, t),
        *bubble(bx, f'({high} ? {y} + 74 : {TOP - 6})', t, title, rows, w),
    ]


top = [only('datum.sr == 1')]
r1, r2 = d('Quarterly Failure Rate'), d('Quarterly Portfolio Rate')
now = [only(f'datum.sr == 1 && datum.q == {at_(13)}')]
yy = "split(datum['Quarter Start'], ' ')"


def series(
    n, c
):  # legend entry for the n-th riskiest sector; the names and values are spread over rows, so they are joined first
    return (
        f'datum.n{n}',
        f"(datum.v{n} < 0 ? ' ' : {fmt(f'datum.v{n}', '.2%')})",
        c,
        RED_T if n == 1 else SOFT,
        INK if n == 1 else '#d0d0d6',
    )


wide = [
    *[
        calc(f'{a}{n}_', f"datum.sr == {n} ? {b} : {z}")
        for n in (1, 2, 3)
        for a, b, z in (('n', 'datum.Sector', "' '"), ('v', r1, '-1'))
    ],
    {
        'joinaggregate': [{'op': 'max', 'field': f'{a}{n}_', 'as': f'{a}{n}'} for n in (1, 2, 3) for a in 'nv'],
        'groupby': ['q'],
    },
]  # the three names and rates of a quarter on every row of it
TREND = base(
    [
        *head('Failure rate by quarter', W, [('', 86), ('', 116)]),
        *grid([TOP + (BOT - TOP) * i / 5 for i in range(6)]),
        text(
            W - 63,
            30,
            f"'Peak ' + {fmt('datum.top', '.2%')}",
            [only('datum.sr == 1 && datum.q == 1')],
            11.5,
            SOFT,
            'center',
        ),
        text(W - 172, 30, "datum.q == 13 ? 'Test year starts' : datum['Quarter Start']", now, 11.5, SOFT, 'center'),
        *legend(
            [series(1, INK), series(2, SOFT), series(3, SOFT), ("'All companies'", fmt(r2, '.2%'), SOFT, SOFT)], now
        ),
        text(
            L - 16,
            f"{BOT} - {(BOT - TOP) / 5} * (datum.q - 1)",
            fmt('datum.cap * (datum.q - 1) / 5', '.1%'),
            [only('datum.sr == 1 && datum.q <= 6')],
            12,
            SOFT,
            'right',
        ),
        text(
            'datum.px',
            BOT + 24,
            f"{yy}[0] == 'Dec' ? {yy}[0] + ' ' + slice({yy}[1], 2) : {yy}[0]",
            top,
            12,
            SOFT,
            'center',
        ),
        rounded('px', 'py', 'q', 'datum.sr > 1', 'Sector', color='#d3d3d8', strokeWidth=1.5),
        rounded('px', 'pa', 'q', 'datum.sr == 1', color='#a3a3aa', strokeWidth=1.6, strokeDash=[6, 5]),
        rounded('px', 'py', 'q', 'datum.sr == 1', color=INK, strokeWidth=2.3),
        *callout(
            'datum.px',
            'datum.py',
            now,
            "'3 months from ' + datum['Quarter Start']",
            [('datum.Sector', fmt(r1, '.2%'), '#ffffff'), ("'All companies'", fmt(r2, '.2%'), '#b9b9be')],
        ),
        hover(24, top),
    ],
    [
        calc('q', d('Quarter Order')),
        agg('sum', 'Quarterly Sampled Failures', 'sf', 'Sector'),
        agg('mean', 'Quarterly Failure Rate', 'mean', 'Sector'),
        agg('max', 'Quarterly Failure Rate', 'top', 'Sector'),
        agg('max', 'sf', 'most'),
        only('datum.sf >= min(300, datum.most)'),
        {'window': [{'op': 'dense_rank', 'as': 'sr'}], 'sort': [{'field': 'mean', 'order': 'descending'}]},
        only('datum.sr <= 3'),
        agg('max', 'Quarterly Failure Rate', 'most1'),
        agg('max', 'Quarterly Portfolio Rate', 'most2'),
        calc('cap', 'max(1, ceil(max(datum.most1, datum.most2) * 200 - 0.001)) / 200'),
        calc('px', f"{L + 18} + (datum.q - 1) * {(R_ - L - 40) / 15}"),
        calc('py', f'{BOT} - {BOT - TOP} * {r1} / datum.cap'),
        calc('pa', f'{BOT} - {BOT - TOP} * {r2} / datum.cap'),
        *wide,
    ],
)

lg = lambda f: f"{BOT} - {BOT - TOP} * (log(max({f}, 0.0003)) - log(0.0003)) / (log(0.1) - log(0.0003))"
o, p = d('Observed Failure Rate'), d('Predicted Failure Rate')
act = [only(f'datum.q == {at_(1)}')]
import math

ly = lambda v: BOT - (BOT - TOP) * (math.log(v) - math.log(0.0003)) / (math.log(0.1) - math.log(0.0003))
BANDS = base(
    [
        *head('Actual vs predicted failure rate', W),
        *grid([ly(v) for v in (0.0003, 0.001, 0.003, 0.01, 0.03, 0.1)]),
        *[
            word(L - 16, ly(v), n, size=12, color=SOFT, align='right')
            for v, n in ((0.0003, '0.03%'), (0.001, '0.1%'), (0.003, '0.3%'), (0.01, '1%'), (0.03, '3%'), (0.1, '10%'))
        ],
        text(R_, 30, "'Log scale'", act, 11.5, SOFT, 'right'),
        *legend([("'Actual'", fmt(o, '.2%'), INK, INK), ("'Predicted'", fmt(p, '.2%'), SOFT, SOFT)], act),
        text(
            'datum.px',
            BOT + 24,
            "datum.q == 1 ? 'Riskiest' : datum.q == 10 ? 'Safest' : toString(11 - datum.q)",
            None,
            12,
            SOFT,
            'center',
        ),
        rounded('px', 'pa', 'px', None, color='#a3a3aa', strokeWidth=1.6, strokeDash=[6, 5]),
        rounded('px', 'py', 'px', None, color=INK, strokeWidth=2.3),
        *callout(
            'datum.px',
            'datum.py',
            act,
            "datum.q == 1 ? 'Riskiest tenth' : datum.q == 10 ? 'Safest tenth' : 'Tenth ' + (11 - datum.q) + ' of 10'",
            [("'Actual'", fmt(o, '.2%'), '#ffffff'), ("'Predicted'", fmt(p, '.2%'), '#b9b9be')],
        ),
        hover(38, None),
    ],
    [
        calc('q', d('Risk Band')),
        calc('px', f"{L + 28} + (10 - datum.q) * {(R_ - L - 62) / 9}"),
        calc('py', lg(o)),
        calc('pa', lg(p)),
    ],
)

sv, bv, cu = d('Saving at Tested Cut-off'), d('Benchmark Saving at Tested Cut-off'), d('Tested Cut-off Value')
one = [only('datum.n == 1')]
pound = lambda e: f"(({e}) < -0.5 ? '−£' : '£') + " + fmt(f'abs({e})', ',.0f')
base_, over = [only('datum.n == 1 && !isValid(h.n)')], [only('isValid(h.n) && datum.n == h.n[0]')]
SAVING = base(
    [
        *head('Saving by cut-off', W),
        *grid([TOP + (BOT - TOP) * i / 4 for i in range(5)]),
        text(R_, 30, "'Per £100,000 lent'", one, 11.5, SOFT, 'right'),
        *legend(
            [("'Model'", pound(SAV), INK, GRN_T), ("'Without accounts data'", pound('datum.bnow'), SOFT, SOFT)], one
        ),
        text(
            L - 16,
            f'{BOT} - {(BOT - TOP) / 4} * (datum.n - 1)',
            pound('datum.lo + datum.step * (datum.n - 1)'),
            [only('datum.n <= 5')],
            12,
            SOFT,
            'right',
        ),
        text(
            'datum.px',
            BOT + 24,
            fmt(cu, '.0%'),
            [only(f'abs({cu} * 50 - round({cu} * 50)) < 0.001')],
            12,
            SOFT,
            'center',
        ),
        rounded('px', 'pa', 'n', f'{bv} >= datum.lo', color='#a3a3aa', strokeWidth=1.6, strokeDash=[6, 5]),
        rounded('px', 'py', 'n', None, color=INK, strokeWidth=2.3),
        *callout(
            'datum.cx',
            'datum.cy',
            base_,
            "'Cut-off ' + " + fmt(d('Cut-off Used'), '.2%'),
            [("'Model'", pound(SAV), '#ffffff'), ("'Without accounts'", pound('datum.bnow'), '#b9b9be')],
        ),
        *callout(
            'datum.px',
            'datum.py',
            over,
            "'Cut-off ' + " + fmt(cu, '.2%'),
            [("'Model'", pound(sv), '#ffffff'), ("'Without accounts'", pound(bv), '#b9b9be')],
        ),
        hover(10, None, 'n'),
    ],
    [
        only(f'{cu} >= 0.0149'),
        rank('Tested Cut-off Value', 'n', 'ascending'),
        agg('max', 'Saving at Tested Cut-off', 'hi0'),
        calc('bnow', SAV + ' - ' + d('Saving vs Benchmark per £100k')),
        calc('step', f"max(5, ceil(max(datum.hi0, {SAV}) / 3 / 5) * 5)"),
        calc('lo', '-datum.step'),
        calc('px', f'{L + 20} + ({cu} - 0.015) * {(R_ - L - 50) / .145}'),
        calc('cx', f"{L + 20} + (max({d('Cut-off Used')}, 0.015) - 0.015) * {(R_ - L - 50) / .145}"),
        *[
            calc(a, f'{BOT} - {BOT - TOP} * clamp(({b} - datum.lo) / (4 * datum.step), 0, 1)')
            for a, b in (('py', sv), ('pa', bv), ('cy', SAV))
        ],
    ],
)

# ---- table card
TW = Z.TW


def table(title, note, heads, t, rows):
    return base(
        [
            *head(title, TW),
            word(TW - 20, 30, note, size=11.5, color=SOFT, align='right'),
            *[word(x, 66, h, size=12, color=SOFT, align=a) for h, x, a in heads],
            line(22, 'datum.y - 21.8', TW - 20, 'datum.y - 21.8'),
            *rows,
        ],
        t,
    )


Y = lambda k: f'datum.y + {k}'
DISC = {
    'Hospitality': '#7a45d6',
    'Manufacturing': '#f0a63a',
    'Construction': '#6a3fc4',
    'Transport and storage': '#1690d0',
    'Wholesale and retail': '#35c3c6',
    'Business support': '#e2694f',
    'Arts and recreation': '#d2559b',
    'Other services': '#5b6b8c',
    'Information and communication': '#2f6fe0',
    'Professional services': '#2aa36b',
    'Health and social work': '#e0576a',
    'Real estate': '#8a7a5c',
}
pill = lambda x, x2, e, fg, bg: [
    box(x, Y(-11), x2, Y(11), bg, 5),
    text((x + x2) / 2, Y(0), e, size=11.5, color=fg, align='center'),
]
bar = lambda x, x2, e: [
    line(x, Y(0), x2, Y(0), '#e9e9ec', 3.5, strokeCap='round'),
    line(x, Y(0), f'{x} + {x2 - x} * {e}', Y(0), GRN, 3.5, strokeCap='round'),
]
hot, cool = "datum['Risk vs Portfolio'] >= 1.25", "datum['Risk vs Portfolio'] <= 0.8"
sname = "replace(datum.Sector, 'Information and communication', 'Information and comms')"
SECTOR = table(
    'Sectors',
    'Highest risk',
    [('Sector', 58, 'left'), ('Failed', 246, 'right'), ('Of all failures', 356, 'right'), ('Vs avg', 420, 'right')],
    [
        rank('Observed Failure Rate', 'r'),
        only('datum.r <= 6'),
        calc('y', '104 + (datum.r - 1) * 43.5'),
        calc('disc', f"({json.dumps(DISC)})[datum.Sector] || '#8b8b91'"),
    ],
    [
        {
            'mark': {'type': 'point', 'shape': 'circle', 'filled': True, 'opacity': 1, 'size': 700},
            'encoding': {'x': C(35), 'y': C('datum.y'), 'color': {'field': 'disc', 'type': 'nominal', 'scale': None}},
        },
        text(35, 'datum.y', 'slice(datum.Sector, 0, 1)', size=12.5, color='#ffffff', align='center', font=SB),
        text(58, Y(0), sname, size=13),
        text(246, Y(0), fmt(o, '.2%'), size=13.5, align='right'),
        text(290, Y(0), fmt(d('Share of All Failures'), '.0%'), size=12, color=SOFT, align='right'),
        *bar(300, 356, f"min(1, {d('Share of All Failures')} / 0.4)"),
        *pill(
            376,
            424,
            fmt(d('Risk vs Portfolio'), '.1f') + " + 'x'",
            tone(hot, RED_T, GRN_T, SOFT, cool),
            tone(hot, RED_B, GRN_B, TILE, cool),
        ),
        mark(
            {'type': 'rect', 'opacity': 0},
            22,
            Y(-21),
            424,
            Y(21),
            tooltip=tip(
                ('Sector', 'Sector', None),
                ('Observed Failure Rate', 'Failed', '.2%'),
                ('Predicted Failure Rate', 'Predicted', '.2%'),
                ('Sampled Failures', 'Failures in sample', ',.0f'),
            ),
        ),
    ],
)
weak = "datum['Saving Low'] < 0"
rx = lambda f: f"252 + 98 * ({d(f)} + 5) / 112"
CHECKS = table(
    'Stress checks',
    'Saving per £100k',
    [('Check', 22, 'left'), ('Saving', 226, 'right'), ('95% range', 350, 'right'), ('Result', 424, 'right')],
    [
        calc('has', "isValid(datum.Saving) ? 1 : 0"),
        {
            'window': [{'op': 'row_number', 'as': 'r'}],
            'sort': [{'field': 'has', 'order': 'descending'}, {'field': 'Saving', 'order': 'descending'}],
        },
        calc('y', '104 + (datum.r - 1) * 43.5'),
    ],
    [
        text(
            22,
            Y(0),
            "{'Only companies not in training': 'New companies only', 'Weights capped at 99.5th percentile': 'Capped weights', 'Weights capped at 100 (added check)': 'Tighter weight cap'}[datum.Check] || datum.Check",
            size=13,
        ),
        text(226, Y(0), "datum.has ? '£' + format(datum.Saving, '.0f') : 'n/a'", size=13.5, align='right'),
        line(252, Y(0), 350, Y(0), '#e9e9ec', 3.5, strokeCap='round'),
        mark(
            {'type': 'rule', 'strokeWidth': 3.5, 'strokeCap': 'round'},
            rx('Saving Low'),
            Y(0),
            rx('Saving High'),
            Y(0),
            [only('datum.has == 1')],
            color=tone(weak, RED_T, GRN),
        ),
        *pill(
            364,
            424,
            f"!datum.has ? 'AUC only' : {weak} ? 'Unproven' : 'Holds'",
            tone('!datum.has', SOFT, RED_T, GRN_T, weak + ' && datum.has'),
            tone('!datum.has', TILE, RED_B, GRN_B, weak + ' && datum.has'),
        ),
    ],
)
lo_, ma = d('Loss if Failed'), d('Lending Margin')
s_ = d('Saving per £100k')
hx, hy = '74 + (datum.c - 1) * 71', '90 + (datum.r - 1) * 41.5'
MATRIX = base(
    [
        *head('Saving by loss and margin', TW),
        text(hx + ' + 33', 66, fmt(ma, '.1%'), [only('datum.r == 1')], 12, SOFT, 'center'),
        text(22, hy + ' + 18', fmt(lo_, '.0%'), [only('datum.c == 1')], 12, SOFT),
        word(TW - 20, 30, 'Loss down, margin across', size=11.5, color=SOFT, align='right'),
        mark(
            {'type': 'rect', 'cornerRadius': 7},
            hx,
            hy,
            hx + ' + 66',
            hy + ' + 36',
            color=Q('Saving per £100k', scale={'range': ['#f3f8f5', '#2a9a5c'], 'zero': True}, legend=None),
            tooltip=tip(
                ('Loss if Failed', 'Loss if failed', '.0%'),
                ('Lending Margin', 'Margin', '.2%'),
                ('Saving per £100k', 'Saving (£)', ',.0f'),
            ),
        ),
        mark(
            {'type': 'rect', 'cornerRadius': 7, 'fill': None, 'stroke': INK, 'strokeWidth': 1.8},
            hx,
            hy,
            hx + ' + 66',
            hy + ' + 36',
            [only(f'abs({lo_} - 0.9) < 0.001 && abs({ma} - 0.0286) < 0.00001')],
        ),
        text(
            hx + ' + 33',
            hy + ' + 18',
            "'£' + " + fmt(s_, ',.0f'),
            size=12.5,
            align='center',
            color=tone(f'{s_} > 0.7 * datum.most', '#ffffff', INK),
        ),
    ],
    [
        {'window': [{'op': 'dense_rank', 'as': 'r'}], 'sort': [{'field': 'Loss if Failed'}]},
        {'window': [{'op': 'dense_rank', 'as': 'c'}], 'sort': [{'field': 'Lending Margin'}]},
        agg('max', 'Saving per £100k', 'most'),
    ],
)

# ---- bottom cards
BW, BH = Z.BW, Z.BH
DISCS = calc('disc', f"({json.dumps(DISC)})[datum.Sector] || '#8b8b91'")
FILL = {'field': 'disc', 'type': 'nominal', 'scale': None}
dot = lambda x, y, t: mark({'type': 'point', 'filled': True, 'size': 34, 'color': INK, 'opacity': 1}, x, y, t=t)


def tag(x, y, e, t, w=74):
    return [
        box(f'{x} - {w * .72}', f'{y} - 13', f'{x} + {w * .28}', f'{y} + 13', '#1F9A52', 13, t),
        text(f'{x} - {w * .22}', y, e, t, 12, '#ffffff', 'center'),
    ]  # sits left of the marker line, as in the reference


SHADE = {
    'gradient': 'radial',
    'x1': 0.5,
    'y1': 0.55,
    'r1': 0,
    'x2': 0.5,
    'y2': 0.55,
    'r2': 0.55,
    'stops': [
        {'offset': 0, 'color': '#cfcfd5'},
        {'offset': 0.45, 'color': '#e0e0e4'},
        {'offset': 1, 'color': '#f1f2f2'},
    ],
}
k1 = [only(f'datum.k == {at_(10, "k")}')]
n_ = 38
lerp = lambda a, b: f'datum.{a} + (datum.{b} - datum.{a}) * datum.f'
strip = [
    {'window': [{'op': 'lead', 'field': f, 'as': f + 'n'} for f in ('px', 'p1', 'p2')], 'sort': [{'field': 'k'}]},
    only('isValid(datum.pxn)'),
    calc('f', '[0.25, 0.75]'),
    {'flatten': ['f']},
    calc('sx', lerp('px', 'pxn')),
    calc('s1', lerp('p1', 'p1n')),
    calc('s2', lerp('p2', 'p2n')),
]
RIBBON = base(
    [
        *head('Failures found', BW),
        text(BW - 66, 30, "'Riskiest ' + datum.k + '%'", k1, 11.5, SOFT, 'center'),
        text(22, 70, fmt('datum.m', '.0%'), k1, 31),
        {
            'mark': {'type': 'area', 'color': SHADE},
            'encoding': {
                'x': Q('px', scale=None, axis=None),
                'y': Q('p1', scale=None, axis=None),
                'y2': {'field': 'p2'},
            },
        },
        line('datum.sx', 'datum.s1 + 6', 'datum.sx', 'datum.s2 - 6', '#FFFFFF', 4.5, strip, opacity=0.42),
        path('px', 'p1', 'k', None, color='#dcdce0', strokeWidth=1.2),
        path('px', 'p2', 'k', None, color='#dcdce0', strokeWidth=1.2),
        line('datum.px', 'datum.p1 - 22', 'datum.px', 'datum.p2 + 16', '#3a3a3e', 1.4, k1),
        dot('datum.px', 'datum.p1 - 22', k1),
        dot('datum.px', 'datum.p2 + 16', k1),
        *tag('datum.px', '(datum.p1 + datum.p2) / 2', "'+' + format((datum.m - datum.b) * 100, '.0f') + ' pts'", k1),
        *tiles(
            [
                ('Model', fmt('datum.m', '.0%')),
                ('No accounts', fmt('datum.b', '.0%')),
                ('Random', fmt('datum.k / 100', '.0%')),
            ],
            k1,
        ),
        hover(11, None, 'k', 90, 240, BW),
    ],
    [
        {'pivot': 'Model', 'value': 'Share of Failures', 'groupby': ['Share of Companies']},
        calc('m', d('Chosen model')),
        calc('b', d('No-accounts benchmark')),
        calc('k', "round(datum['Share of Companies'] * 100)"),
        only('datum.k >= 1 && datum.k <= 20'),
        calc('px', f'1 + (datum.k - 1) * {(BW - 2) / 19}'),
        calc('p1', '232 - 200 * datum.m'),
        calc('p2', '232 - 200 * datum.b'),
    ],
)

SEG_X = lambda e: f'158 + 240 * min({e}, 0.03) / 0.03'
sc = tone("datum.Action == 'Tighten'", RED_T, GRN)
seg = "({'Information and communication': 'Info, comms', 'Professional services': 'Professional', 'Wholesale and retail': 'Wholesale'}[split(datum.Segment, ', ')[0]] || split(datum.Segment, ', ')[0]) + ', ' + split(datum.Segment, ', ')[1]"
SEGMENTS = base(
    [
        *head('Lending action', BW),
        *[
            fixed(m)
            for x, c, n in ((BW - 128, RED_T, 'Tighten'), (BW - 66, GRN, 'Loosen'))
            for m in (
                mark({'type': 'point', 'filled': True, 'size': 50, 'color': c, 'opacity': 1}, x - 9, 30),
                word(x, 30, n, size=11.5, color=SOFT),
            )
        ],
        *[
            fixed(line(SEG_X(str(v)), 62, SEG_X(str(v)), 290, '#ededf0', 1, strokeDash=[4, 4]))
            for v in (0, 0.01, 0.02, 0.03)
        ],
        *[word(158 + 80 * i, 308, f'{i}%', size=11.5, color=SOFT, align='center') for i in range(4)],
        line(SEG_X(d('Portfolio Line')), 62, SEG_X(d('Portfolio Line')), 290, INK, 1.4, [only('datum.r == 1')]),
        text(22, Y(0), seg, size=12.5),
        mark(
            {'type': 'rule', 'strokeWidth': 7, 'strokeCap': 'round', 'opacity': 0.2},
            SEG_X(d('Observed Low')),
            Y(0),
            SEG_X(d('Observed High')),
            Y(0),
            color=sc,
        ),
        mark(
            {'type': 'point', 'filled': True, 'size': 120, 'opacity': 1, 'stroke': '#FFFFFF', 'strokeWidth': 2},
            SEG_X(d('Observed Rate')),
            Y(0),
            color=sc,
        ),
        mark(
            {'type': 'rect', 'opacity': 0},
            22,
            Y(-13),
            400,
            Y(13),
            tooltip=tip(
                ('Segment', 'Segment', None),
                ('Action', 'Action', None),
                ('Observed Rate', 'Failed', '.2%'),
                ('Observed Low', '95% low', '.2%'),
                ('Observed High', '95% high', '.2%'),
                ('Predicted Rate', 'Predicted', '.2%'),
                ('Portfolio Line', 'All companies', '.2%'),
                ('Failures Sampled', 'Failures in sample', ',.0f'),
            ),
        ),
    ],
    [only("datum.Action != 'No change'"), rank('Observed Rate', 'r'), calc('y', '78 + (datum.r - 1) * 28.4')],
)

DX, DY = BW / 2, 188
hot_ = '(isValid(h.r) ? h.r[0] : 1)'
mid = '(datum.a0 + datum.a1) / 2'
SHADES = [GRN, '#1f1f22', '#3f3f44', '#5e5e65', '#7d7d85', '#9a9aa2', '#b2b2b9', '#c6c6cc', '#d6d6db', '#e2e2e6']
DONUT = base(
    [
        *head('Where failures come from', BW),
        {
            **arc(
                DX,
                DY,
                76,
                106,
                'datum.a0',
                'datum.a1',
                {'field': 'shade', 'type': 'nominal', 'scale': None},
                cornerRadius=5,
                padAngle=0.025,
            ),
            'params': [
                {'name': 'h', 'select': {'type': 'point', 'fields': ['r'], 'on': 'pointerover', 'clear': 'pointerout'}}
            ],
        },
        *[
            text(
                f'{DX} + 119 * sin({mid})',
                f'{DY} - 122 * cos({mid})',
                "split(datum.Sector, ' ')[0]",
                [only(f'datum.share > 0.08 && {c}')],
                11.5,
                SOFT,
                al,
            )
            for al, c in (
                ('left', f'sin({mid}) > 0.35'),
                ('right', f'sin({mid}) < -0.35'),
                ('center', f'abs(sin({mid})) <= 0.35'),
            )
        ],
        text(DX, DY - 8, fmt('datum.share', '.0%'), [only(f'datum.r == {hot_}')], 31, align='center'),
        text(DX, DY + 20, "split(datum.Sector, ' ')[0]", [only(f'datum.r == {hot_}')], 12, SOFT, 'center'),
    ],
    [
        only('datum.Failures > 0'),
        agg('sum', 'Failures', 'all'),
        calc('share', 'datum.Failures / datum.all'),
        {
            'window': [{'op': 'sum', 'field': 'share', 'as': 'cum'}, {'op': 'row_number', 'as': 'r'}],
            'sort': [{'field': 'share', 'order': 'descending'}],
            'frame': [None, 0],
        },
        calc('a0', f'{TAU} * (datum.cum - datum.share)'),
        calc('a1', f'{TAU} * datum.cum'),
        calc('shade', f'{SHADES}[min(datum.r, {len(SHADES)}) - 1]'),
    ],
)

bx_ = lambda e: f'56 + 340 * (log(clamp({e}, 0.0014, 0.022)) - log(0.0014)) / (log(0.022) - log(0.0014))'
by_ = lambda e: f'290 - 222 * (log(clamp({e}, 0.0014, 0.022)) - log(0.0014)) / (log(0.022) - log(0.0014))'
BUBBLE = base(
    [
        *head('Sector risk', BW),
        word(BW - 20, 30, 'Actual up, predicted across', size=11.5, color=SOFT, align='right'),
        *[
            m
            for v, n in ((0.002, '0.2%'), (0.005, '0.5%'), (0.01, '1%'), (0.02, '2%'))
            for m in (
                fixed(line(56, by_(str(v)), 396, by_(str(v)), '#ededf0', 1, strokeDash=[4, 4])),
                word(46, by_(str(v)), n, size=11.5, color=SOFT, align='right'),
                word(bx_(str(v)), 308, n, size=11.5, color=SOFT, align='center'),
            )
        ],
        fixed(line(bx_('0.0014'), by_('0.0014'), bx_('0.022'), by_('0.022'), '#8d8d93', 1.4, strokeDash=[6, 5])),
        {
            'mark': {
                'type': 'point',
                'shape': 'circle',
                'filled': True,
                'opacity': 0.92,
                'stroke': '#FFFFFF',
                'strokeWidth': 2,
                'size': {'expr': f"260 + 4600 * {d('Share of All Failures')}"},
            },
            'encoding': {
                'x': C(bx_(p)),
                'y': C(by_(o)),
                'color': FILL,
                'tooltip': tip(
                    ('Sector', 'Sector', None),
                    ('Observed Failure Rate', 'Actual', '.2%'),
                    ('Predicted Failure Rate', 'Predicted', '.2%'),
                    ('Share of All Failures', 'Share of failures', '.0%'),
                    ('Sampled Failures', 'Failures in sample', ',.0f'),
                ),
            },
        },
        text(
            bx_(p),
            by_(o),
            "datum.Sector == 'Health and social work' ? 'He' : slice(datum.Sector, 0, 1)",
            size=12,
            color='#ffffff',
            align='center',
            font=SB,
        ),
    ],
    [DISCS, rank('Share of All Failures', 'z')],
)

bh = 'max(6, 188 * datum.share / datum.top)'
FOUND = base(
    [
        *head('Failures by risk band', BW),
        box('datum.px - 13', 74, 'datum.px + 13', 290, '#f5f5f6', 8),
        box(
            'datum.px - 13',
            f'290 - {bh}',
            'datum.px + 13',
            290,
            {'value': GRN, 'condition': {'test': "datum['Risk Band'] > 1", 'value': '#2c2c30'}},
            8,
        ),
        text('datum.px', f'290 - {bh} - 12', fmt('datum.share', '.0%'), None, 11.5, INK, 'center'),
        word(36, 308, 'Riskiest', size=11.5, color=SOFT, align='center'),
        word(386, 308, 'Safest', size=11.5, color=SOFT, align='center'),
        mark(
            {'type': 'rect', 'opacity': 0},
            'datum.px - 18',
            70,
            'datum.px + 18',
            294,
            tooltip=tip(
                ('Risk Band', 'Risk band', '.0f'),
                ('share', 'Share of failures', '.1%'),
                ('Sampled Failures', 'Failures in sample', ',.0f'),
            ),
        ),
    ],
    [
        agg('sum', 'Failures', 'all'),
        calc('share', 'datum.Failures / datum.all'),
        agg('max', 'share', 'top'),
        calc('px', "38 + (datum['Risk Band'] - 1) * 38.2"),
    ],
)


def stripes(title, note, big, total, parts, label, tag_at, tl, t):
    """A row of vertical stripes split by value, with a marker, in the style of the reference's allocation card."""
    n = 58
    first = [only('datum.first == 1')]
    layers = [*head(title, BW, [note]), text(22, 70, big, first, 31)]
    x = f'22 + (datum.i + 0.5) * {(BW - 44) / n}'
    bounds = parts
    layers += [
        mark(
            {'type': 'rule', 'strokeWidth': 4, 'strokeCap': 'round'},
            x,
            132,
            x,
            206,
            [{'calculate': f'sequence(0, {n})', 'as': 'i'}, {'flatten': ['i']}],
            color={
                'condition': [{'test': f'(datum.i + 0.5) / {n} <= {b}', 'value': c} for b, c in bounds[:-1]],
                'value': bounds[-1][1],
            },
        )
    ]
    X = f'(22 + {BW - 44} * {tag_at})'
    return base(
        layers
        + [
            line(X, 114, X, 224, INK, 1.4, first),
            dot(X, 114, first),
            dot(X, 224, first),
            *tag(X, 169, label, first, 88),
            *tiles(tl, first),
        ],
        t,
    )


COVERAGE = stripes(
    'Coverage',
    ('Companies in scope', 126),
    fmt(d('Coverage Companies') + ' / datum.share0 / 1e6', '.1f') + " + 'm'",
    1,
    [('datum.s', '#c3c3c8'), (1, '#ececef')],
    fmt('datum.s', '.0%') + " + ' scored'",
    'datum.s',
    [
        ('Scored', fmt('datum.s', '.0%')),
        ('No accounts', fmt('datum.na', '.0%')),
        ('Other reasons', fmt('1 - datum.s - datum.na', '.0%')),
    ],
    [
        calc('cs', f"datum['Scoring Status'] == 'Scored' ? {d('Coverage Share')} : 0"),
        calc('cn', f"datum['Scoring Status'] == 'No accounts in the prior 24 months' ? {d('Coverage Share')} : 0"),
        agg('sum', 'cs', 's'),
        agg('sum', 'cn', 'na'),
        rank('Coverage Share', 'first'),
        only('datum.first == 1'),
        calc('share0', d('Coverage Share')),
    ],
)
M_ = "datum.lost"
A_ = d('Cost of Lending to All')
CM = d('Cost with Model')
COST = stripes(
    'Cost with the model',
    ('Per £100k', 78),
    "'£' + " + fmt(CM, ',.0f'),
    1,
    [(f'datum.lost / {A_}', '#c3c3c8'), (f'{CM} / {A_}', '#dfdfe3'), (1, '#a9d8bd')],
    f"'−£' + {fmt(A_ + ' - ' + CM, ',.0f')}",
    f'{CM} / {A_}',
    [
        ('Missed failures', f"'£' + {fmt('datum.lost', ',.0f')}"),
        ('Lost margin', f"'£' + {fmt(CM + ' - datum.lost', ',.0f')}"),
        ('Saved', f"'£' + {fmt(A_ + ' - ' + CM, ',.0f')}"),
    ],
    [calc('first', '1'), calc('lost', f"{A_} * (1 - {d('Share of Failures Avoided')})")],
)
G_, B_ = d('Good Borrowers Declined per Failure Avoided'), d('Break-even Ratio')
ang = lambda e: f'(-2.0 + 4.0 * clamp(({e}) / datum.end, 0, 1))'
GX, GY = BW / 2, 214
tick = 'datum.i / 64 * datum.end'
px_ = lambda r_, a: (f'{GX} + {r_} * sin({a})', f'{GY} - {r_} * cos({a})')
BREAKEVEN = base(
    [
        *head('Good firms declined', BW, [('Per failure avoided', 122)]),
        mark(
            {'type': 'rule', 'strokeWidth': 4, 'strokeCap': 'round'},
            *px_(104, ang(tick)),
            *px_(130, ang(tick)),
            [calc('i', 'sequence(0, 65)'), {'flatten': ['i']}],
            color={
                'condition': [
                    {'test': f'{tick} <= {G_}', 'value': INK},
                    {'test': f'{tick} <= {B_}', 'value': '#d9d9de'},
                ],
                'value': '#f3b6b6',
            },
        ),
        line(*px_(96, ang(G_)), *px_(140, ang(G_)), GRN, 3.5, strokeCap='round'),
        mark(
            {
                'type': 'point',
                'filled': True,
                'size': 130,
                'opacity': 1,
                'fill': '#FFFFFF',
                'stroke': GRN,
                'strokeWidth': 3,
            },
            *px_(140, ang(G_)),
        ),
        text(GX, GY - 6, fmt(G_, '.1f'), size=40, align='center'),
        text(GX, GY + 30, "'Break-even ' + " + fmt(B_, '.1f'), size=12, color=SOFT, align='center'),
    ],
    [calc('end', f'max({G_}, {B_}) * 1.3')],
)
AV = d('Share of Failures Avoided')
WAFFLE = base(
    [
        *head('Failures avoided', BW),
        text(22, 70, fmt(AV, '.0%'), size=31),
        mark(
            {'type': 'point', 'filled': True, 'size': 200, 'opacity': 1},
            '168 + (datum.i % 10) * 24',
            '290 - floor(datum.i / 10) * 24',
            t=[calc('i', 'sequence(0, 100)'), {'flatten': ['i']}],
            color=tone(f'datum.i < round(100 * {AV})', GRN, '#e6e6ea'),
        ),
        *[
            m
            for y, c, n in ((248, GRN, 'Avoided'), (276, '#cfcfd5', 'Missed'))
            for m in (
                mark({'type': 'point', 'filled': True, 'size': 60, 'opacity': 1, 'color': c}, 27, y),
                word(40, y, n, size=12, color=SOFT),
            )
        ],
    ]
)
ALL = {
    k: globals()[k]
    for k in 'KPI1 KPI2 KPI3 TREND SECTOR RIBBON SEGMENTS DONUT BANDS CHECKS COVERAGE BUBBLE FOUND SAVING MATRIX COST BREAKEVEN WAFFLE'.split()
}
