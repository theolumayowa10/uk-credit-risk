"""Turn tagged figures into a balance sheet whose signs have been checked. See PREREGISTRATION.md section 6."""

TOL = 2.0
near = lambda a, b: a is not None and b is not None and abs(a - b) <= TOL


def tidy(r, p=''):
    """r holds the parsed columns; p is '' for the current year or 'prev_' for the comparative."""
    g = lambda k: r.get(p + k)
    flags = []
    parts = [g(k) for k in ('cash', 'debtors', 'stock', 'st_investments')]
    ca = g('current_assets')
    if ca is None and any(x is not None for x in parts):
        ca = sum(x for x in parts if x is not None)
        flags.append('current_assets_from_parts')
    nca, talcl, fa, cl = g('net_current_assets'), g('total_assets_less_cl'), g('fixed_assets'), g('creditors_1y')
    if cl is None and g('creditors_undated') is not None and g('creditors_after_1y') is None:
        cl = g('creditors_undated')
    if ca is not None and cl is not None:
        if not (cl < 0 and near(ca - cl, nca)):
            cl = abs(cl)  # a negative creditor is kept only if the sheet adds up that way
        wc = ca - cl
        if nca is not None and not near(wc, nca):
            flags.append('working_capital_sign_wrong' if near(-wc, nca) else 'working_capital_differs')
    elif ca is not None and nca is not None:  # creditors missing: work back from net current assets
        wc = nca
        if talcl is not None and not near(talcl - (fa or 0), nca) and near(talcl - (fa or 0), -nca):
            wc = -nca
            flags.append('working_capital_sign_wrong')
        elif talcl is None or not near(talcl - (fa or 0), nca):
            flags.append('working_capital_unchecked')
        cl = ca - wc
    else:
        wc = None
    if fa is None:
        fa = talcl - wc if talcl is not None and wc is not None and talcl - wc > TOL else 0.0
    ta = ca + fa if ca is not None else None
    na = g('net_assets') if g('net_assets') is not None else g('equity')
    if na is not None and wc is not None:
        # every combination of the smaller lines, because filers differ on whether a subtotal already includes them
        small = [
            (1, g('prepayments_separate')),
            (-1, g('accruals_separate')),
            (-1, g('provisions')),
            (1, g('unpaid_capital')),
        ]
        small = [q * abs(v) for q, v in small if v]
        base = [x for x in (wc + fa, talcl, -talcl if talcl is not None else None, (nca or 0) + fa) if x is not None]
        later = abs(g('creditors_after_1y') or 0)
        sums = [
            b - l + sum(v for i, v in enumerate(small) if m >> i & 1)
            for b in base
            for l in {0, later}
            for m in range(1 << len(small))
        ]
        if (
            near(na, 0)
            or any(near(na, e) for e in sums)
            and not (
                'working_capital_sign_wrong' in flags
                and any(near(-na, e) for e in sums[: len({0, later}) << len(small)])
            )
        ):
            pass
        else:
            e = wc + fa - later + sum(small)
            if near(-na, e) or any(near(-na, x) for x in sums[: len({0, later}) << len(small)]):
                na = -na
                flags.append('net_assets_sign_wrong')
            elif abs(na - e) > max(TOL, 0.05 * abs(ta)):
                flags.append('net_assets_do_not_reconcile')
    return {
        'current_assets': ca,
        'creditors_1y': cl,
        'working_capital': wc,
        'fixed_assets': fa,
        'total_assets': ta,
        'net_assets': na,
        'cash': g('cash'),
        'employees': g('employees'),
        'flags': '|'.join(flags),
    }
