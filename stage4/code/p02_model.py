"""Write the semantic model as TMDL. Usage: p02_model.py <project_dir>"""

import sys, os, json, zlib, base64
from model_def import T, REL, M

# With a data folder as second argument, the CSV files are packed inside the model, so that the report refreshes on any computer with nothing to set.
inside = sys.argv[2] if len(sys.argv) > 2 else None


def source(csv, pad):
    if not inside:
        return [
            f'{pad}Source = Csv.Document(File.Contents(DataFolder & "\\{csv}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),'
        ]
    z = zlib.compressobj(9, zlib.DEFLATED, -15)
    b = base64.b64encode(z.compress(open(f'{inside}/{csv}.csv', 'rb').read()) + z.flush()).decode()
    part = [b[i : i + 8000] for i in range(0, len(b), 8000)]
    return [
        f'{pad}Packed = Text.Combine({{',
        *[f'{pad}    "{x}"' + (',' if i < len(part) - 1 else '') for i, x in enumerate(part)],
        f'{pad}}}),',
        f'{pad}Source = Csv.Document(Binary.Decompress(Binary.FromText(Packed, BinaryEncoding.Base64), Compression.Deflate), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
    ]


root = sys.argv[1] + '/Distress.SemanticModel'
d = root + '/definition'
os.makedirs(d + '/tables', exist_ok=True)
os.makedirs(d + '/roles', exist_ok=True)


def w(p, s):
    open(p, 'w', encoding='utf-8', newline='\n').write(s)


q = lambda n: n if n.replace('_', '').isalnum() and n.isascii() else "'" + n.replace("'", "''") + "'"
MT = {'int64': 'Int64.Type', 'double': 'type number', 'string': 'type text', 'dateTime': 'type date'}
for t, (csv, desc, hidden, cols) in T.items():
    L = [f'/// {desc}', f'table {q(t)}'] + (['\tisHidden'] if hidden else []) + ['']
    for src, n, ty, fmt, cd, hid, sort in cols:
        L += (
            [f'\t/// {cd}', f'\tcolumn {q(n)}', f'\t\tdataType: {ty}']
            + (['\t\tisHidden'] if hid else [])
            + ([f'\t\tformatString: {fmt}'] if fmt else [])
            + ['\t\tsummarizeBy: none', f'\t\tsourceColumn: {n}']
            + ([f'\t\tsortByColumn: {q(sort)}'] if sort else [])
            + ['']
        )
    types = ', '.join(f'{{"{s}", {MT[ty]}}}' for s, n, ty, *_ in cols)
    names = ', '.join(f'{{"{s}", "{n}"}}' for s, n, *_ in cols)
    src = ', '.join(f'"{s}"' for s, *_ in cols)
    L += [
        f'\tpartition {q(t)} = m',
        '\t\tmode: import',
        '\t\tsource =',
        '\t\t\t\tlet',
        *source(csv, '\t\t\t\t    '),
        '\t\t\t\t    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),',
        f'\t\t\t\t    Blanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, {{{src}}}),',
        f'\t\t\t\t    Typed = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US"),',
        f'\t\t\t\t    Named = Table.RenameColumns(Typed, {{{names}}})',
        '\t\t\t\tin',
        '\t\t\t\t    Named',
        '',
    ]
    w(f'{d}/tables/{t}.tmdl', '\n'.join(L))
L = ['/// Holds the measures. It has no data of its own.', 'table \'Key Measures\'', '']
for n, (folder, fmt, dax, desc) in M.items():
    L += (
        [f'\t/// {desc}']
        + (
            [f'\tmeasure {q(n)} = {dax}']
            if '\n' not in dax
            else [f'\tmeasure {q(n)} =', *('\t\t\t' + x for x in dax.split('\n'))]
        )
        + [f'\t\tformatString: {fmt}', f'\t\tdisplayFolder: {folder}', '']
    )
L += [
    '\t/// Placeholder column.',
    '\tcolumn Placeholder',
    '\t\tdataType: string',
    '\t\tisHidden',
    '\t\tsummarizeBy: none',
    '\t\tsourceColumn: Placeholder',
    '',
    '\tpartition \'Key Measures\' = m',
    '\t\tmode: import',
    '\t\tsource = #table(type table [Placeholder = text], {})',
    '',
]
w(d + '/tables/Key Measures.tmdl', '\n'.join(L))
if not inside:
    w(
        d + '/expressions.tmdl',
        '/// Folder that holds the exported CSV files, without a final backslash.\nexpression DataFolder = "C:\\Distress\\data" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n',
    )
w(
    d + '/relationships.tmdl',
    '\n'.join(
        f"relationship '{a} to {c}'\n\tfromColumn: {q(a)}.{q(b)}\n\ttoColumn: {q(c)}.{q(e)}\n" for a, b, c, e in REL
    ),
)
w(
    d + '/roles/Portfolio view.tmdl',
    "/// Head of credit risk and model validation. Sees every sector.\nrole 'Portfolio view'\n\tmodelPermission: read\n",
)
w(
    d + '/roles/Sector lead.tmdl',
    """/// Sees only the sectors listed against their sign-in address in Sector Access.
role 'Sector lead'
	modelPermission: read

	tablePermission Sector =
			Sector[Sector Code]
			    IN CALCULATETABLE (
			        VALUES ( 'Sector Access'[Sector Code] ),
			        'Sector Access'[User Email] = USERPRINCIPALNAME ()
			    )

	tablePermission 'Sector Access' = 'Sector Access'[User Email] = USERPRINCIPALNAME ()
""",
)
w(d + '/database.tmdl', 'database Distress\n\tcompatibilityLevel: 1601\n')
w(
    d + '/model.tmdl',
    'model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\n\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n'
    + '\n'.join(f'ref table {q(t)}' for t in ['Key Measures', *T])
    + "\n\nref role 'Portfolio view'\nref role 'Sector lead'\n",
)
w(
    root + '/definition.pbism',
    json.dumps(
        {
            '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json',
            'version': '4.2',
            'settings': {},
        },
        indent=2,
    ),
)
print('model written')
