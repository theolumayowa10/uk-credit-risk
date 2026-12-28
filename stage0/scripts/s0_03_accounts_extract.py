"""Stage 0: read every iXBRL file in the daily accounts ZIPs and record which figures are present.
Usage: python -I s0_03_accounts_extract.py <out.csv> <zip> [<zip> ...]
Regex reading, not a full XBRL processor. Feasibility counts only; Stage 2 needs a proper parser.
'cur' = context ending on the balance sheet date in the file name. Totals ignore contexts that carry
a dimension (a breakdown), except creditors, where the maturity member is needed. The 'Consolidated' member is ignored so group accounts are read.
"""

import sys, re, csv, zipfile
from concurrent.futures import ProcessPoolExecutor

CTX = re.compile(rb'<(?:\w+:)?context\b[^>]*?\bid=["\']([^"\']+)["\'][^>]*>(.*?)</(?:\w+:)?context>', re.S)
END = re.compile(rb'<(?:\w+:)?(?:instant|endDate)>\s*(\d{4}-\d\d-\d\d)')
MEM = re.compile(rb'<(?:\w+:)?explicitMember[^>]*>\s*(?:[\w.-]+:)?([\w.-]+)')
NF = re.compile(rb'<ix:nonFraction\b([^>]*?)(/?)>(.*?)(?=</ix:nonFraction>|<ix:nonFraction\b)', re.S)
NN = re.compile(
    rb'<ix:nonNumeric\b([^>]*?\bname=["\'][\w.-]+:(?:EntityDormantTruefalse|AccountsType|AccountsStatusAuditedOrUnaudited|AccountingStandardsApplied|ScopeAccounts)["\'][^>]*?)(/?)>(.*?)(?=</ix:nonNumeric>|$)',
    re.S,
)
A = lambda n: re.compile(rb'\b' + n + rb'=["\']([^"\']*)["\']')
NAME, CREF, SIGN, SCALE = A(b'name'), A(b'contextRef'), A(b'sign'), A(b'scale')
TAG = re.compile(rb'<[^>]+>')
T = {
    'CurrentAssets': 'ca',
    'CashBankOnHand': 'cash',
    'NetCurrentAssetsLiabilities': 'nca',
    'TotalAssetsLessCurrentLiabilities': 'talcl',
    'NetAssetsLiabilities': 'na',
    'Equity': 'eq',
    'FixedAssets': 'fa',
    'AverageNumberEmployeesDuringPeriod': 'emp',
    'TurnoverRevenue': 'turnover',
    'OperatingProfitLoss': 'ebit',
    'ProfitLoss': 'pl',
    'ProfitLossOnOrdinaryActivitiesBeforeTax': 'pbt',
    'InterestPayableSimilarChargesFinanceCosts': 'interest',
    'TotalAssets': 'ta',
    'Creditors': 'cred',
    'Liabilities': 'liab',
}
F = [
    'ca',
    'cash',
    'nca',
    'talcl',
    'na',
    'eq',
    'fa',
    'emp',
    'turnover',
    'ebit',
    'pl',
    'pbt',
    'interest',
    'ta',
    'cred_1y',
    'cred_gt1y',
    'cred_nodim',
    'liab',
]
HEAD = (
    ['zip', 'file', 'company_number', 'bs_date', 'suffix', 'n_facts']
    + ['cur_' + f for f in F]
    + ['prior_' + f for f in F]
    + ['dormant', 'acc_type_dim', 'audit_dim', 'std_dim', 'pl_not_delivered', 'schema']
)
FN = re.compile(r'^Prod\d+_\d+_([A-Z0-9]{8})_(\d{8})(.*)$')


def num(attr, txt):
    t = re.sub(r'[\s,£]', '', TAG.sub(b'', txt).decode('utf8', 'ignore')).replace('\xa0', '')
    if t in ('-', '–', '—', 'nil', 'Nil', 'NIL'):
        t = '0'
    if not re.fullmatch(r'\d+(\.\d+)?', t):
        return None
    s = SCALE.search(attr)
    v = float(t) * 10 ** int(s.group(1) or 0) if s else float(t)
    return -v if SIGN.search(attr) and SIGN.search(attr).group(1) == b'-' else v


def one(d, z, f):
    m = FN.match(f)
    cn, bd, suf = m.groups()
    iso = f'{bd[:4]}-{bd[4:6]}-{bd[6:]}'.encode()
    ctx = {}
    for i, b in CTX.findall(d):
        e = END.search(b)
        ctx[i] = (
            e.group(1) if e else None,
            [m for m in MEM.findall(b) if m != b'Consolidated'] or ([b'typed'] if b'typedMember' in b else []),
        )
    r = {}
    n = 0
    for at, sc, tx in NF.findall(d):
        n += 1
        nm = NAME.search(at)
        cr = CREF.search(at)
        if not nm or not cr or cr.group(1) not in ctx:
            continue
        k = T.get(nm.group(1).split(b':')[-1].decode())
        if not k:
            continue
        e, mem = ctx[cr.group(1)]
        if k == 'cred':
            j = b' '.join(mem)
            k = (
                'cred_1y'
                if b'WithinOneYear' in j
                else 'cred_gt1y' if b'AfterOneYear' in j else 'cred_nodim' if not mem else None
            )
            if k is None or len(mem) > 1:
                continue
        elif mem:
            continue
        if e is None:
            continue
        p = 'cur_' if e == iso else 'prior_' if e < iso else None
        if not p:
            continue
        v = num(at, tx)
        if v is not None:
            r.setdefault(p + k, v)
    x = {}
    for at, sc, tx in NN.findall(d):
        nm = NAME.search(at).group(1).split(b':')[-1].decode()
        cr = CREF.search(at)
        t = TAG.sub(b'', tx).decode('utf8', 'ignore').strip()[:40]
        mem = ctx.get(cr.group(1), (None, []))[1] if cr else []
        x[nm] = t if nm == 'EntityDormantTruefalse' else (mem[0].decode() if mem else t)
    s = re.search(rb'schemaRef[^>]*href=["\']([^"\']+)', d)
    r.update(
        zip=z.split('/')[-1],
        file=f,
        company_number=cn,
        bs_date=iso.decode(),
        suffix=suf,
        n_facts=n,
        dormant=x.get('EntityDormantTruefalse'),
        acc_type_dim=x.get('AccountsType'),
        audit_dim=x.get('AccountsStatusAuditedOrUnaudited'),
        std_dim=x.get('AccountingStandardsApplied'),
        pl_not_delivered=int(
            b'HaveElectedNotToDeliverProfitLossAccount' in d or b'NotPublishingItsOwnProfitLossAccount' in d
        ),
        schema=s.group(1).decode('latin1').split('/')[-1] if s else None,
    )
    return r


def work(a):
    z, i, k = a
    out = []
    with zipfile.ZipFile(z) as f:
        for nme in sorted(x for x in f.namelist() if x.endswith('.html'))[i::k]:
            try:
                out.append(one(f.read(nme), z, nme))
            except Exception as e:
                out.append({'zip': z.split('/')[-1], 'file': nme, 'n_facts': -1, 'schema': 'ERROR ' + repr(e)[:80]})
    return out


if __name__ == '__main__':
    zs = sys.argv[2:]
    with open(sys.argv[1], 'w', newline='') as o, ProcessPoolExecutor(4) as p:
        w = csv.DictWriter(o, HEAD)
        w.writeheader()
        for res in p.map(work, [(z, i, 12) for z in zs for i in range(12)]):
            w.writerows(res)
