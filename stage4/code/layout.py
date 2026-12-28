"""Page geometry shared by the Figma backgrounds, the Power BI pages and the Deneb visuals, so that shapes and live text line up.
`python3 layout.py <dir>` writes an SVG of each page and figma.js, which holds the same shapes for Figma. The PNG files in bg/ are the SVGs rendered at 3x. No text is drawn here.
"""

import sys, json
from theme import paint, use, MODE, CARD, PAGE

W, H, X0, CW, GAP = 1440, 1024, 114, 1288, 14
KH, KW, MW, TW, MH, BW, BH = 116, 248, 830, 444, 360, 420, 334  # number cards, line card, table card, bottom cards
KY, MY, BY = 158, 286, 658
NAV = [('Overview', 122, 80), ('Reliability', 222, 92), ('Decision', 334, 78)]
RAIL = [118, 172, 226]  # top of each page button in the rail
CARDS = (
    [(X0 + i * (KW + 12), KY, KW, KH) for i in range(5)]
    + [(X0, MY, MW, MH), (X0 + MW + GAP, MY, TW, MH)]
    + [(X0 + i * (BW + GAP), BY, BW, BH) for i in range(3)]
)
A, B, C, D, N = CARDS[5:]
TILE_Y, TILE_H, TILE_W = 248, 66, (BW - 44 - 24) / 3
TILES = [(22 + i * (TILE_W + 12), TILE_Y, TILE_W, TILE_H) for i in range(3)]
PILLS = {
    0: [(A, 86), (A, 116), (C, 92)],
    1: [(C, 126)],
    2: [(C, 78), (D, 122)],
}  # card, pill width; a second pill on a card sits to the left
RESET = (1306, 91, 96, 38)
SWITCH = [(1050, 34, 76, 30), (1126, 34, 76, 30)]  # the Light and Dark halves of the colour switch
INK, EDGE, HAIR, GREY = '#242426', '#ebebee', '#ececef', '#f5f5f6'
ICON = {
    'Overview': '<circle cx="6.5" cy="6.5" r="3.5"/><circle cx="17.5" cy="6.5" r="3.5"/><circle cx="6.5" cy="17.5" r="3.5"/><circle cx="17.5" cy="17.5" r="3.5"/>',
    'Reliability': '<path d="M3 3 V18 A3 3 0 0 0 6 21 H21"/><path d="M8 16 V13"/><path d="M12.5 13 V9"/><path d="M17 10 V5"/>',
    'Decision': '<path d="M10 4 A8.5 8.5 0 1 0 20 14"/><path d="M14 3 A7.5 7.5 0 0 1 21 10 H14 Z"/>',
    'Info': '<circle cx="12" cy="12" r="9"/><path d="M12 11 V16.5"/><path d="M12 7.6 V7.7"/>',
    'Reset': '<path d="M4 12 A8 8 0 1 0 6.8 5.9"/><path d="M7 2.5 V6.5 H11"/>',
    'Light': '<circle cx="12" cy="12" r="4"/><path d="M12 3 V5 M12 19 V21 M3 12 H5 M19 12 H21 M5.6 5.6 L7 7 M17 17 L18.4 18.4 M5.6 18.4 L7 17 M17 7 L18.4 5.6"/>',
    'Dark': '<path d="M20 14.5 A8.5 8.5 0 1 1 9.5 4 A7 7 0 0 0 20 14.5 Z"/>',
    'Building': '<path d="M5 21 V5 A2 2 0 0 1 7 3 H14 A2 2 0 0 1 16 5 V21"/><path d="M16 10 H18 A2 2 0 0 1 20 12 V21"/><path d="M3 21 H21"/><path d="M9 8 H12"/><path d="M9 12 H12"/><path d="M9 16 H12"/>',
}


