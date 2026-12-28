"""Gör om docs/ref/inre/<id>.json (vad vi vet om hotellens insidor) till src/world/inrerest.ts.
Hotellen mitt på the Strip är skrivna för hand i inrelook.ts; de här får sina färger, golv, väggar, tak och lampor från uppgifterna. SPEC längst ner är handskrivna tillägg."""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
HAND = set(re.findall(r"^  (\w+): \{", open(f'{ROOT}/src/world/inrelook.ts').read(), re.M))
def txt(v): return '' if v is None else v.lower() if isinstance(v, str) else json.dumps(v).lower()
def hexs(v): return re.findall(r'#([0-9a-fA-F]{6})', json.dumps(v or {}))
def rgb(h): return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def hx(c): return ''.join('%02x' % max(0, min(255, round(q))) for q in c)
def lum(h): r, g, b = rgb(h); return .3 * r + .59 * g + .11 * b
def mix(a, b, t): return hx([p + (q - p) * t for p, q in zip(rgb(a), rgb(b))])
def four(c, base='8a7a64'):
    c = list(dict.fromkeys(x.lower() for x in c))[:4] or [base]
    while len(c) < 4: c.append(mix(c[0], c[1], .5) if len(c) == 2 else mix(c[-1], 'ffffff' if lum(c[-1]) < 120 else '000000', .28))
    return c
def has(s, *w): return any(x in s for x in w)
def pick(s, rules, d):
    for keys, v in rules:
        if has(s, *keys): return v
    return d
CARPET = [(('leopard',), 'leaf'), (('tropical', 'leaf', 'leaves', 'agave', 'palm'), 'leaf'), (('victorian', 'scroll', 'acanthus', 'vine'), 'vine'), (('floral', 'flower'), 'flora'), (('deco fan', 'fans'), 'fans'), (('retro curve', 'overlapping', 'mid-century'), 'loops'), (('deco', 'geometric', 'sevens', 'labels'), 'shard'), (('ribbon', 'wave', 'organic', 'flowing', 'desert', 'layers', 'river'), 'flow'), (('swirl', 'mardi'), 'swirl'), (('medallion', 'western', 'rug', 'persian'), 'medal'), (('dot', 'tonal', 'plain', 'speck', 'texture'), 'speck'), (('stripe', 'band'), 'stripe')]
def floor(o):
    s, c = txt(o), four(hexs(o)); f = ' '.join(c)
    if has(s, 'parquet', 'hardwood', 'wood-look'): return f'oak:{c[0]}:.3:0:2'
    if has(s, 'concrete'): return f'concrete:{c[0]}:.35:0:3'
    if has(s, 'terrazzo'): return f'terrazzo:{f}:.12'
    if has(s, 'flagstone', 'slate', 'irregular'): return f'ashlar:{f}:.4'
    if has(s, 'black-and-white', 'black diamond', 'red diamond', 'diagonal', 'diamond'): return f'check:{f}:.09:0:.9'
    if has(s, 'medallion'): return f'medal:{f}:.09'
    if has(s, 'curv', 'sweep', 'wave'): return f'swirl:{f}:.09'
    if has(s, 'mosaic', 'patterned', 'terracotta', 'inlay'): return f'moroc:{f}:.14:0:1.2'
    if has(s, 'border', 'inlaid', 'inset', 'band'): return f'grid:{f}:.09'
    return f'bigtiles:{c[0]}:.14:0:2.4'
def wall(o):
    s, c = txt(o), four(hexs(o)); a = c[0]
    if has(s, 'velvet', 'flock'): return f'damask:{a}:.8'
    if has(s, 'brick'): return f'brick:{a}:.8:0:2'
    if has(s, 'mural'): return f'mural:{" ".join(c)}:.7:.06:2'
    if has(s, 'shard'): return f'plain:{a}:.55'
    if has(s, 'slat'): return f'slats:{" ".join(c)}:.5'
    if has(s, 'split-face', 'stacked', 'rough'): return f'ashlar:{" ".join(c)}:.85'
    if has(s, 'sandstone', 'travertine'): return f'sandstone:{a}:.7:0:3'
    if has(s, 'stone') and not has(s, 'plaster', 'painted'): return f'bigtiles:{a}:.35:0:2.6'
    if has(s, 'wallpaper', 'textured'): return f'damask:{a}:.7'
    if has(s, 'dark wood', 'wood panels', 'walnut', 'mahogany') and lum(a) < 110: return f'panel:{a}:.4'
    if has(s, 'black gloss'): return f'plain:{a}:.12:0:1:.4'
    return f'plaster:{a}:.7:0:3'
