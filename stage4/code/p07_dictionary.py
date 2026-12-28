"""Write the data dictionary from the model definition, and check that every exported column is documented. Usage: p07_dictionary.py <data_dir> <out.md>"""

import sys, csv
from model_def import T, REL, M

data, out = sys.argv[1:]
L = [
    '# Data dictionary',
    '',
    'Generated from the same definition as the Power BI model, so the two cannot disagree. "Hidden" fields are used by the model but not shown to report readers.',
    '',
    'Every rate is weighted: each sampled company stands for several on the register. Counts marked "sampled" are not weighted.',
    '',
    '## Tables',
]
for t, (f, desc, hid, cols) in T.items():
    head = next(csv.reader(open(f'{data}/{f}.csv', encoding='utf-8')))
    assert head == [c[0] for c in cols], (t, head)
    L += [
        '',
        f'### {t}',
        '',
        f'{desc} Source file: `{f}.csv`.',
        '',
        '| Column | Source column | Type | Hidden | Meaning |',
        '| --- | --- | --- | --- | --- |',
    ] + [f'| {n} | `{s}` | {ty} | {"Yes" if h or hid else "No"} | {d} |' for s, n, ty, _, d, h, _ in cols]
L += [
    '',
    '## Relationships',
    '',
    'All are one-to-many and filter in one direction.',
    '',
    '| From (many) | To (one) | Key |',
    '| --- | --- | --- |',
] + [f'| {a} | {c} | {b} |' for a, b, c, _ in REL]
L += (
    ['', '## Measures', '']
    + ['| Measure | Group | Meaning |', '| --- | --- | --- |']
    + [f'| {n} | {g[2:]} | {d} |' for n, (g, _, _, d) in M.items()]
)
L += ['', '### Formulas', ''] + [x for n, (_, _, q, _) in M.items() for x in (f'**{n}**', '', '```dax', q, '```', '')]
open(out, 'w', encoding='utf-8').write('\n'.join(L))
print(
    f'dictionary: {len(T)} tables, {sum(len(v[3]) for v in T.values())} columns, {len(M)} measures; all export headers match'
)
