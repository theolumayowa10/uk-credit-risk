"""Check every report file against Microsoft's published JSON schemas (local clone). Usage: p04_schema_check.py <project_dir> <schema_clone>"""

import sys, json, glob, os
from jsonschema import Draft7Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

root, clone = sys.argv[1:]
H = 'https://developer.microsoft.com/json-schemas/'


def get(uri):
    return Resource.from_contents(
        json.load(open(clone + '/' + uri.removeprefix(H).split('#')[0], encoding='utf-8-sig')),
        default_specification=DRAFT7,
    )


reg = Registry(retrieve=get)
bad = n = 0
for f in sorted(glob.glob(root + '/**/*', recursive=True) + glob.glob(root + '/*/.platform')):
    if (
        not os.path.isfile(f)
        or not f.endswith(('.json', '.pbip', '.pbir', '.pbism', '.platform'))
        or 'StaticResources' in f
    ):
        continue
    o = json.load(open(f))
    n += 1
    for e in Draft7Validator(get(o['$schema']).contents | {'$id': o['$schema']}, registry=reg).iter_errors(o):
        bad += 1
        print(os.path.relpath(f, root), '/'.join(map(str, e.path)), e.message[:300])
print(f'{n} files checked, {bad} schema errors')
sys.exit(bad > 0)