def cols(s, metal, low, stone):
    s = s.lower(); m = f'plain:{metal}:.24:0:1:.95'
    if not s or s.startswith('none') or s.startswith('few, slanted'): return None
    if has(s, 'log', 'timber', 'turned wood', 'wood post'): return ['round', "oak:7a5434:.6:0:2", m, .3, 'sides', 7.4, 7]
    if has(s, 'cast-iron', 'iron', 'slim', 'steel'): return ['round', f'plain:{"3a3a3c" if has(s, "black", "riveted", "steel", "iron") and not has(s, "cream", "white") else "efe6d2"}:.35:0:1:.4', m, .16, 'sides', 7.2, 6]
    if has(s, 'ribs', 'slat'): return ['round', f'slats:{low}:.45', m, .7, 'sides', 7, 8]
    q = f'marble:{stone}:.18:0:2' if has(s, 'marble', 'stone', 'travertine', 'onyx') else f'panel:{low}:.4' if has(s, 'dark-wood', 'wood') else f'plain:{stone}:.5'
    return ['pier' if has(s, 'square', 'pier', 'block') else 'corinth' if has(s, 'capital', 'tuscan', 'corinth') else 'round', q, m, .5 if has(s, 'big', 'large', 'square', 'pier') else .36, 'sides', 7.4, 7]
def ceil(s, c, H, cas=False):
    s = s.lower(); a = f'plain:{c[0]}:.65'; u = f'plain:{c[1] if len(c) > 1 else mix(c[0], "ffffff", .3)}:.6:.12'; w = 'ffcf8a'
    if has(s, 'red cove', 'red led'): w = 'ff3a2a'
    if has(s, 'glass roof', 'skylight slash'): return ['glass', f'plain:{c[1] if len(c) > 1 else "7a8478"}:.5']
    if has(s, 'barrel'): return ['barrel', a, f'coffer:{c[0]}:.6', w, 6.4, 3.2]
    if has(s, 'dome'): return ['domes' if cas else 'dome', a, u, w, 3 if cas else 6.4, 1 if cas else 2.6]
    if has(s, 'truss', 'ducts', 'exposed'): return ['beams', 'plain:2a2420:.6', f'plain:{c[0] if lum(c[0]) < 90 else "1c1a18"}:.8', None, 3]
    if has(s, 'beam', 'rafts', 'raft', 'timber'): return ['beams', 'oak:5a3c24:.5:0:2', a, None, 3.4]
    if has(s, 'coffer', 'tin', 'grid', 'pressed'): return ['coffer', a, u, w, 3.6, .45]
    if has(s, 'slat'): return ['tray', a, f'slats:{c[1] if len(c) > 1 else c[0]}:.5', w, 2.8, .4]
    if has(s, 'curved', 'undulat', 'round', 'ring'): return ['rings', a, u, w, 7 if cas else 6.4, 3]
    if has(s, 'tray', 'stepped', 'band'): return ['tray', a, u, w, 2.6, .6]
    if has(s, 'cove', 'soffit', 'recess'): return ['trays', a, u, w, 7.4, .5]
    if has(s, 'plank'): return ['flat', f'slats:{c[0]}:.6']
    return ['flat', a]
def lampor(s, metal, lay, H, cas=False):
    s = s.lower(); k = pick(s, [(('crystal',), 'crystal'), (('wrought', 'iron', 'lantern', 'wagon', 'street'), 'lantern'), (('drum',), 'drum'), (('ring',), 'ring'), (('globe', 'opal', 'school', 'alabaster', 'onyx'), 'orbs'), (('bulb', 'edison', 'filament', 'bead'), 'bead'), (('pend', 'chandelier', 'bowl', 'cluster', 'brass'), 'pend'), (('fabric', 'shade'), 'shade')], None)
    if not k: return None
    R = {'crystal': 1.0, 'lantern': .5, 'drum': .95, 'ring': 1.0, 'orbs': 1.1, 'bead': .7, 'pend': .55, 'shade': .8}[k] * (.75 if H < 4.6 else 1); m = 'f0dcae' if k == 'shade' else '2a241e' if k == 'lantern' else metal
    return [k, round(R, 2), m, lay, *([0, 9.2] if cas else [0, 7.5] if lay == 'row' else [])]
