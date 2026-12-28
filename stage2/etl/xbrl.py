"""Read key figures from an iXBRL or XBRL accounts file. Returns values for the latest balance sheet and its comparative.
Figures carrying a breakdown label are ignored, except creditors by maturity. 'Consolidated' and 'Original' are default labels, not breakdowns.
"""

import re

CTX = re.compile(rb'<(?:[\w-]+:)?context\b[^>]*?\bid=["\']([^"\']+)["\'][^>]*>(.*?)</(?:[\w-]+:)?context>', re.S)
END = re.compile(rb'<(?:[\w-]+:)?(?:instant|endDate)[^>]*>\s*(\d{4}-\d\d-\d\d)')
MEM = re.compile(rb'<(?:[\w-]+:)?explicitMember[^>]*>\s*(?:[\w.-]+:)?([\w.-]+)')
IX = re.compile(
    rb'<(?:\w+:)?nonFraction\b([^>]*?)(/?)>(.*?)(?=</(?:\w+:)?nonFraction>|<(?:\w+:)?nonFraction\b|$)', re.S
)
XB = re.compile(rb'<(?:[\w-]+:)?([A-Z]\w+)\b([^>]*\bcontextRef=[^>]*?)>([^<]*)<')
A = lambda n: re.compile(rb'\b' + n + rb'=["\'](?:[\w.-]+:)?([^"\']*)["\']')
NAME, CREF, SIGN, SCALE = A(b'name'), re.compile(rb'\bcontextRef=["\']([^"\']+)["\']'), A(b'sign'), A(b'scale')
DEFAULT = {b'Consolidated', b'Original'}
TAGS = {
    'CurrentAssets': 'current_assets',
    'NetCurrentAssetsLiabilities': 'net_current_assets',
    'CreditorsDueWithinOneYear': 'creditors_1y',
    'CurrentLiabilities': 'creditors_1y',
    'CreditorsDueAfterOneYear': 'creditors_after_1y',
    'NetAssetsLiabilities': 'net_assets',
    'NetAssetsLiabilitiesIncludingPensionAssetLiability': 'net_assets',
    'Equity': 'equity',
    'ShareholderFunds': 'equity',
    'FixedAssets': 'fixed_assets',
    'NoncurrentAssets': 'fixed_assets',
    'TotalAssetsLessCurrentLiabilities': 'total_assets_less_cl',
    'CashBankOnHand': 'cash',
    'CashBankInHand': 'cash',
    'Debtors': 'debtors',
    'TotalInventories': 'stock',
    'StocksInventory': 'stock',
    'CurrentAssetInvestments': 'st_investments',
    'PropertyPlantEquipment': 'tangible',
    'IntangibleAssets': 'intangible',
    'InvestmentProperty': 'investment_property',
    'InvestmentsFixedAssets': 'fa_investments',
    'ProvisionsForLiabilitiesBalanceSheetSubtotal': 'provisions',
    'TaxationIncludingDeferredTaxationBalanceSheetSubtotal': 'provisions',
    'AccruedLiabilitiesNotExpressedWithinCreditorsSubtotal': 'accruals_separate',
    'PrepaymentsAccruedIncomeNotExpressedWithinCurrentAssetSubtotal': 'prepayments_separate',
    'CalledUpShareCapitalNotPaidNotExpressedAsCurrentAsset': 'unpaid_capital',
    'AverageNumberEmployeesDuringPeriod': 'employees',
    'OperatingProfitLoss': 'operating_profit',
    'InterestPayableSimilarChargesFinanceCosts': 'interest',
}
FIELDS = sorted(set(TAGS.values()) | {'creditors_undated'})
FLOW = {'employees', 'operating_profit', 'interest'}


def number(attrs, text):
    v = re.sub(r'<[^>]+>|[\s,£$€]|&#?\w+;', '', text.decode('utf8', 'ignore')).replace('\xa0', '')
    neg = v.startswith('(') and v.endswith(')') or v.startswith('-') and len(v) > 1
    v = v.strip('()').lstrip('-') if re.search(r'\d', v) else v
    if re.fullmatch(r'[-–—]|nil', v, re.I):
        return 0.0
    if not re.fullmatch(r'\d+(\.\d+)?', v):
        return None
    s = SCALE.search(attrs)
    v = float(v) * 10 ** int(s.group(1) or 0) if s and re.fullmatch(rb'-?\d*', s.group(1)) else float(v)
    m = SIGN.search(attrs)
    return -v if neg or (m and m.group(1) == b'-') else v


def read(d):
    ctx = {}
    for i, b in CTX.findall(d):
        e = END.search(b)
        m = {x for x in MEM.findall(b)} - DEFAULT
        if b'typedMember' in b:
            m.add(b'typed')
        ctx[i] = (e.group(1).decode() if e else None, m)
    facts = [(NAME.search(a), CREF.search(a), a, t) for a, _, t in IX.findall(d)]
    facts = [(n.group(1).decode(), c.group(1), a, t) for n, c, a, t in facts if n and c]
    if not facts:
        facts = [(n.decode(), CREF.search(a).group(1), a, t) for n, a, t in XB.findall(d) if CREF.search(a)]
    got = {}
    for n, c, a, t in facts:
        k = TAGS.get(n)
        e, m = ctx.get(c, (None, set()))
        if n == 'Creditors':
            now, later = {b'WithinOneYear', b'CurrentFinancialInstruments'}, {
                b'AfterOneYear',
                b'Non-currentFinancialInstruments',
            }
            k = (
                'creditors_undated'
                if not m
                else 'creditors_1y' if m <= now else 'creditors_after_1y' if m <= later else None
            )
        elif m:
            continue
        if not k or not e:
            continue
        v = number(a, t)
        if v is not None:
            got.setdefault((e, k), v)
    bs = sorted({e for e, k in got if k not in FLOW}, reverse=True)
    cur = bs[0] if bs else None
    prev = (
        next(
            (e for e in bs[1:] if 300 <= (int(cur[:4]) - int(e[:4])) * 365 + (int(cur[5:7]) - int(e[5:7])) * 30 <= 560),
            None,
        )
        if cur
        else None
    )
    return {
        'bs_date': cur,
        'prev_date': prev,
        **{f'{k}': got.get((cur, k)) for k in FIELDS},
        **{f'prev_{k}': got.get((prev, k)) for k in FIELDS},
    }
