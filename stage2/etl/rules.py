"""Definitions fixed in PREREGISTRATION.md, in one place so that every script uses the same ones."""

import json

OBS_DATES = {'2022-12-01': 'train', '2023-12-01': 'train', '2024-12-01': 'validation', '2025-12-01': 'test'}
QUALIFYING = {
    'compulsory-liquidation',
    'creditors-voluntary-liquidation',
    'in-administration',
    'administration-order',
    'corporate-voluntary-arrangement',
    'administrative-receiver',
    'receivership',
}
LIQUIDATION = {'compulsory-liquidation', 'creditors-voluntary-liquidation'}
START_DATES = {
    'wound-up-on',
    'ordered-to-wind-up-on',
    'administration-started-on',
    'voluntary-arrangement-started-on',
    'instrumented-on',
}
SOLVENT_DATES = START_DATES | {'declaration-solvent-on'}


def _first(body, types, dates):
    if not body:
        return None
    d = [
        x['date']
        for c in json.loads(body).get('cases', [])
        if c.get('type') in types
        for x in c.get('dates', [])
        if x.get('type') in dates and x.get('date')
    ]
    return min(d) if d else None


def qualifying_start(body):
    return _first(body, QUALIFYING, START_DATES)


def liquidation_start(body):
    return _first(body, LIQUIDATION, START_DATES)


def solvent_start(body):
    return _first(body, {'members-voluntary-liquidation'}, SOLVENT_DATES)


def undated_qualifying(body):
    return (
        bool(body)
        and any(c.get('type') in QUALIFYING for c in json.loads(body).get('cases', []))
        and qualifying_start(body) is None
    )


def window_end(obs):
    return f'{int(obs[:4]) + 1}{obs[4:]}'


def outcome(start, obs):
    return int(bool(start) and obs < start <= window_end(obs))


def in_scope(obs, incorporated, dissolved, q_start, s_start):
    return (
        bool(incorporated)
        and incorporated <= obs
        and not (dissolved and dissolved <= obs)
        and not (q_start and q_start <= obs)
        and not (s_start and s_start <= obs)
    )


def is_accounts(desc):
    return (desc or '').startswith(('accounts-with', 'accounts-amended-with'))


def latest_accounts(items, obs):
    """Latest accounts filed before obs and within the 24 months before it, or None."""
    lo = f'{int(obs[:4]) - 2}{obs[4:]}'
    x = [i for i in items if is_accounts(i['description']) and lo <= i['date'] < obs]
    return max(x, key=lambda i: (i['date'], i['made_up'] or '')) if x else None


def is_dormant(desc):
    return 'dormant' in (desc or '')


def finance_or_dormant_sic(sics):
    s = [x for x in (sics or '').split('|') if x]
    return bool(s) and (s[0][:2] in ('64', '65', '66') or set(s) == {'99999'})