def js(v): return json.dumps(v, ensure_ascii=False).replace('"', "'").replace('null', 'undefined') if not isinstance(v, dict) else '{ ' + ', '.join(f'{k}: {js(q)}' for k, q in v.items() if q is not None) + ' }'
SMALL = {'royale', 'fourq', 'binions', 'ggate', 'silver7', 'ellis', 'azdec', 'fremont', 'cannery'}
def make(i, d):
    l, c, k, co, ro = [d.get(n) or {} for n in ('lobby', 'casino', 'desk', 'corridor', 'room')]; seed = sum(map(ord, i)); wc, fc = hexs(l.get('walls')) or ['e4d8c4'], hexs(l.get('floor')); cc = hexs((l.get('ceiling') or {})) or ['efe8da']; dark = [q for q in wc + hexs(k) if lum(q) < 105]; low = dark[0] if dark else '5a3c28'; ls = txt(l)
    metal = next((q for q in wc + hexs(k) + hexs(c) if 110 < lum(q) < 190 and rgb(q)[0] - rgb(q)[2] > 55), 'b8986a'); chrome = has(ls, 'chrome', 'steel'); metal = 'b4b6ba' if chrome else metal
    H = max(4.4, min(12, (l.get('h') or 5) * 1.0)); W = max(23, min(44, l.get('w') or 26)); D = max(18, min(40, l.get('d') or 20)); light = [q for q in wc if lum(q) > 150]; stone = light[0] if light else 'd8ccb8'
    o = {'w': W, 'd': D, 'h': H, 'metal': metal, 'wood': low, 'chair': (hexs(c.get('carpet')) or hexs(ro.get('carpet')) or ['7a5a44'])[-1 if seed % 2 else 0], 'floor': floor(l.get('floor')), 'wall': wall(l.get('walls'))}
    wt = txt(l.get('walls')); o['low'] = f'panel:{low}:.4' if has(wt, 'wainscot', 'panel', 'mahogany', 'walnut', 'wood') and not o['wall'].startswith(('panel', 'slats')) else None
    o['dress'] = 'stone' if o['wall'].startswith('ashlar') else 'slat' if has(wt, 'slat') and not o['wall'].startswith('slats') else 'slab' if has(ls, 'contemporary', 'modern', 'led', 'lit feature') or o['wall'].startswith(('bigtiles', 'mural', 'slats')) else 'deco' if has(ls, 'deco') else 'arch' if has(wt, 'arch') else 'panel'
    if o['dress'] == 'arch': o['inset'] = ['arch', f'plaster:{mix(wc[0], low, .25)}:.8:0:3']
    elif o['dress'] in ('slab', 'stone', 'slat') or o['wall'].startswith(('mural', 'brick')): o['inset'] = ['none'] if o['dress'] != 'slab' else ['art']
    o['bay'] = 5; o['sconce'] = 'ffd9a0' if o['dress'] != 'stone' else 'ffb45a'; ct = (l.get('ceiling') or {}).get('form') or ''; o['ceil'] = ceil(ct, cc, H); o['cols'] = cols(txt(l.get('columns')), metal, low, stone)
    lp = lampor(txt(l.get('lights')), metal, 'mid' if o['ceil'][0] in ('rings', 'dome') or 'one ' in txt(l.get('lights')) else 'row', H); o['lamps'] = [lp] if lp else None
    kc = hexs(k) or [low, 'd8ccb8']; b = txt(k.get('behind')); bk = pick(b, [(('mural', 'painting', 'landscape', 'art', 'poster', 'photo'), f'mural:{" ".join(four(hexs(l.get("floor")) + kc))}:.7:.12'), (('brick',), 'brick:8a4a38:.8:0:2'), (('onyx', 'backlit', 'lit'), 'onyx:e8c088 c8904a f4dcb0 8a5a28:.2:.45'), (('slat', 'lattice'), f'lattice:{" ".join(four([kc[-1], metal, low]))}:.4:.2'), (('screen', 'led', 'brand', 'logo', 'sign'), f'digital:{" ".join(four(hexs(c.get("carpet")) or [low, metal]))}:.1:.7'), (('stone', 'travertine'), f'ashlar:{" ".join(four([mix(kc[-1], "a89070", .6)]))}:.8'), (('mirror',), 'plain:dfe2e4:.05:0:1:1')], f'panel:{low}:.4')
    side = {'left': 'l', 'right': 'r'}.get(k.get('where'), 'lr'[seed % 2]); o['desk'] = [side, f'panel:{kc[0]}:.4' if lum(kc[0]) < 120 else f'marble:{kc[0]}:.16:0:2', f'marble:{kc[-1]}:.1:0:2', bk, 'panel' if bk.startswith('panel') else 'frame', max(8, min(16, k.get('length') or 10))]
    o['see'] = ['flowers', 'white', 'flowers', 'palms'][seed % 4] if W > 24 else None
    if c and isinstance(c.get('carpet'), dict):
        qh = (c.get('ceiling') or {}).get('h') or 4.4; qh = max(4.2, min(9, qh)); q4 = four(hexs(c.get('carpet'))); chc = hexs(c.get('ceiling')) or ['c8bca8']; cw = txt(c.get('walls')); cwc = hexs(c.get('walls')); wl = f'brick:7a4434:.8:0:2' if 'brick' in cw else f'panel:{low}:.4' if has(cw, 'wood', 'panel') else f'damask:{stone}:.7' if has(cw, 'cream', 'paper', 'velvet') else f'plain:{mix(stone, low, .3)}:.6'
        cs = {'h': qh, 'carpet': f'{pick(txt(c["carpet"].get("pattern")), CARPET, ["flow", "loops", "vine", "medal"][seed % 4])}:{" ".join(q4)}:.97', 'wall': wl, 'low': f'panel:{low}:.4', 'ceil': ceil(txt((c.get('ceiling') or {}).get('form')), chc, qh, True), 'dress': 'slab' if o['dress'] in ('slab', 'slat') else 'panel', 'cols': None, 'lamps': lampor(txt(c.get('lights')), metal, 'row', qh, True), 'chair': q4[1], 'sign': 'ff6a5a' if has(txt(c), 'red neon', 'neon') else 'ffd890'}
        cc2 = cols(txt(c.get('columns')) or 'square piers', metal, low, stone); cs['cols'] = [*cc2[:3], min(cc2[3], .5), 'sides'] if cc2 else None
        if has(txt(c.get('signature')), 'lounge', 'bar') and seed % 3 == 0: cs['see'] = 'lounge'
        o['cas'] = cs
    g = hexs((co.get('carpet') if isinstance(co.get('carpet'), dict) else None)); cw = hexs({'w': co.get('walls')}) or ['e0d6c4', '5a4030']; o['hall'] = {'carpet': f'{pick(txt(co.get("carpet")), CARPET, "vine")}:{" ".join(four(g))}:.97', 'wall': f'plain:{cw[0]}:.7', 'low': f'plain:{mix(cw[0], cw[-1], .35)}:.6', 'door': cw[-1] if lum(cw[-1]) < 120 else '4a3022'}
    rw = hexs({'w': ro.get('walls')}) or ['e6dece', '7a5a44']; rc = four(hexs(ro.get('carpet'))); cu = hexs({'w': ro.get('curtains')}) or [rw[-1]]; o['room'] = {'wall': f'plain:{rw[0]}:.7', 'accent': f'plain:{rw[-1]}:.6' if not has(txt(ro.get('headboard')), 'mural', 'graphic', 'art') else f'mural:{" ".join(four(rc[:2] + rw))}:.7:0:1.2', 'carpet': f'{pick(txt(ro.get("carpet")), CARPET, "speck")}:{" ".join(rc)}:.97', 'head': f'quilt:{" ".join(four([mix(rw[-1], cu[0], .4)]))}:.7' if not has(txt(ro.get('headboard')), 'wood') else f'panel:{low}:.4', 'throw_': rc[1], 'wood': low, 'curtain': cu[0], 'chair': rc[1] if lum(rc[1]) < 170 else rc[0]}
    return o
