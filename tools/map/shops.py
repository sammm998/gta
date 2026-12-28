"""Väljer riktiga hus i kartan till spelets butiker och skriver public/world/shops.json.

Varje butik får ett hus med en rak fasad mot en gata, fri väg framför dörren och inget hotell i närheten av dörren.
  python tools/map/shops.py
"""
import json, math, os, pickle
import numpy as np, shapely
from shapely import LineString, Point, STRtree
from shapely.geometry.polygon import orient
from config import *
from build import CACHE, polys

OUT = os.path.join(ROOT, 'public', 'world')
# typ, namn, underrubrik, mittpunkt för sökningen (lon, lat), bredd inne, färg (vägg, skylt, bokstäver)
S = [
    ('klader', 'CRIMSON THREAD', 'Clothing', (-115.1697, 36.1075), 15, ('2a2426', '8c1f2c', 'ffe9d6')),
    ('klader', 'MARLOW & FINCH', 'Clothing', (-115.1420, 36.1690), 15, ('e6dccb', '24332c', 'f2d9a0')),
    ('klader', 'SAINT IVORY', 'Clothing', (-115.2090, 36.1260), 15, ('efe9dd', '1f2430', 'ffffff')),
    ('klader', 'WILDCARD TEES', 'Clothing', (-115.1630, 36.1290), 15, ('d9a441', '1d1f26', 'ffcf50')),
    ('mat', 'PALM ROW GROCER', 'Food and drinks', (-115.1660, 36.1155), 18, ('e9e2d2', '1f5a3a', 'fff6dc')),
    ('mat', 'MESA MARKET', 'Food and drinks', (-115.1480, 36.1640), 18, ('dcc7a4', '9c3d1c', 'fff0d8')),
    ('mat', 'BIG SKY MARKET', 'Food and drinks', (-115.2950, 36.1590), 18, ('e4ded0', '1d4a72', 'ffffff')),
    ('mat', 'OASIS MARKET', 'Food and drinks', (-115.0650, 36.0300), 18, ('e6dcc6', '14605a', 'fff6dc')),
    ('diner', "DUSTY'S DINER", 'Restaurant', (-115.1668, 36.1035), 16, ('d8d4cc', 'b3242c', 'fff3dc')),
    ('diner', 'LUCKY LANTERN NOODLE', 'Restaurant', (-115.1950, 36.1262), 16, ('3a1a16', 'b3261c', 'ffd27a')),
    ('diner', 'MIDNIGHT DONUTS', 'Café', (-115.1560, 36.1500), 16, ('f0d7d9', '7a2a5a', 'ffd9ea')),
    ('elektronik', 'VERTEX ELECTRONICS', 'Electronics', (-115.1720, 36.1240), 16, ('24282e', '0f3a5c', 'bfe6ff')),
    ('elektronik', 'SPARROW MOBILE', 'Electronics', (-115.1400, 36.1160), 16, ('dfe3e4', '1c5f7a', 'ffffff')),
    ('elektronik', 'NOVA WATT', 'Electronics', (-115.2430, 36.1440), 16, ('d5d2ca', '3a2c6a', 'e6dcff')),
    ('inredning', 'CASA VERDE', 'Home decor', (-115.1590, 36.1210), 17, ('dcd2bd', '2c4a2c', 'f0ead0')),
    ('inredning', 'HARROW & SONS', 'Home decor', (-115.1540, 36.1585), 17, ('8c5a42', '23262b', 'f2dfb8')),
    ('frisor', 'HIGH NOON BARBER', 'Hair salon', (-115.1625, 36.1100), 12, ('e8e2d6', '7c1d24', 'fff3dc')),
    ('frisor', 'LUMEN BEAUTY', 'Hair salon', (-115.1390, 36.1665), 12, ('ead9d6', '4a2440', 'ffd9ea')),
    ('bil', 'VOLTERRA AUTO', 'Car dealer', (-115.1830, 36.1180), 27, ('20242a', '101317', 'ffffff')),
    ('bil', 'KINGSNAKE MOTORS', 'Car dealer', (-115.2430, 36.1590), 27, ('e2ddd2', '7a1a14', 'ffe9c9')),
    ('verkstad', 'DRY CREEK GARAGE', 'Repairs and paint', (-115.1810, 36.1110), 15, ('b9b1a1', '23425a', 'fff0d0')),
    ('verkstad', 'EL CAMINO TIRES', 'Repairs and paint', (-115.1300, 36.1700), 15, ('c9a86a', '7c2a16', 'fff0d0')),
    ('garage', 'VOSS GARAGE', 'Your garage', (-115.1775, 36.1130), 24, ('9b9489', '2a3a3c', 'e8c27a')),
    ('vapen', 'IRON MESA GUNS', 'Guns and shooting range', (-115.1830, 36.1080), 17, ('3a342c', '14130f', 'f0c26a')),
    ('vapen', 'SILVER SPUR ARMORY', 'Guns and shooting range', (-115.1610, 36.1420), 17, ('b7a487', '2b2f33', 'f4e6c4')),
    ('vapen', 'LONGHORN RANGE', 'Guns and shooting range', (-115.1330, 36.1720), 17, ('6e3b26', '1c1a18', 'ffd9a0')),
]
AREA = dict(klader=(250, 9000), mat=(500, 9000), diner=(220, 5000), elektronik=(280, 9000), inredning=(350, 9000), frisor=(150, 9000), bil=(700, 9000), verkstad=(260, 6000), garage=(700, 9000), vapen=(800, 12000))


