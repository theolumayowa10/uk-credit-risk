"""Break the pipeline on purpose, one fault at a time, and confirm the build halts on the right check and leaves no database.
Usage: test_halts.py <small_work.db>"""

import sys, os, shutil, sqlite3, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor

src, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
FAULTS = [  # name, check expected to fail, sql on the store, (file, old, new) in the code, extra arguments
    (
        'a missing insolvency record',
        'DQ01',
        "delete from insolvency where company_number=(select min(company_number) from insolvency)",
        None,
        ['--trial'],
    ),
    (
        'an accounts file altered after download',
        'DQ06',
        "update parsed set parse_status='hash_mismatch' where rowid=1",
        None,
        ['--trial'],
    ),
    ('too few failures', 'DQ14', None, None, []),
    (
        'accounts filed after the date allowed in',
        'LK1',
        None,
        ('rules.py', "lo <= i['date'] < obs", "lo <= i['date']"),
        ['--trial'],
    ),
    (
        'insolvency record passed to the features',
        'LK2',
        None,
        (
            'features.py',
            'def make(parsed, filing, incorporated, sics, obs)',
            'def make(parsed, filing, incorporated, sics, obs, insolvency=None)',
        ),
        ['--trial'],
    ),
    (
        'medians learned from every year',
        'LK3',
        None,
        ('preprocess.py', 'where split=? and is_scored', "where split<>? || 'x' and is_scored"),
        ['--trial'],
    ),
    ('two-year failure window', 'LK4', None, ('rules.py', 'int(obs[:4]) + 1}', 'int(obs[:4]) + 2}'), ['--trial']),
    (
        'already insolvent companies kept',
        'LK5',
        None,
        ('rules.py', 'not (q_start and q_start <= obs)', 'True'),
        ['--trial'],
    ),
    (
        'test outcomes left in the main database',
        'LK6',
        None,
        ('s06_build.py', "test = [k + 1 for", "test = [] and [k + 1 for"),
        ['--trial'],
    ),
]


def run(x):
    name, want, sql, patch, extra = x
    with tempfile.TemporaryDirectory() as t:
        for f in os.listdir(here):
            if f.endswith('.py'):
                shutil.copy(f'{here}/{f}', t)
        shutil.copy(src, f'{t}/w.db')
        if sql:
            d = sqlite3.connect(f'{t}/w.db')
            d.execute(sql)
            d.commit()
            d.close()
        if patch:
            s = open(f'{t}/{patch[0]}').read()
            assert s.count(patch[1]) == 1, (name, 'patch did not apply')
            open(f'{t}/{patch[0]}', 'w').write(s.replace(patch[1], patch[2]))
        r = subprocess.run(
            [sys.executable, f'{t}/s06_build.py', f'{t}/w.db', f'{t}/out', *extra], capture_output=True, text=True
        )
        hit = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]
        left = [f for f in os.listdir(f'{t}/out') if 'duckdb' in f]
        ok = r.returncode != 0 and 'BUILD HALTED' in r.stderr and any(f'| {want} ' in l for l in hit) and not left
        return ok, name, want, [l.split('|')[1].strip()[:6] for l in hit], left, '' if ok else r.stderr[-300:]


with ThreadPoolExecutor(3) as p:
    R = list(p.map(run, FAULTS))
for r in R:
    print('halted as expected' if r[0] else 'DID NOT BEHAVE', *r[1:], sep=' | ')
sys.exit(0 if all(r[0] for r in R) else 1)
