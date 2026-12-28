"""Repeat trial (Stage 0c): frozen measure and pass mark, see REPEAT_PROTOCOL.md.
Usage: t05_analyse.py <failed_log.csv> <failed_docs> <survivor_log.csv> <survivor_docs> <out_prefix>  |  --check <docs>
"""

import sys, re, csv, json, os, math, collections, datetime as D

CTX = re.compile(rb'<(?:[\w-]+:)?context\b[^>]*?\bid=["\']([^"\']+)["\'][^>]*>(.*?)</(?:[\w-]+:)?context>', re.S)
END = re.compile(rb'<(?:[\w-]+:)?(?:instant|endDate)[^>]*>\s*(\d{4}-\d\d-\d\d)')
MEM = re.compile(rb'<(?:[\w-]+:)?explicitMember[^>]*>\s*(?:[\w.-]+:)?([\w.-]+)')
IX = re.compile(
    rb'<(?:\w+:)?nonFraction\b([^>]*?)(/?)>(.*?)(?=</(?:\w+:)?nonFraction>|<(?:\w+:)?nonFraction\b|$)', re.S
)
XB = re.compile(rb'<(?:[\w-]+:)?([A-Z]\w+)\b([^>]*\bcontextRef=[^>]*?)>([^<]*)<')
NM = re.compile(rb'\bname=["\'](?:[\w.-]+:)?([\w.-]+)["\']')
CR = re.compile(rb'\bcontextRef=["\']([^"\']+)["\']')
G = {
    'CurrentAssets': 'ca',
    'NetCurrentAssetsLiabilities': 'st',
    'CreditorsDueWithinOneYear': 'st',
    'CurrentLiabilities': 'st',
    'Creditors': 'cr',
    'NetAssetsLiabilities': 'na',
    'NetAssetsLiabilitiesIncludingPensionAssetLiability': 'na',
    'Equity': 'na',
    'ShareholderFunds': 'na',
}


def _use(d, G):
    ctx = {}
    for i, b in CTX.findall(d):
        e = END.search(b)
        m = [x for x in MEM.findall(b) if x not in (b'Consolidated', b'Original')] or (
            [b'typed'] if b'typedMember' in b else []
        )
        ctx[i] = (e and e.group(1), m)
    F = [(n.group(1), c.group(1), t) for a, _, t in IX.findall(d) if (n := NM.search(a)) and (c := CR.search(a))] or [
        (n, c.group(1), t) for n, a, t in XB.findall(d) if (c := CR.search(a))
    ]
    got = collections.defaultdict(set)
    for n, c, t in F:
        k = G.get(n.decode())
        e, m = ctx.get(c, (None, None))
        if not k or not e:
            continue
        if k == 'cr':
            if m and not (b'WithinOneYear' in m and set(m) <= {b'WithinOneYear', b'CurrentFinancialInstruments'}):
                continue
            k = 'st'
        elif m:
            continue
        v = re.sub(r'<[^>]+>|[\s,£()]|&#?\w+;', '', t.decode('utf8', 'ignore')).replace('\xa0', '')
        if re.fullmatch(r'\d+(\.\d+)?|[-–—]|nil', v, re.I):
            got[k].add(e)
    al = set().union(*got.values()) if got else set()
    if not al:
        return False, 'no key figures'
    L = max(al)
    mis = [k for k in ('ca', 'st', 'na') if L not in got[k]]
    return (not mis), 'missing ' + '+'.join(mis) if mis else 'ok'


PARTS = dict(G, CashBankOnHand='ca', Debtors='ca', TotalInventories='ca', CurrentAssetInvestments='ca')


def usable(d):
    ok, w = _use(d, G)
    if ok:
        return ok, w
    ok2, _ = _use(d, PARTS)
    return (True, 'ok, current assets from parts') if ok2 else (False, w)


def load(log, docs):
    R = []
    for r in csv.DictReader(open(log)):
        if r['result'] != 'eligible' or len(R) >= 600:
            continue
        b = f"{docs}/{r['company_number']}"
        j = json.load(open(b + '.json'))
        ok, why = usable(open(b + '.doc', 'rb').read()) if j['status'] == 'tagged' else (False, j['status'])
        R.append({**r, 'status': j['status'], 'recovered': ok, 'why': why})
    return R


def wil(x, n, z=1.959964):
    p = x / n
    q = 1 + z * z / n
    c = (p + z * z / 2 / n) / q
    h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / q
    return p, c - h, c + h


def gap(a, n, b, m):
    p, l, u = wil(a, n)
    q, k, v = wil(b, m)
    d = p - q
    return d, d - math.hypot(p - l, v - q), d + math.hypot(u - p, q - k)


if sys.argv[1] == '--check':
    c = collections.Counter()
    for f in sorted(os.listdir(sys.argv[2])):
        if f.endswith(('.doc', '.html')):
            ok, w = usable(open(f'{sys.argv[2]}/{f}', 'rb').read())
            c[w] += 1
            if not ok:
                print(f, w)
    print(c)
    sys.exit()
if __name__ == '__main__':
    fl, fd, sl, sd, out = sys.argv[1:6]
    A, B = load(fl, fd), load(sl, sd)
    O = {}
    a, b = sum(r['recovered'] for r in A), sum(r['recovered'] for r in B)
    O['failed'] = dict(n=len(A), recovered=a, rate_ci=wil(a, len(A)))
    O['survivors'] = dict(n=len(B), recovered=b, rate_ci=wil(b, len(B)))
    O['gap_ci'] = d = gap(a, len(A), b, len(B))
    p, l, u = wil(a, len(A))
    O['verdict'] = (
        'PASS'
        if d[1] > -0.1 and d[2] < 0.1 and p >= 0.5
        else 'STOP' if d[1] > 0.1 or d[2] < -0.1 or u < 0.5 else 'INCONCLUSIVE'
    )
    if min(len(A), len(B)) < 600:
        O['verdict'] = 'INCOMPLETE SAMPLE (' + O['verdict'] + ')'
    O['why'] = {k: collections.Counter(r['why'] for r in R).most_common() for k, R in (('failed', A), ('survivors', B))}
    O['draw_results'] = {
        k: collections.Counter(r['result'] for r in csv.DictReader(open(x)))
        for k, x in (('failed', fl), ('survivors', sl))
    }

    def by(fn):
        t = {}
        for k, R in (('failed', A), ('survivors', B)):
            for r in R:
                x = t.setdefault(fn(r), {}).setdefault(k, [0, 0])
                x[0] += r['recovered']
                x[1] += 1
        return dict(sorted(t.items()))

    O['by_accounts_type'] = by(lambda r: r['acc_desc'].replace('accounts-with-accounts-type-', ''))
    O['by_filing_year'] = by(lambda r: r['acc_date'][:4])
    O['by_ref_year'] = by(lambda r: r['ref_date'][:4])
    m = sorted((D.date.fromisoformat(r['ref_date']) - D.date.fromisoformat(r['acc_date'])).days / 30.44 for r in A)
    O['months_filing_to_insolvency'] = {
        k: round(m[int(q * (len(m) - 1))], 1) for k, q in (('p10', 0.1), ('median', 0.5), ('p90', 0.9))
    }
    json.dump(O, open(out + '.json', 'w'), indent=1)
    for k, R in (('failed', A), ('survivors', B)):
        w = csv.DictWriter(open(f'{out}_{k}.csv', 'w', newline=''), R[0].keys())
        w.writeheader()
        w.writerows(R)
    print(json.dumps(O, indent=1))