def merge(a, b):
    for k, v in b.items(): a[k] = merge(dict(a.get(k) or {}), v) if isinstance(v, dict) else v
    return a
ORB = 'orbs'
SPEC = {
    'nugget': {'w': 26, 'd': 28, 'lamps': [['murano', 1.9, 'c9a45a', 'mid']], 'see': 'flowers', 'garden': 'sharks', 'desk': ['r', 'panel:4a2a1a:.35', 'marble:e3d3b6:.1:0:2', 'panel:5a3422:.35', 'panel', 14], 'cols': ['corinth', 'marble:d8c4a0:.16:0:2', 'plain:c9a45a:.22:0:1:.95', .46, 'sides', 8, 8], 'cas': {'ceil': ['tray', 'plain:d8b47a:.6', 'plain:e8d0a0:.6:.12', 'ffc870', 3, .7], 'lamps': ['orbs', 1.0, 'c9a45a', 'row', 0, 7.2]}},
    'fourq': {'w': 23, 'd': 18, 'h': 4.6, 'wall': 'brick:8a5040:.8:0:2', 'low': 'panel:3a2014:.35', 'see': None, 'cas': {'h': 4.8, 'wall': 'brick:7a4636:.8:0:2', 'low': 'panel:3a2014:.35', 'ceil': ['coffer', 'plain:b08d57:.24:0:1:.95', 'plain:dfe2e4:.05:0:1:1', 'ffc870', 2.6, .25], 'lamps': ['orbs', 1.25, 'b08d57', 'grid', 0, 7.2], 'cols': ['round', 'plain:b08d57:.24:0:1:.95', 'plain:b08d57:.24:0:1:.95', .22, 'sides'], 'dots': 0}},
    'circa': {'w': 30, 'd': 28, 'h': 11, 'wall': 'slats:b8955f 6a4a30 3a271c 8a6a44:.4', 'dress': 'slab', 'inset': ['none'], 'low': None, 'floor': 'swirl:cbb89a 4a3426 b8955f 4a3426:.12', 'ceil': ['rings', 'plain:e8dccb:.6', 'plain:efe4d2:.6:.15', 'ffc87a', 11.5, 5], 'cols': ['round', 'slats:c8a878 a07848 b8955f 8a6238:.45', 'plain:b8955f:.24:0:1:.95', .75, 'sides', 10, 9], 'lamps': None, 'see': 'vickie', 'desk': ['l', 'rosewood:4a2c1c:.3:0:2', 'marble:2a1e18:.1:0:2', 'lattice:2a1e18 b8955f e8c88a 6a4a30:.4:.25', 'frame', 14], 'cas': {'h': 7.4, 'ceil': ['rings', 'plain:2a1e18:.5', 'plain:e8dccb:.6:.12', 'ffc87a', 8.6, 5], 'see': 'balconies', 'lamps': ['ring', 1.1, 'b8955f', 'row', 0, 9.2]}},
    'plaza': {'w': 26, 'd': 26, 'lamps': [['crystal', 1.2, 'c9a45a', 'row', 0, 8]]},
    'rio': {'w': 30, 'd': 28, 'see': 'palms', 'desk': ['l', 'plain:efe8dc:.3', 'marble:0e6b62:.1:0:2', 'leaf:0e6b62 1f8a6a e0508a f0b040:.6:.12:2', 'frame', 14], 'cas': {'h': 5.6, 'see': 'lounge', 'sign': 'ff5ac0', 'carpet': 'flow:2a0e3a a02068 e08a20 107a80:.97', 'ceil': ['coffer', 'plain:1a1020:.6', 'plain:4a1a4a:.5:.15', 'ff4ab0', 5.4, .5]}},
    'palms': {'w': 26, 'd': 24, 'see': 'white', 'inset': ['pane', 'mural:c83a5a 2a6ad8 f0c83a 1a1a1e:.6:.1:1.4', 3], 'dress': 'slab', 'cas': {'h': 5.2, 'see': 'lounge', 'cols': ['chrome', 'plain:141012:.15:0:1:.5', 'plain:c9a46a:.24:0:1:.95', .5, 'sides'], 'sign': 'ff5a6a'}},
    'westgate': {'w': 38, 'd': 30, 'h': 5.4, 'floor': 'check:ece4d2 e2d8c4 b08a4a 17140f:.07:0:1.3', 'cols': ['round', 'marble:f4f0e8:.12:0:2', 'plain:c9a45a:.22:0:1:.95', .5, 'sides', 11, 7.5], 'ceil': ['trays', 'plain:efe6d2:.6', 'plain:c9a45a:.3:.1:1:.6', 'ffd08a', 7.4, .5], 'see': 'flowers', 'cas': {'h': 5.4, 'carpet': 'vine:3a4658 b08a45 8a8f98 1f2834:.97', 'ceil': ['coffer', 'plain:c9a07a:.22:0:1:.9', 'plain:dfe2e4:.05:0:1:1', 'ffc890', 2.7, .3], 'lamps': None, 'see': 'prisms', 'dots': 0}},
    'samstown': {'w': 26, 'd': 22, 'h': 5.4, 'floor': 'ashlar:8a7560 6a5a48 9a866c 4a3c30:.5', 'wall': 'slats:8a5a34:.6', 'low': None, 'dress': 'panel', 'inset': ['art'], 'ceil': ['beams', 'oak:5a3c24:.5:0:2', 'oak:9a7448:.6:0:2', None, 3.2], 'cols': ['pier', 'oak:6a4428:.55:0:2', 'plain:3a2a1c:.5', .4, 'sides', 7.4, 6], 'lamps': [['lantern', .5, '2a241e', 'sides', 4.6, 6.5]], 'garden': 'park', 'see': None, 'cas': {'h': 5, 'ceil': ['beams', 'oak:3a2416:.6:0:2', 'oak:8a6a44:.6:0:2', None, 3.6], 'wall': 'brick:7a4434:.8:0:2', 'cols': ['pier', 'oak:5a3a22:.6:0:2', 'plain:3a2a1c:.5', .36, 'sides'], 'lamps': ['lantern', .5, '2a241e', 'grid', 0, 9.2], 'sign': 'ffb04a'}},
    'silverton': {'w': 28, 'd': 26, 'h': 7.6, 'wall': 'ashlar:8a7862 6e5e4c a08c72 4a3e32:.9', 'floor': 'ashlar:6a6258 5a5248 7e7466 3a342c:.4:0:1.2', 'dress': 'stone', 'inset': ['none'], 'low': None, 'ceil': ['beams', 'oak:6a4428:.6:0:2', 'oak:a87c4c:.6:0:2', None, 3.4], 'cols': ['round', 'oak:8a5c34:.6:0:2', 'plain:3a2a1c:.6', .42, 'sides', 8, 7], 'lamps': [['lantern', .6, '2a1e16', 'sides', 4.8, 8]], 'see': 'reef', 'desk': ['l', 'oak:6a4428:.5:0:2', 'oak:4a2e1a:.35:0:2', 'ashlar:8a7862 6e5e4c a08c72 4a3e32:.9', 'full', 11]},
    'virgin': {'w': 28, 'd': 26, 'h': 7, 'accent': 'e8402a', 'floor': 'terrazzo:e0c8a8 b8583a 8a6a4c f0dcc0:.12', 'wall': 'plaster:d89a6c:.8:0:3', 'low': 'slats:9a5a34:.5', 'ceil': ['tray', 'plain:e8d0b0:.6', 'slats:b8794a:.5', 'ffb870', 2.6, .5], 'lamps': [['shade', 1.0, 'e8a878', 'row', 0, 8]], 'cas': {'h': 5.6, 'carpet': 'flow:8a3a24 c86a3a e0a868 4a2a2a:.97', 'sign': 'ff4a3a', 'see': 'lounge'}},
    'orleans': {'w': 26, 'd': 22, 'h': 6.4, 'wall': 'brick:9a5a42:.8:0:2', 'floor': 'moroc:d8c8a8 6a2a5a 2a5a3a c9a24a:.14:0:1.2', 'see': 'flowers', 'cas': {'h': 9, 'carpet': 'swirl:4a1a4a c9a24a 1f5a3a 7a2a6a:.97', 'wall': 'brick:8a4a38:.8:0:2', 'ceil': ['coffer', 'plain:c9a45a:.4:0:1:.6', 'sky:3a6ab0 c8dcf0 2a4a8a e8c8b0:.8:.35', 'ffd08a', 5.4, .7], 'see': 'quarter', 'lamps': None, 'dots': 0, 'E': .5}},
    'redrock': {'w': 32, 'd': 32, 'h': 8.6, 'wall': 'sandstone:c8956a:.7:0:3', 'low': None, 'dress': 'slab', 'inset': ['pane', 'onyx:d8743a a84a24 f0a868 6a2a14:.2:.4', 3], 'floor': 'bigtiles:c8a888:.12:0:2.8', 'cols': ['onyx', 'sandstone:b88458:.6:0:3', 'plain:8a5a34:.3:0:1:.9', .6, 'sides', 9.6, 8, 'onyx:e8a058 b85a28 f4c890 7a3418:.15:.5'], 'ceil': ['coffer', 'plain:d8b48a:.6', 'plain:c89a4a:.35:.12:1:.7', 'ffc070', 5.2, .6], 'lamps': None, 'see': 'longcrystal', 'desk': ['r', 'rosewood:4a2a1a:.3:0:2', 'onyx:d8743a a84a24 f0a868 6a2a14:.1:.35', 'onyx:e8a058 b85a28 f4c890 7a3418:.2:.5', 'frame', 13], 'cas': {'h': 5.6, 'carpet': 'flow:5a2418 a8562a d8a05a 3a2a24:.97', 'lamps': ['murano', .9, 'c89a4a', 'row', 0, 9.2], 'see': 'lounge'}},
    'gvr': {'w': 27, 'd': 24, 'h': 7, 'see': 'flowers', 'lamps': [['lantern', .65, '3a2a1c', 'row', 0, 7.5]], 'dress': 'arch'},
    'mainst': {'w': 26, 'd': 24, 'h': 7, 'floor': 'check:efe4cc e2d4b4 8a2a24 8a2a24:.12:0:.8', 'wall': 'damask:e0c890:.6', 'low': 'panel:c8c4a0:.5', 'ceil': ['coffer', 'plain:efe4cc:.6', 'medal:f0e6d0 e0d2b0 d8c8a0 c8b488:.6:.05:1.2', 'ffcf8a', 2.6, .35], 'cols': ['corinth', 'plain:efe6d0:.4', 'plain:c9a24a:.24:0:1:.95', .2, 'sides', 7.4, 5.6], 'lamps': [['orbs', 1.3, '8a6a34', 'row', 0, 8]], 'see': 'flowers', 'desk': ['l', 'panel:5a2a1a:.3', 'marble:e8dcc4:.1:0:2', 'panel:5a2a1a:.3', 'panel', 11], 'cas': {'h': 6, 'ceil': ['barrel', 'plain:efe4cc:.6', 'medal:f0e6d0 e0d2b0 d8c8a0 c8b488:.6:.05:1.2', 'ffcf8a', 6.4, 3.4], 'lamps': ['orbs', 1.5, 'b08a3a', 'row', 0, 7.2], 'wall': 'damask:d8c088:.6'}},
    'royale': {'w': 23, 'd': 18, 'h': 4.4, 'see': None},
    'durango': {'w': 28, 'd': 26, 'h': 7, 'wall': 'bigtiles:e0d4c0:.4:0:3', 'floor': 'bigtiles:d8ccb8:.14:0:2.8', 'see': 'longcrystal', 'dress': 'slat', 'cas': {'h': 5.8, 'carpet': 'suns:3a5a50 c88a4a d8c0a0 8a4a34:.97', 'lamps': ['drum', 1.1, 'c9a45c', 'row', 0, 9.2], 'see': 'lounge'}},
    'crystals': {'w': 44, 'd': 38, 'h': 14, 'wall': 'plain:f2f0ec:.5', 'floor': 'shard:c8c4bc a8a49c d8d4cc 8a8680:.1:0:3', 'ceil': ['glass', 'plain:f4f2ee:.5', None, None, 6], 'dress': 'plain', 'cols': ['slant', 'plain:f4f2ee:.5', 'plain:c8cad0:.12:0:1:.95', .7, 'sides', 14, 9], 'lamps': None, 'see': 'shards'},
    'southpoint': {'w': 30, 'd': 28, 'h': 7.6, 'floor': 'medal:e8dcc4 a8723a 5a3a24 c9a45a:.08', 'ceil': ['dome', 'plain:efe4cc:.6', 'sky:8ab0d0 f4ece0 6a94bc f0d0b0:.8:.3', 'ffcf8a', 7.6, 3], 'lamps': [['crystal', 1.6, 'c9a45a', 'mid']], 'see': None, 'cols': ['corinth', 'marble:efe4cc:.16:0:2', 'plain:c9a45a:.24:0:1:.95', .45, 'ring', 9.2, 8]},
    'expo': {'w': 28, 'd': 40, 'h': 8, 'floor': 'flow:8a8074 b0a898 5a6a8a c8c0b0:.9', 'ceil': ['rings', 'plain:f2efe8:.6', 'plain:f8f4ec:.6:.15', 'ffe8c0', 11, 5], 'cols': ['round', 'plain:f0ece2:.4', 'plain:c8cad0:.12:0:1:.95', .55, 'sides', 9.6, 9], 'lamps': None, 'see': None},
    'fashion': {'w': 34, 'd': 40, 'h': 10, 'ceil': ['glass', 'plain:f2f0ec:.5', None, None, 5], 'cols': ['round', 'plain:c8cad0:.2:0:1:.9', 'plain:c8cad0:.12:0:1:.95', .45, 'sides', 11, 9], 'see': 'runway', 'dress': 'slab', 'inset': ['pane', 'plain:cfd8de:.06:.12:1:.7', 5], 'lamps': None},
    'wlv': {'see': 'white', 'w': 28}, 'elara': {'see': 'white', 'w': 28, 'lamps': [['bead', .8, 'c8a878', 'row', 0, 8]]},
    'elcortez': {'see': None, 'w': 25, 'wall': 'mural:c8a878 e8d8b0 8a4a2a 2a4a4a:.7:.08:2.2'},
    'calif': {'w': 25, 'see': 'palms'}, 'tuscany': {'w': 26, 'see': 'flowers', 'dress': 'arch', 'wall': 'plaster:d8a868:.8:0:3'}, 'mresort': {'w': 30, 'd': 24, 'h': 8, 'wall': 'ashlar:c8a880 b8966c d8bc98 9a7a54:.8', 'dress': 'stone', 'cols': ['stone', 'bigtiles:c8a880:.5:0:1.4', 'marble:17140f:.1:0:2', .8, 'sides', 8.6, 8], 'lamps': [['drum', 1.2, 'b8864a', 'row', 0, 8]], 'see': 'white', 'cas': {'h': 6, 'carpet': 'flow:17100f a82420 c8a070 5a1412:.97', 'lamps': ['drum', 1.0, 'c87a2a', 'grid', 0, 7.2], 'walk': 'marble:c8a880:.1:0:2.6'}},
    'platinum': {'see': 'white', 'w': 25, 'floor': 'check:f0eeea 17171a c8c8cc 17171a:.06:0:1', 'lamps': [['crystal', 1.1, 'c8cad0', 'mid']], 'inset': ['mirror']},
    'thed': {'accent': 'ff3a2a', 'floor': 'bigtiles:121214:.06:0:2.4', 'wall': 'panel:1a1214:.2', 'low': 'plain:a01820:.2', 'ceil': ['tray', 'plain:16121a:.4', 'plain:5a0c14:.5:.3', 'ff3a2a', 2.4, .5], 'lamps': [['crystal', .9, 'c8cad0', 'row', 0, 7]], 'cas': {'carpet': 'loops:4a0c12 a01820 17121a c8a060:.97', 'ceil': ['trays', 'plain:1a1418:.5', 'plain:5a0c14:.5:.3', 'ff3a2a', 7.4, .4], 'lamps': ['crystal', .8, 'c8cad0', 'row', 0, 9.2], 'sign': 'ff4a3a'}},
}
def main():
    out, n = [], 0
    for f in sorted(os.listdir(f'{ROOT}/docs/ref/inre')):
        i = f[:-5]
        if not f.endswith('.json') or i in HAND: continue
        o = merge(make(i, json.load(open(f'{ROOT}/docs/ref/inre/{f}'))), SPEC.get(i, {})); out.append(f'  {i}: {js(o)},'); n += 1
    open(f'{ROOT}/src/world/inrerest.ts', 'w').write("/** Skapas av tools/assets/inre_gen.py ur docs/ref/inre/*.json. Ändra där, inte här. */\nimport type { Look } from './inre';\nexport const REST: Record<string, Look> = {\n" + '\n'.join(out) + '\n};\n'); print(n, 'hotell')
main()
