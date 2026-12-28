"""Pack the report and model into one Power BI template that opens with a double click. The parts, their names and encodings follow Microsoft's own sample files.
Usage: p09_template.py <project_dir> <model.json from the model library> <data_dir> <out.pbit>"""

import sys, json, zipfile, glob, os, re, base64, zlib

root, model, data, out = sys.argv[1:]
R = root + '/Distress.Report'
u16 = lambda o: (o if isinstance(o, str) else json.dumps(o, ensure_ascii=False, separators=(',', ':'))).encode(
    'utf-16-le'
)
m = json.load(open(model, encoding='utf-8'))
# the packed data must unpack to exactly the exported files
want = {os.path.basename(f)[:-4]: open(f, 'rb').read() for f in glob.glob(data + '/*.csv')}
got = []
for t in m['model']['tables']:
    e = t['partitions'][0]['source']['expression']
    e = '\n'.join(e) if isinstance(e, list) else e
    assert 'File.Contents' not in e and 'DataFolder' not in e, t['name']
    if 'Packed' in e:
        got.append(zlib.decompress(base64.b64decode(''.join(re.findall(r'^\s*"([A-Za-z0-9+/=]+)",?$', e, re.M))), -15))
assert sorted(got) == sorted(want.values()), 'packed data differs from the exported files'
ct = (
    '<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="json" ContentType=""/><Default Extension="png" ContentType=""/>'
    + ''.join(
        f'<Override PartName="/{p}" ContentType="{c}"/>'
        for p, c in (
            ('Version', ''),
            ('DataModelSchema', ''),
            ('DiagramLayout', ''),
            ('Settings', 'application/json'),
            ('Metadata', 'application/json'),
        )
    )
    + '</Types>'
)
view = {
    'ordinal': 0,
    'scrollPosition': {'x': 0, 'y': 0},
    'nodes': [
        {
            'location': {'x': 290 * (i % 5), 'y': 330 * (i // 5)},
            'nodeIndex': t['name'],
            'size': {'height': 300, 'width': 254},
            'zIndex': i,
        }
        for i, t in enumerate(m['model']['tables'])
    ],
    'name': 'All tables',
    'zoomValue': 75,
    'pinKeyFieldsToTop': False,
    'showExtraHeaderInfo': False,
    'hideKeyFieldsWhenCollapsed': False,
    'tablesLocked': False,
}
if os.path.exists(out):
    os.remove(out)
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('Version', u16('1.33'))
    z.writestr('[Content_Types].xml', ct)
    z.writestr('DataModelSchema', u16(json.dumps(m, ensure_ascii=False, indent=2)))
    z.writestr(
        'DiagramLayout',
        u16({'version': '1.1.0', 'diagrams': [view], 'selectedDiagram': 'All tables', 'defaultDiagram': 'All tables'}),
    )
    for f in sorted(
        glob.glob(R + '/StaticResources/**/*', recursive=True) + glob.glob(R + '/definition/**/*', recursive=True)
    ):
        if os.path.isfile(f):
            z.write(f, 'Report/' + os.path.relpath(f, R).replace(os.sep, '/'))
    z.writestr(
        'Settings',
        u16(
            {
                'Version': 4,
                'ReportSettings': {},
                'QueriesSettings': {
                    'TypeDetectionEnabled': False,
                    'RelationshipImportEnabled': False,
                    'Version': '2.140.405.0',
                },
            }
        ),
    )
    z.writestr(
        'Metadata',
        u16(
            {
                'Version': 5,
                'AutoCreatedRelationships': [],
                'FileDescription': 'UK Corporate Distress Early-Warning',
                'CreatedFrom': 'Desktop',
                'CreatedFromRelease': '2026.09',
            }
        ),
    )
print(
    f'template written: {len(got)} tables of data inside, all identical to the exported files; {os.path.getsize(out) / 1e6:.1f} MB'
)
