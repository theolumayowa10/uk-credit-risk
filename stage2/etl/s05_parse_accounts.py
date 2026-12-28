"""Read every fetched accounts file into rows of key figures. Usage: s05_parse_accounts.py <work.db> <docs_dir>"""

import sys, sqlite3, gzip, hashlib
from concurrent.futures import ProcessPoolExecutor
import xbrl

work, docs = sys.argv[1:3]
COLS = ['bs_date', 'prev_date', *xbrl.FIELDS, *('prev_' + k for k in xbrl.FIELDS)]


def one(a):
    d, sha = a
    try:
        b = gzip.open(f'{docs}/{d}.gz').read()
        if hashlib.sha256(b).hexdigest() != sha:
            return (d, 'hash_mismatch', *[None] * len(COLS))
        r = xbrl.read(b)
        return (d, 'ok', *[r[c] for c in COLS])
    except Exception as e:
        return (d, 'error ' + type(e).__name__, *[None] * len(COLS))


if __name__ == '__main__':
    db = sqlite3.connect(work, timeout=60)
    db.execute(f"create table if not exists parsed(doc_id text primary key, parse_status text, {', '.join(COLS)})")
    todo = db.execute(
        "select doc_id, sha256 from document where status='tagged' and doc_id not in (select doc_id from parsed)"
    ).fetchall()
    with ProcessPoolExecutor(4) as p:
        db.executemany(f"insert into parsed values({','.join('?' * (len(COLS) + 2))})", p.map(one, todo, chunksize=100))
    db.commit()
    print(len(todo), db.execute('select parse_status, count(*) from parsed group by 1').fetchall())
