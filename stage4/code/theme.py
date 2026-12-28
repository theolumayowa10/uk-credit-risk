"""Light and dark colours. The specifications and layout are written in the light colours; after use(True), paint() swaps each one.
Two whites are kept apart by case: '#FFFFFF' is the card surface and turns dark, '#ffffff' is lettering on a coloured or dark shape and stays white.
In the same way '#1F9A52' is a green label with white lettering, which keeps its colour."""

import re

MODE = {'dark': False}


def use(dark):
    MODE['dark'] = dark


CARD, PAGE, INK = '#1d1d21', '#151518', '#f3f3f6'  # card, the page behind the cards, lettering
SWAP = {
    '#FFFFFF': CARD,
    '#18181b': INK,
    '#242426': INK,
    '#2f2f33': '#e6e6ea',
    '#77777e': '#9d9da6',
    '#ebebee': '#2c2c32',
    '#efeff1': '#2c2c32',
    '#f5f5f6': '#27272c',  # surface, lettering, edges, tiles
    '#1f9a52': '#2fb768',
    '#2a8c56': '#4cc684',
    '#e9f5ee': '#17301f',
    '#cb4343': '#f07171',
    '#fdecec': '#3b1e20',  # good and bad
    '#d7d7da': '#4b4b52',
    '#57575b': '#4d4d55',
    '#37373a': '#36363d',
    '#4a4a4e': '#c9c9cf',
    '#a9a9ad': '#77777f',  # marker and callout
    '#ededf0': '#323238',
    '#e9e9ec': '#303036',
    '#d9d9de': '#4c4c54',
    '#bfe3cd': '#245c3c',
    '#d0d0d6': '#6c6c76',
    '#d3d3d8': '#6c6c76',
    '#a3a3aa': '#85858e',
    '#8d8d93': '#85858e',
    '#f3f8f5': '#1f2b24',
    '#2a9a5c': '#23874f',
    '#cfcfd5': '#55555e',
    '#e0e0e4': '#3f3f47',
    '#f1f2f2': '#29292e',
    '#dcdce0': '#5a5a63',
    '#3a3a3e': '#dcdce1',
    '#1f1f22': '#f1f1f4',
    '#3f3f44': '#d0d0d6',
    '#5e5e65': '#ababb3',
    '#7d7d85': '#8a8a93',
    '#9a9aa2': '#6f6f78',
    '#b2b2b9': '#5b5b63',
    '#c6c6cc': '#4a4a52',
    '#d6d6db': '#3d3d44',
    '#e2e2e6': '#323238',
    '#2c2c30': '#d9d9de',
    '#c3c3c8': '#6e6e78',
    '#ececef': '#303036',
    '#dfdfe3': '#45454d',
    '#a9d8bd': '#2f7d52',
    '#f3b6b6': '#7d3b3e',
    '#e6e6ea': '#3a3a41',
    '#9cc4bd': '#5d8f86',
    '#c93f3f': '#f07171',
    '#1f7f5c': '#4cc684',
    '#b4b9c2': '#7d828c',
    '#16191f': '#d9d9de',  # Power BI theme extras
    '#c9c9ce': '#5c5c65',  # logo bar
    '#e9e8ed': '#0e0e10',
    '#E9E8ED': '#0E0E10',
    '#dfdfe5': '#18181b',
    '#f7f7f8': '#141416',
    '#f1f1f3': '#27272c',
    '#55555a': '#c9c9cf',
    '#8b8b91': '#8d8d96',
}
SAME = {
    '#ffffff',
    '#1F9A52',
    '#c9c9cd',
    '#b9b9be',
    '#7a45d6',
    '#f0a63a',
    '#6a3fc4',
    '#1690d0',
    '#35c3c6',
    '#e2694f',
    '#d2559b',
    '#5b6b8c',
    '#2f6fe0',
    '#2aa36b',
    '#e0576a',
    '#8a7a5c',
}


def paint(o):
    """Recolour a string, or every string inside a list or dictionary"""
    if not MODE['dark']:
        return o
    if isinstance(o, dict):
        return {k: paint(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return type(o)(paint(v) for v in o)
    if not isinstance(o, str):
        return o

    def one(m):
        c = m[0]
        assert c in SWAP or c in SAME, f'no dark colour for {c}'
        return SWAP.get(c, c)

    return re.sub(r'#[0-9a-fA-F]{6}\b', one, o)
