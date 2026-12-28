"""Draw the weighted master sample fixed in PREREGISTRATION.md section 5.
Usage: s02_draw_sample.py <snapshot.duckdb> <dissolved_cache_dir> <work.db>"""

import sys, json, glob, random, sqlite3, duckdb

snap, cache, work = sys.argv[1:4]
SEED = 20261228
PLAN = {
    'insolvency_status': 12000,
    'dissolved_y1': 9000,
    'dissolved_y2': 9000,
    'dissolved_y3': 9000,
    'dissolved_y4': 9000,
    'active': 10000,
    'strike_off_proposed': 3000,
}
frame = {}
rows = (
    duckdb.connect(snap, read_only=True)
    .execute(
        """
  select CompanyNumber, CompanyStatus, try_strptime(IncorporationDate,'%d/%m/%Y')::date::varchar,
         case CompanyCategory when 'Private Limited Company' then 'ltd' else 'plc' end,
         concat_ws('|', nullif(split_part("SICCode.SicText_1",' - ',1),'None Supplied'), nullif(split_part("SICCode.SicText_2",' - ',1),''),
                   nullif(split_part("SICCode.SicText_3",' - ',1),''), nullif(split_part("SICCode.SicText_4",' - ',1),''))
  from snap where CompanyCategory in ('Private Limited Company','Public Limited Company') and CompanyStatus is not null"""
    )
    .fetchall()
)
for cn, st, inc, ty, sic in rows:
    g = 'active' if st == 'Active' else 'strike_off_proposed' if st.startswith('Active - Prop') else 'insolvency_status'
    frame[cn] = (g, inc, None, ty, sic or '')
restored = both = 0
for f in sorted(glob.glob(cache + '/*.json')):
    for cn, dis, inc, ty, st, sic in json.load(open(f)):
        if st != 'dissolved' or not dis:
            restored += 1
            continue
        if cn in frame and frame[cn][0][:4] != 'diss':
            both += 1  # dissolved after the snapshot was cut: dissolution wins
        y = 1 + (dis > '2023-12-01') + (dis > '2024-12-01') + (dis > '2025-12-01')
        frame[cn] = (f'dissolved_y{y}', inc, dis, ty, sic)
groups = {}
for cn in sorted(frame):
    groups.setdefault(frame[cn][0], []).append(cn)
db = sqlite3.connect(work)
db.executescript("""create table if not exists frame(sampling_group text primary key, n_frame int, n_draw int);
create table if not exists sample(company_number text primary key, sampling_group text, draw_order int, incorporated text, dissolved text,
  company_type text, sic_codes text, keep_if_not_insolvent int, run_order int);""")
out = []
for g, ids in sorted(groups.items()):
    r = random.Random(f'{SEED}-{g}')
    r.shuffle(ids)
    n = PLAN[g]
    db.execute('insert into frame values(?,?,?)', (g, len(ids), n))
    for k, cn in enumerate(ids[:n]):
        keep = 1 if not g.startswith('diss') else int(k % 6 == 0)  # one in six; the order is already random
        out.append([cn, g, k, frame[cn][1], frame[cn][2], frame[cn][3], frame[cn][4], keep])
random.Random(SEED).shuffle(out)
db.executemany('insert into sample values(?,?,?,?,?,?,?,?,?)', [(*x, i) for i, x in enumerate(out)])
db.commit()
print(db.execute('select * from frame').fetchall())
print('sampled', len(out), 'restored, left out', restored, 'in both sources', both)