def main():
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); used = {i for u in json.load(open(f'{ROOT}/tools/map/hotels.json')) for i in u['ids']}
    H = json.load(open(f'{OUT}/hotels.json')); hd = [(*h['door'][:2], h['id']) for h in H['hotels']]; hp = [shapely.Polygon(p) for h in H['hotels'] for p in h['pod'] + [t['p'] for t in h['tow']]]; hu = shapely.unary_union([p.buffer(8) for p in hp if p.is_valid])
    B = [b for b in bl if b[0] not in used and b[3] not in ('roof', 'canopy', 'carport', 'house', 'garage', 'garages', 'apartments', 'church', 'school', 'hospital', 'hotel') and not (b[6] or 0) and 120 < b[10].area < 12000]
    T = STRtree([b[10] for b in B]); allt = STRtree([b[10] for b in bl]); E = [(LineString(e['q']), n.ways[e['w']]) for e in n.edges if 3 <= n.ways[e['w']]['cid'] <= 13]; ET = STRtree([l for l, _ in E]); out = []; tagen = set(); gamla = {s['id']: s for s in json.load(open(f'{OUT}/shops.json'))['shops']} if os.path.exists(f'{OUT}/shops.json') else {}
    for s in gamla.values(): tagen.add(int(T.nearest(Point(s['door'][0] - s['door'][2], s['door'][1] - s['door'][3]))))
    big = [(l, w) for l, w in E if n.CLS[w['cid']] if False] if hasattr(n, 'CLS') else E
    for i, (typ, namn, sub, ll, W, col) in enumerate(S):
        if f'{typ}{i}' in gamla: out.append(gamla[f'{typ}{i}']); continue  # butiker som redan finns står kvar i sitt hus
        x, z = ll2xz(*ll); P = Point(x, z); best = None; amin, amax = AREA[typ]
        for r in (500, 1200, 2600):
            for k in T.query(P.buffer(r)):
                b = B[k]
                if k in tagen or not (amin < b[10].area < amax): continue
                h = float(b[4] or (b[5] or 1) * 3.6)
                if h < 4.4 or h > (14 if typ == 'vapen' else 26): continue
                pol = max(polys(b[10]), key=lambda p: p.area); rek = pol.area / pol.minimum_rotated_rectangle.area
                if rek < .72 or hu.intersects(pol): continue
                q = np.asarray(orient(pol.simplify(.4), 1.0).exterior.coords); full = np.asarray(orient(pol, 1.0).exterior.coords)
                for a, c in zip(q[:-1], q[1:]):
                    L = math.hypot(*(c - a))
                    if L < W + 1.5: continue
                    nx, nz = (c - a)[1] / L, -(c - a)[0] / L
                    for t in ((.5,) if L < W * 2.2 else (W / 2 / L + .04, .5, 1 - W / 2 / L - .04)):
                        m = a + (c - a) * t; nn = np.array([nx, nz]); f = Point(m + nn * 3); j = ET.nearest(f); d = E[j][0].distance(f)
                        if d > 55 or E[j][0].distance(Point(m)) - d < 1.2: continue
                        # rummet ska rymmas i huset och vägen vara fri
                        tv = np.array([nz, -nx]); djup = {'bil': 20, 'garage': 19, 'vapen': 32}.get(typ, 15)
                        rum = shapely.Polygon([m + tv * W / 2, m - tv * W / 2, m - tv * W / 2 - nn * djup, m + tv * W / 2 - nn * djup]); ute = shapely.Polygon([m + tv * 5 + nn * .4, m - tv * 5 + nn * .4, m - tv * 5 + nn * 12, m + tv * 5 + nn * 12])
                        inne = rum.intersection(pol.buffer(.3)).area / rum.area
                        if inne < .93 or any(bl[o][10].intersection(ute).area > .5 for o in allt.query(ute)) or hu.intersects(ute): continue
                        g = [float(dem(*(m + nn * s + tv * u))) for s in (0, 2, 5, 8) for u in (-4, 0, 4)]; lut = max(g) - min(g)
                        if lut > .45: continue
                        runt = [float(dem(*v)) for v in full]; 
                        if max(runt) - g[1] > .5: continue
                        s = P.distance(Point(m)) * .5 + d * 3 + lut * 120 + (1 - rek) * 200 + abs(L - W * 1.6) * .8 + (0 if E[j][1]['nm'] else 60)
                        if best is None or s < best[0]: best = (s, k, m, (nx, nz), L, g[1], h, E[j][1]['nm'], d, pol)
            if best: break
        if not best: print('INGET HUS', namn); continue
        s, k, m, nn, L, gy, h, nm, d, pol = best; tagen.add(k)
        out.append(dict(id=f'{typ}{i}', kind=typ, name=namn, sub=sub, w=W, h=round(h, 1), col=col, street=nm, y=round(gy, 2), door=[round(float(m[0]), 2), round(float(m[1]), 2), round(nn[0], 4), round(nn[1], 4), round(L, 1)]))
        print(f'{namn:22s} {typ:10s} {nm:28s} {m.round()} hus {pol.area:.0f} m2 h {h:.1f} fasad {L:.0f} väg {d:.0f} m, {P.distance(Point(m)):.0f} m från mål')
    json.dump(dict(shops=out), open(f'{OUT}/shops.json', 'w'), separators=(',', ':'), ensure_ascii=False)


if __name__ == '__main__': main()
