"""Write the three report pages in Power BI's PBIR format. Usage: p03_report.py <project_dir> <base_theme.json>"""

import sys, os, json, shutil, hashlib, uuid
from model_def import M, T
import specs, layout as Z
from theme import paint, use, MODE

root = sys.argv[1]
R = root + '/Distress.Report'
D = R + '/definition'
DENEB = 'deneb7E15AEF80B9E4D4F8E12924291ECE89A'
SC = 'https://developer.microsoft.com/json-schemas/fabric/item/report/'
shutil.rmtree(R, ignore_errors=True)


def w(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(o, open(p, 'w', encoding='utf-8'), indent=2, ensure_ascii=False)


uid = lambda s: hashlib.sha256(s.encode()).hexdigest()[:20]


def lit(v):
    return {
        'expr': {
            'Literal': {
                'Value': (
                    'true'
                    if v is True
                    else (
                        'false'
                        if v is False
                        else f'{v}D' if isinstance(v, (int, float)) else "'" + v.replace("'", "''") + "'"
                    )
                )
            }
        }
    }


color = lambda h: {'solid': {'color': lit(paint(h))}}


def field(ref):
    """'[Measure]' or 'Table[Column]'"""
    t, n = ref[:-1].split('[')
    m = t == ''
    t = 'Key Measures' if m else t
    assert (n in M) if m else n in [c[1] for c in T[t][3]], ref
    return {'Measure' if m else 'Column': {'Expression': {'SourceRef': {'Entity': t}}, 'Property': n}}, f'{t}.{n}', n


def proj(ref, label=None):
    f, q, n = field(ref)
    return {'field': f, 'queryRef': q, 'nativeQueryRef': n, **({'displayName': label} if label else {})}


W, H, X0, CW, NAV = Z.W, Z.H, Z.X0, Z.CW, Z.NAV
IDS = [
    uid(k + m) for m in ('', ' dark') for k in ('risk', 'reliability', 'decision')
]  # three light pages, then the same three in dark
BG = [
    f'page{k}{m}_background.png' for m in ('', '_dark') for k in (1, 2, 3)
]  # drawn at 3x by layout.py, which also defines the Figma file; shapes only, no text


def chrome(title=None, alt=None, pad=(0, 0, 0, 0), fill=None, edge=None, radius=14):
    o = {
        'padding': [{'properties': {k: lit(v) for k, v in zip(('top', 'right', 'bottom', 'left'), pad)}}],
        'visualHeader': [{'properties': {'show': lit(False)}}],
        'dropShadow': [{'properties': {'show': lit(False)}}],
        'title': [{'properties': {'show': lit(False)}}],
        'background': [
            {
                'properties': {
                    'show': lit(bool(fill)),
                    **({'color': color(fill), 'transparency': lit(0)} if fill else {}),
                }
            }
        ],
        'border': [
            {
                'properties': {
                    'show': lit(bool(edge)),
                    **({'color': color(edge), 'radius': lit(radius), 'width': lit(1)} if edge else {}),
                }
            }
        ],
    }
    if alt:
        o['general'] = [{'properties': {'altText': lit(alt)}}]
    return o


INFO = [
    'Saving for companies outside the training data is not proven yet: £31, range −£2 to £62. Manufacturing fails more often than the model predicts.',
    'Pass marks were fixed before the data was fetched. The test year was scored once, after the model was locked. Official Companies House data only.',
    'Never decline one company without a review. Finance firms and sole traders were not studied. It predicts insolvency, not missed payments, so it is not a regulatory model.',
]
# The answer that each page gives, in the header. Every figure is a base-case result from Stage 3.
TITLE = 'UK Corporate Distress: Credit Risk Early Warning'
HEAD = [
    'Hotels and restaurants fail most: 17 in every 1,000 a year, against 7 for all companies.',
    'The model spots risky companies well, but its savings are not yet proven on companies it has never seen.',
    'Turn down the riskiest 4 in every 100 companies and save about £71 on every £100,000 lent.',
]


class Page:
    def __init__(s, k):
        s.j = k + 3 * MODE['dark']
        s.k, s.id, s.n, s.names, s.no = k, IDS[s.j], 0, {}, []
        s.tab = NAV[k][0]
        s.text('brand', 124, 26, 880, 50, [[(TITLE, 15, False, specs.TEXT)], [(HEAD[k], 10, False, specs.SOFT)]])
        for i, (t, (x, y, wd, h)) in enumerate(zip(('Light', 'Dark'), Z.SWITCH)):
            s.text(
                t + ' label',
                x + 28,
                y + 5,
                wd - 28,
                h - 8,
                [[(t, 9.5, False, ('#18181b' if i == MODE['dark'] else specs.SOFT))]],
            )
            s.button('', x, y, wd, h, specs.INK, ('PageNavigation', IDS[k + 3 * i]), f'{t} colours', 'switch ' + t)
        s.text(
            'source',
            1273,
            29,
            140,
            42,
            [[('Companies House', 10, False, specs.TEXT)], [('Year to 1 December 2026', 8, False, specs.SOFT)]],
        )
        for i, (t, x, wd) in enumerate(NAV):
            s.button(
                t,
                x - 6,
                90,
                wd + 12,
                46,
                specs.INK if i == k else specs.SOFT,
                ('PageNavigation', IDS[i + 3 * MODE['dark']]),
                'Go to ' + t,
                bold=i == k,
            )
            s.button(
                '',
                34,
                Z.RAIL[i],
                42,
                40,
                specs.INK,
                ('PageNavigation', IDS[i + 3 * MODE['dark']]),
                'Go to ' + t,
                'rail ' + t,
            )
        s.button('', 34, 952, 42, 40, specs.INK, ('PageNavigation', s.id), INFO[k], 'info')
        if k != 1:
            x, y, wd, h = Z.RESET
            s.button(
                'Reset', x + 28, y, wd - 32, h, '#FFFFFF', ('ClearAllSlicers', None), 'Clear the filters on this page'
            )

    def add(s, key, x, y, wd, h, vis, flt=None):
        assert x >= 0 and y >= 0 and x + wd <= W and y + h <= H, key
        s.n += 1
        i = uid(str(s.j) + key)
        s.names[key] = i
        w(
            f'{D}/pages/{s.id}/visuals/{i}/visual.json',
            {
                '$schema': SC + 'definition/visualContainer/2.9.0/schema.json',
                'name': i,
                'position': {'x': x, 'y': y, 'z': s.n * 1000, 'height': h, 'width': wd, 'tabOrder': s.n * 1000},
                'visual': {**vis, 'drillFilterOtherVisuals': True},
                **({'filterConfig': {'filters': [flt]}} if flt else {}),
            },
        )

    def text(s, key, x, y, wd, h, paras, align=None, pad=(0, 0, 0, 0), **box):
        P = [
            {
                **({'horizontalTextAlignment': align} if align else {}),
                'textRuns': [
                    {
                        'value': v,
                        'textStyle': {
                            'fontFamily': 'Segoe UI Semibold' if b else 'Segoe UI',
                            'fontSize': f'{z}pt',
                            'color': paint(c),
                        },
                    }
                    for v, z, b, c in runs
                ],
            }
            for runs in paras
        ] or [{'textRuns': [{'value': ''}]}]
        s.add(
            key,
            x,
            y,
            wd,
            h,
            {
                'visualType': 'textbox',
                'objects': {'general': [{'properties': {'paragraphs': P}}]},
                'visualContainerObjects': chrome(pad=pad, **box),
            },
        )

    def button(s, t, x, y, wd, h, ink, act, tip, key=None, bold=False):
        hide = lambda: [{'properties': {'show': lit(False)}}]
        s.add(
            key or 'nav ' + t,
            x,
            y,
            wd,
            h,
            {
                'visualType': 'actionButton',
                'objects': {
                    'icon': hide(),
                    'outline': hide(),
                    'fill': hide(),
                    'text': [
                        {'properties': {'show': lit(bool(t))}},
                        {
                            'properties': {
                                'text': lit(t),
                                'fontSize': lit(11),
                                'fontFamily': lit('Segoe UI Semibold' if bold else 'Segoe UI'),
                                'fontColor': color(ink),
                                'horizontalAlignment': lit('center'),
                                'verticalAlignment': lit('middle'),
                            },
                            'selector': {'id': 'default'},
                        },
                    ],
                },
                'visualContainerObjects': {
                    **chrome(alt=tip),
                    'visualLink': [
                        {
                            'properties': {
                                'show': lit(True),
                                'type': lit(act[0]),
                                **({'navigationSection': lit(act[1])} if act[1] else {}),
                                'tooltip': lit(tip),
                            }
                        }
                    ],
                },
            },
        )

    def slicer(s, key, x, wd, ref, label, lw):
        s.text(key + ' label', x - lw, 101, lw - 8, 24, [[(label, 9.5, False, specs.SOFT)]], align='right')
        s.add(
            key,
            x,
            88,
            wd,
            48,
            {
                'visualType': 'slicer',
                'syncGroup': {'groupName': label, 'fieldChanges': True, 'filterChanges': True},
                'query': {'queryState': {'Values': {'projections': [proj(ref)]}}},
                'objects': {
                    'data': [{'properties': {'mode': lit('Dropdown')}}],
                    'header': [{'properties': {'show': lit(False)}}],
                    'items': [
                        {
                            'properties': {
                                'textSize': lit(10),
                                'fontColor': color(specs.INK),
                                'background': color('#FFFFFF'),
                            }
                        }
                    ],
                },
                'visualContainerObjects': chrome(alt=f'Filter by {label.lower()}'),
            },
        )

    def deneb(s, key, x, y, wd, h, refs, spec, alt, least=None):
        js = lambda o: json.dumps(o, indent=2, ensure_ascii=False)
        flt = None
        if least:
            f, qr, n = field(least[0])
            flt = {
                'name': 'Filter' + uid(s.id + key + 'f') + '0000',
                'field': f,
                'type': 'Advanced',
                'howCreated': 'User',
                'filter': {
                    'Version': 2,
                    'From': [{'Name': 'k', 'Entity': 'Key Measures', 'Type': 0}],
                    'Where': [
                        {
                            'Condition': {
                                'Comparison': {
                                    'ComparisonKind': 2,
                                    'Left': {'Measure': {'Expression': {'SourceRef': {'Source': 'k'}}, 'Property': n}},
                                    'Right': {'Literal': {'Value': f'{least[1]}L'}},
                                }
                            }
                        }
                    ],
                },
            }
        s.add(
            key,
            x,
            y,
            wd,
            h,
            {
                'visualType': DENEB,
                'query': {'queryState': {'dataset': {'projections': [proj(r) for r in refs]}}},
                'objects': {
                    'vega': [
                        {
                            'properties': {
                                'provider': lit('vegaLite'),
                                'version': lit('6.5.0'),
                                'jsonSpec': lit(js(paint(spec))),
                                'jsonConfig': lit(js(paint(specs.CONFIG))),
                                'renderMode': lit('svg'),
                                'enableTooltips': lit(True),
                                'enableContextMenu': lit(True),
                                'enableSelection': lit(False),
                                'enableHighlight': lit(False),
                            }
                        }
                    ],
                    'developer': [{'properties': {'version': lit('2.1.0.0')}}],
                },
                'visualContainerObjects': chrome(None, alt),
            },
            flt,
        )

    def save(s):
        w(
            f'{D}/pages/{s.id}/page.json',
            {
                '$schema': SC + 'definition/page/2.1.0/schema.json',
                'name': s.id,
                'displayName': s.tab + ' (dark)' * MODE['dark'],
                **({'visibility': 'HiddenInViewMode'} if MODE['dark'] else {}),
                'displayOption': 'FitToPage',
                'height': H,
                'width': W,
                'objects': {
                    'background': [
                        {
                            'properties': {
                                'color': color('#E9E8ED'),
                                'image': {
                                    'image': {
                                        'name': lit(BG[s.j]),
                                        'url': {
                                            'expr': {
                                                'ResourcePackageItem': {
                                                    'PackageName': 'RegisteredResources',
                                                    'PackageType': 1,
                                                    'ItemName': BG[s.j],
                                                }
                                            }
                                        },
                                        'scaling': lit('Fit'),
                                    }
                                },
                                'transparency': lit(0),
                            }
                        }
                    ],
                    'outspace': [{'properties': {'color': color('#E9E8ED'), 'transparency': lit(0)}}],
                },
                **(
                    {
                        'visualInteractions': [
                            {'source': s.names[a], 'target': s.names[b], 'type': 'NoFilter'} for a, b in s.no
                        ]
                    }
                    if s.no
                    else {}
                ),
            },
        )


pages = IDS
A, B_, C_, D_, N_, E_ = Z.A, Z.B, Z.C, Z.D, Z.N, (X0, Z.KY, CW, Z.KH)


def build(dark):
    use(dark)
    p = Page(0)
    p.slicer('sector', 906, 150, 'Sector[Sector]', 'Sector', 70)
    p.slicer('type', 1142, 150, 'Accounts Type[Accounts Type]', 'Size', 56)
    p.deneb(
        'kpis',
        *E_,
        [
            '[Companies]',
            '[Share Scored]',
            '[Observed Failure Rate]',
            '[Predicted Failure Rate]',
            '[Model Share at 10%]',
            '[Benchmark Share at 10%]',
            '[Tested AUC]',
            '[Tested AUC Gain]',
            '[Tested Saving]',
            '[Tested Saving Low]',
            '[Tested Saving High]',
        ],
        specs.KPI1,
        'Companies scored, failure rate, failures in the riskiest 10%, ranking score and saving per £100,000',
    )
    p.deneb(
        'trend',
        *A,
        [
            'Failure Trend[Quarter Order]',
            'Failure Trend[Quarter Start]',
            'Sector[Sector]',
            '[Quarterly Failure Rate]',
            '[Quarterly Portfolio Rate]',
            '[Quarterly Sampled Failures]',
        ],
        specs.TREND,
        'Quarterly failure rate for the highest-risk sector against all scored companies, December 2022 to November 2026.',
    )
    p.deneb(
        'sectors',
        *B_,
        [
            'Sector[Sector]',
            '[Observed Failure Rate]',
            '[Predicted Failure Rate]',
            '[Risk vs Portfolio]',
            '[Share of All Failures]',
            '[Sampled Failures]',
        ],
        specs.SECTOR,
        'The six sectors with the highest failure rate, their share of all failures and their multiple of the average.',
        least=('[Sampled Failures]', 30),
    )
    p.deneb(
        'ribbon',
        *C_,
        ['Gains Curve[Model]', 'Gains Curve[Share of Companies]', 'Gains Curve[Share of Failures]'],
        specs.RIBBON,
        'Failures found by the model and by a benchmark without accounts data. The gap at the riskiest 10% is marked.',
    )
    p.deneb(
        'movers',
        *D_,
        [
            'Segment Results[Segment]',
            'Segment Results[Action]',
            'Segment Results[Observed Low]',
            'Segment Results[Observed Rate]',
            'Segment Results[Observed High]',
            'Segment Results[Predicted Rate]',
            'Segment Results[Failures Sampled]',
            '[Portfolio Line]',
        ],
        specs.SEGMENTS,
        'Failure rate and 95% interval for five segments to tighten and three to loosen, against the average.',
    )
    p.deneb('donut', *N_, ['Sector[Sector]', '[Failures]'], specs.DONUT, 'Share of all failures by sector.')
    p.save()

    p = Page(1)
    p.deneb(
        'kpis',
        *E_,
        [
            'Success Tests[Test Order]',
            'Success Tests[What Is Measured]',
            'Success Tests[Test-Year Result]',
            'Success Tests[Needed]',
            'Success Tests[Held]',
            'Success Tests[Estimate]',
            'Success Tests[Low]',
            'Success Tests[High]',
        ],
        specs.KPI2,
        'Five pre-registered tests with results and 95% intervals. All passed.',
    )
    p.deneb(
        'bands',
        *A,
        ['Scored Companies[Risk Band]', '[Predicted Failure Rate]', '[Observed Failure Rate]', '[Sampled Failures]'],
        specs.BANDS,
        'Actual and predicted failure rate for ten risk bands, safest to riskiest, on a log scale.',
    )
    p.deneb(
        'checks',
        *B_,
        [
            'Sensitivity Checks[Check Order]',
            'Sensitivity Checks[Check]',
            'Sensitivity Checks[AUC]',
            'Sensitivity Checks[Saving]',
            'Sensitivity Checks[Saving Low]',
            'Sensitivity Checks[Saving High]',
        ],
        specs.CHECKS,
        'Saving with 95% interval under six checks. The interval includes zero for new companies.',
    )
    p.deneb(
        'coverage',
        *C_,
        ['Coverage[Scoring Status]', '[Coverage Share]', '[Coverage Companies]'],
        specs.COVERAGE,
        'Share of in-scope companies that can be scored.',
    )
    p.deneb(
        'bubble',
        *D_,
        [
            'Sector[Sector]',
            '[Observed Failure Rate]',
            '[Predicted Failure Rate]',
            '[Share of All Failures]',
            '[Sampled Failures]',
        ],
        specs.BUBBLE,
        'Actual against predicted failure rate by sector. Above the line, the model understates risk.',
        least=('[Sampled Failures]', 30),
    )
    p.deneb(
        'found',
        *N_,
        ['Scored Companies[Risk Band]', '[Failures]', '[Sampled Failures]'],
        specs.FOUND,
        'Share of all failures in each tenth of companies, riskiest first.',
    )
    p.save()

    p = Page(2)
    p.slicer('loss', 906, 150, 'Loss Assumption[Loss if Failed]', 'Loss', 60)
    p.slicer('margin', 1142, 150, 'Margin Assumption[Lending Margin]', 'Margin', 56)
    p.deneb(
        'kpis',
        *E_,
        [
            '[Saving per £100k]',
            '[Cost of Lending to All]',
            '[Cut-off Used]',
            '[Loss Used]',
            '[Share Declined]',
            '[Share of Failures Avoided]',
            '[Good Borrowers Declined per Failure Avoided]',
            '[Break-even Ratio]',
        ],
        specs.KPI3,
        'Saving, cut-off, companies declined, failures avoided and good firms declined for each failure avoided',
    )
    p.deneb(
        'curve',
        *A,
        [
            'Tested Cut-off[Tested Cut-off Value]',
            '[Saving at Tested Cut-off]',
            '[Benchmark Saving at Tested Cut-off]',
            '[Cut-off Used]',
            '[Saving per £100k]',
            '[Saving vs Benchmark per £100k]',
        ],
        specs.SAVING,
        'Saving per £100,000 lent at each cut-off, for the model and for a benchmark without accounts data.',
    )
    p.deneb(
        'grid',
        *B_,
        ['Loss Assumption[Loss if Failed]', 'Margin Assumption[Lending Margin]', '[Saving per £100k]'],
        specs.MATRIX,
        'Saving per £100,000 lent for six loss and five margin assumptions. The base case is outlined.',
    )
    p.deneb(
        'cost',
        *C_,
        ['[Cost of Lending to All]', '[Cost with Model]', '[Share of Failures Avoided]'],
        specs.COST,
        'Cost per £100,000 lent, split into missed failures, lost margin and the amount saved.',
    )
    p.deneb(
        'breakeven',
        *D_,
        ['[Good Borrowers Declined per Failure Avoided]', '[Break-even Ratio]'],
        specs.BREAKEVEN,
        'Good borrowers declined for each failure avoided, against the break-even number.',
    )
    p.deneb(
        'waffle',
        *N_,
        ['[Share of Failures Avoided]'],
        specs.WAFFLE,
        'Of every 100 failures, how many the cut-off avoids.',
    )
    p.no = [('loss', 'grid'), ('margin', 'grid')]
    p.save()


build(False)
build(True)
use(False)

theme = {
    'name': 'Distress.json',
    'dataColors': [specs.INK, specs.GRN, '#c3c3c8', '#9cc4bd', '#c93f3f', '#1f7f5c', '#b4b9c2', '#16191f'],
    'foreground': specs.INK,
    'background': '#FFFFFF',
    'tableAccent': specs.INK,
    'textClasses': {
        'label': {'fontFace': 'Segoe UI', 'color': specs.INK},
        'title': {'fontFace': 'Segoe UI Semibold', 'color': specs.INK},
    },
}
base = os.path.basename(sys.argv[2])[:-5]
ver = {'visual': '2.9.0', 'report': '3.3.0', 'page': '2.1.0'}
os.makedirs(R + '/StaticResources/SharedResources/BaseThemes', exist_ok=True)
shutil.copy(sys.argv[2], f'{R}/StaticResources/SharedResources/BaseThemes/{base}.json')
w(R + '/StaticResources/RegisteredResources/Distress.json', theme)
for b in BG:
    shutil.copy(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bg', b),
        f'{R}/StaticResources/RegisteredResources/{b}',
    )
w(
    D + '/report.json',
    {
        '$schema': SC + 'definition/report/3.3.0/schema.json',
        'themeCollection': {
            'baseTheme': {'name': base, 'reportVersionAtImport': ver, 'type': 'SharedResources'},
            'customTheme': {'name': 'Distress.json', 'reportVersionAtImport': ver, 'type': 'RegisteredResources'},
        },
        'publicCustomVisuals': [DENEB],
        'resourcePackages': [
            {
                'name': 'SharedResources',
                'type': 'SharedResources',
                'items': [{'name': base, 'path': f'BaseThemes/{base}.json', 'type': 'BaseTheme'}],
            },
            {
                'name': 'RegisteredResources',
                'type': 'RegisteredResources',
                'items': [
                    {'name': 'Distress.json', 'path': 'Distress.json', 'type': 'CustomTheme'},
                    *[{'name': b, 'path': b, 'type': 'Image'} for b in BG],
                ],
            },
        ],
        'settings': {
            'useStylableVisualContainerHeader': True,
            'exportDataMode': 'AllowSummarized',
            'defaultDrillFilterOtherVisuals': True,
            'useEnhancedTooltips': True,
        },
    },
)
w(D + '/version.json', {'$schema': SC + 'definition/versionMetadata/1.0.0/schema.json', 'version': '2.0.0'})
w(
    D + '/pages/pages.json',
    {'$schema': SC + 'definition/pagesMetadata/1.1.0/schema.json', 'pageOrder': pages, 'activePageName': pages[0]},
)
w(
    R + '/definition.pbir',
    {
        '$schema': SC + 'definitionProperties/2.0.0/schema.json',
        'version': '4.0',
        'datasetReference': {'byPath': {'path': '../Distress.SemanticModel'}},
    },
)
w(
    root + '/Distress.pbip',
    {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json',
        'version': '1.0',
        'artifacts': [{'report': {'path': 'Distress.Report'}}],
        'settings': {'enableAutoRecovery': True},
    },
)
for kind in ('Report', 'SemanticModel'):
    w(
        f'{root}/Distress.{kind}/.platform',
        {
            '$schema': 'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json',
            'metadata': {'type': kind, 'displayName': 'Distress'},
            'config': {'version': '2.0', 'logicalId': str(uuid.uuid5(uuid.NAMESPACE_URL, 'distress-' + kind))},
        },
    )
print('report written')