def page(k):
    out = []

    def box(name, x, y, w, h, fill, r=0, stroke=None, sw=1, shadow=0):
        out.append(
            dict(
                name=name,
                x=round(x, 2),
                y=round(y, 2),
                w=round(w, 2),
                h=round(h, 2),
                fill=fill,
                r=r,
                stroke=stroke,
                sw=sw,
                shadow=shadow,
            )
        )

    def icon(key, cx, cy, size, color, sw=1.6):
        out.append(
            dict(
                name=key + ' icon',
                x=cx - size / 2,
                y=cy - size / 2,
                svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{ICON[key]}</svg>',
            )
        )

    box('Backdrop', 0, 0, W, H, '#e9e8ed')
    for x in (240, 480, 720, 960, 1200):
        box('Grid line', x, 0, 1, H, '#dfdfe5')
    for y in (200, 440, 680, 920):
        box('Grid line', 0, y, W, 1, '#dfdfe5')
    box('Frame', 12, 12, W - 24, H - 24, '#f7f7f8', 24, shadow=18)
    box('Main', 96, 20, 1324, H - 40, '#ffffff', 18)
    box('Logo tile', 36, 32, 38, 38, INK, 11, shadow=4)
    for i, (h, c) in enumerate(((18, '#ffffff'), (13, '#c9c9ce'), (8, '#8d8d93'))):
        box('Logo bar', 46 + i * 7, 60 - h, 4.5, h, c, 2)
    box('Rail divider', 36, 82, 38, 1, HAIR)
    for i, (t, _, _) in enumerate(NAV):
        if i == k:
            box('Active page', 34, RAIL[i], 42, 40, INK, 12, '#ffffff', 2, shadow=6)
        icon(t, 55, RAIL[i] + 20, 19, '#ffffff' if i == k else '#8b8b91')
    icon('Info', 55, 972, 19, '#8b8b91')
    box('Header line', 96, 78, 1324, 1, HAIR)
    box('Tab line', 96, 140, 1324, 1, HAIR)
    box('Active tab', NAV[k][1], 139, NAV[k][2], 2, INK, 1)
    box('Colour switch', 1048, 32, 156, 34, GREY, 10)
    on = SWITCH[MODE['dark']]
    box('Colour in use', *on, '#e6e6ea' if MODE['dark'] else '#ffffff', 8, shadow=3)
    for i, t in enumerate(('Light', 'Dark')):
        icon(t, SWITCH[i][0] + 17, 49, 14, INK if i == MODE['dark'] else '#8b8b91', 1.8)
    box('Source tile', 1228, 31, 36, 36, '#f1f1f3', 10)
    icon('Building', 1246, 49, 18, '#55555a', 1.5)
    if k != 1:
        box('Reset button', *RESET, INK, 12)
        icon('Reset', RESET[0] + 23, RESET[1] + 19, 16, '#ffffff', 1.9)
    for c in CARDS:
        box('Card', c[0] + 0.5, c[1] + 0.5, c[2] - 1, c[3] - 1, '#ffffff', 14, EDGE)
    used = {}
    for c, w in PILLS[k]:
        x = used.get(c, c[0] + c[2] - 20) - w
        box('Pill', x, c[1] + 18, w, 24, GREY, 6)
        used[c] = x - 8
    for c in (C,):
        for t in TILES:
            box('Stat tile', c[0] + t[0], c[1] + t[1], t[2], t[3], GREY, 10)
    if MODE['dark']:  # tiles that are black on light turn white on dark, so what sits on them turns dark
        for o in out:
            on_white = (o['name'].split()[0] in (NAV[k][0], 'Reset') and 'svg' in o) or o['name'] == 'Logo bar'
            for a in ('fill', 'stroke', 'svg'):
                if o.get(a):
                    o[a] = (
                        o[a].replace('#ffffff', CARD)
                        if on_white or o['name'] in ('Main', 'Card', 'Active page')
                        else o[a]
                    )
                    o[a] = o[a] if o[a] == CARD else paint(o[a]) if CARD not in o[a] else o[a]
        next(o for o in out if o['name'] == 'Main')['fill'] = PAGE
    return out


def svg(ops):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">'
    for o in ops:
        if 'svg' in o:
            s += f'<g transform="translate({o["x"]} {o["y"]})">{o["svg"]}</g>'
        else:
            s += (
                f'<rect x="{o["x"]}" y="{o["y"]}" width="{o["w"]}" height="{o["h"]}" rx="{o["r"]}" fill="{o["fill"]}"'
                + (f' stroke="{o["stroke"]}" stroke-width="{o["sw"]}"' if o['stroke'] else '')
                + (
                    f' style="filter:drop-shadow(0 {o["shadow"]/4}px {o["shadow"]/2}px rgba(30,30,40,.12))"'
                    if o['shadow']
                    else ''
                )
                + '/>'
            )
    return s + '</svg>'


JS = """const PAGES = %s;
const rgb = h => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255 });
const ids = [];
for (const [i, p] of PAGES.entries()) {
  const f = figma.createFrame(); f.name = p.name; f.resize(%d, %d); f.x = 100 + i * 1560; f.y = 100; f.clipsContent = true; f.fills = [];
  for (const o of p.ops) {
    if (o.svg) { const n = figma.createNodeFromSvg(o.svg); n.name = o.name; f.appendChild(n); n.x = o.x; n.y = o.y; continue; }
    const n = figma.createRectangle(); n.name = o.name; f.appendChild(n); n.x = o.x; n.y = o.y; n.resize(o.w, o.h); n.cornerRadius = o.r; n.fills = [{ type: 'SOLID', color: rgb(o.fill) }];
    if (o.stroke) { n.strokes = [{ type: 'SOLID', color: rgb(o.stroke) }]; n.strokeWeight = o.sw; n.strokeAlign = 'CENTER'; }
    if (o.shadow) n.effects = [{ type: 'DROP_SHADOW', color: { r: .12, g: .12, b: .16, a: .12 }, offset: { x: 0, y: o.shadow / 4 }, radius: o.shadow, spread: 0, visible: true, blendMode: 'NORMAL' }];
  }
  f.exportSettings = [{ format: 'PNG', constraint: { type: 'SCALE', value: 3 } }]; ids.push({ id: f.id, name: f.name, layers: f.children.length });
}
return { createdNodeIds: ids };"""
if __name__ == '__main__':
    out = sys.argv[1]
    P = []
    for dark in (False, True):
        use(dark)
        for k in range(3):
            P.append(page(k))
            open(f"{out}/page{k + 1}{'_dark' * dark}.svg", 'w').write(svg(P[-1]))
    open(f'{out}/figma.js', 'w').write(
        JS
        % (
            json.dumps(
                [
                    {
                        'name': f"{k % 3 + 1} {NAV[k % 3][0]} {'dark' if k > 2 else 'light'}",
                        'ops': [{a: b for a, b in o.items() if b not in (None, 0) or a in 'xyr'} for o in p],
                    }
                    for k, p in enumerate(P)
                ]
            ),
            W,
            H,
        )
    )
