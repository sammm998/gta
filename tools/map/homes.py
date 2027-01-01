"""Hus och lägenheter som går att köpa. Väljer riktiga tomter i kartan och skriver public/world/homes.json (tomter) och
tools/map/homes.json (hus som ersätts, tomtens yta och poolen; läses av build.py).
  python tools/map/homes.py            Las Vegas
  STAD=la python tools/map/homes.py    Los Angeles (skriver public/la/homes.json och tools/map/homes_la.json), STAD=nyc likadant
"""
import json, math, os, pickle, sys
import numpy as np, shapely
from shapely import LineString, Point, STRtree
from config import *
from build import CACHE, polys

if STAD == 'vegas': OUT = os.path.join(ROOT, 'public', 'world')
HQ = f'{ROOT}/tools/map/homes.json' if STAD == 'vegas' else f'{ROOT}/tools/map/homes_{STAD}.json'
# id, plan, namn, område, mitt (x, z), största avstånd, hus (bredd, djup), tomt (vänster, höger, fram, bak räknat från huset), pool (x, z, b, d) i husets mått, minsta höjd över havet i spelet
S = [
    ('casa', 'familj', '1184 PALO VERDE LANE', 'Spring Valley', (-5200, 1500), 4200, (17.6, 13.4), (2.2, 2.2, 7.2, 9.5), (-3.2, 18.9, 6.4, 3.4), -1e9),
    ('mesa', 'lyx', '7 BELFAIR COURT', 'Anthem, Henderson', (10500, 12600), 3800, (30.0, 19.0), (5, 5, 11, 17), (2.0, 26.5, 15.0, 5.0), 60),
]
if STAD != 'vegas':   # namnet blir gatans riktiga namn och numret
    P_ = lambda la, lo: tuple(ll2xz(lo, la)); FAM, LYX = ('familj', (17.6, 13.4), (2.2, 2.2, 7.2, 9.5), (-3.2, 18.9, 6.4, 3.4)), ('lyx', (30.0, 19.0), (5, 5, 11, 17), (2.0, 26.5, 15.0, 5.0))
    S = [(i, F[0], nr, omr, P_(*m), r, *F[1:], lag) for i, F, nr, omr, m, r, lag in dict(
        la=[('la_casa', FAM, 2847, 'Cheviot Hills', (34.041, -118.411), 3500, 1), ('la_mesa', LYX, 624, 'Beverly Hills', (34.079, -118.405), 2600, 30)],
        nyc=[('ny_casa', FAM, 7114, 'Queens', (40.745, -73.885), 6000, .5)])[STAD]]

# mark och växter i husets mått: (material, x0, z0, x1, z1), först vinner. Material: 2 betong, 3 stenplattor, 4 gräs, 5 grus
MARK = {
    'casa': [(2, -8.45, -7.6, -2.65, .3), (2, -1.15, -7.6, 1.15, .3), (4, 2.6, -6.6, 10.6, -1.7), (3, -8.2, 13.2, 3.4, 16.9), (3, -7.9, 16.9, 1.6, 22.3), (4, 3.6, 14.2, 10.6, 22.6)],
    'mesa': [(2, -14.7, -11.5, -5.9, .3), (2, -1.75, -11.5, 1.75, -8.55), (4, 5.2, -10.4, 19.3, -3.7), (3, -15.2, 18.8, 15.2, 23.3), (3, -9.5, 23.3, 12.8, 30.6), (4, -19.4, 30.6, 19.4, 35.6), (4, 12.8, 23.3, 19.4, 30.6), (4, -19.4, 23.3, -9.5, 30.6)],
}
# (sort, x, z, storlek)
TRAD = {
    'casa': [('T_PALM', 9.3, -4.6, .8), ('T_PALM', 6.4, -5.4, .7), ('T_AGAVE', 1.9, -3.2, 1), ('T_AGAVE', 1.8, -5.6, .8), ('T_SHRUB', -9.9, -1.2, .9), ('T_SHRUB', -9.8, -3.2, .8), ('T_AGAVE', -9.6, -5.6, 1.1), ('T_SHRUB', 3.4, -.9, .7), ('T_SHRUB', 5.2, -.95, .75), ('T_SHRUB', 7.4, -.9, .7),
             ('T_PALM', 9.4, 21.4, .9), ('T_PALM', -9.4, 21.6, .85), ('T_OLEA', 9.0, 16.0, .7), ('T_SHRUB', -9.9, 18.5, .9), ('T_SHRUB', -9.9, 16.4, .8), ('T_AGAVE', 5.2, 22.2, 1), ('T_SHRUB', 3.0, 22.3, .8)],
    'mesa': [('T_DATE', 8.2, -7.6, .85), ('T_DATE', 13.4, -8.0, .9), ('T_DATE', 18.2, -7.0, .8), ('T_OLEA', -17.6, -4.5, .9), ('T_AGAVE', 3.4, -6.2, 1.1), ('T_AGAVE', -3.5, -7.4, 1), ('T_AGAVE', -4.4, -9.4, 1.2), ('T_AGAVE', 3.6, -9.2, .9), ('T_SHRUB', -16.6, -8.6, .9), ('T_SHRUB', -18.6, -8.2, 1),
             ('T_DATE', -17.8, 34.2, .9), ('T_DATE', 17.8, 34.2, .95), ('T_DATE', 17.6, 26.0, .85), ('T_DATE', -17.4, 26.4, .85), ('T_OLEA', -12.4, 33.4, .9), ('T_OLEA', 11.0, 33.8, .9), ('T_SHRUB', -6, 34.9, 1), ('T_SHRUB', -3, 35.0, .9), ('T_SHRUB', 1, 34.9, 1), ('T_SHRUB', 4.5, 35.0, .9), ('T_AGAVE', 17.9, 9, 1), ('T_AGAVE', -17.9, 12, 1.1), ('T_SHRUB', 18.2, 13, 1), ('T_SHRUB', -18.0, 16, 1)],
}


BYT = {} if STAD != 'nyc' else dict(T_PALM='T_LOCUST', T_DATE='T_EK', T_AGAVE='T_SHRUB', T_OLEA='T_PLAT')   # New York har inga palmer


def main():
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); used = {i for u in json.load(open(f'{ROOT}/tools/map/hotels.json' if STAD == 'vegas' else f'{ROOT}/tools/map/marken_{STAD}.json')) for i in u['ids']}
    T = STRtree([b[10] for b in bl]); E = [(LineString(e['q']), n.ways[e['w']]) for e in n.edges if not n.ways[e['w']]['tunnel']]; ET = STRtree([l for l, _ in E]); res = []; ut = []
    gata = [(l, w) for l, w in E if 8 <= w['cid'] <= 11]; GT = STRtree([l for l, _ in gata]); H = lambda x, z: float(dem(x, z))
    for id_, plan, namn, omr, mitt, R, (W, D), (lv, lh, lf, lb), pool, lag in S:
        P = Point(*mitt); best = None
        for k in T.query(P.buffer(R)):
            b = bl[k]; g = b[10]
            if b[0] in used or not W * D * .62 < g.area < W * D * (1.9 if lag < 0 else 2.4) or (b[4] or 5) > 11: continue
            c = g.centroid; j = GT.nearest(c); l, w = gata[j]; m = l.interpolate(l.project(c)); dv = np.array([m.x - c.x, m.y - c.y]); dist = np.hypot(*dv)
            if not 10 < dist < (40 if lag < 0 else 60) or H(c.x, c.y) < lag: continue
            t = l.project(m); p, q = l.interpolate(max(0, t - 8)), l.interpolate(min(l.length, t + 8)); tv = np.array([q.x - p.x, q.y - p.y]); L = np.hypot(*tv)
            if L < 14.5: continue
            tv /= L; nn = np.array([-tv[1], tv[0]]); nn = nn if nn @ dv > 0 else -nn   # ut mot gatan
            if abs(dv @ tv) > 2.5: continue
            # husets framsida: tomten börjar vid trottoaren
            kant = w['w'] / 2 + (w['sw'] or 0) + .4; fr = np.array([m.x, m.y]) - nn * (kant + lf); left = np.array([-nn[1], nn[0]])   # vänster (+x) när man går in genom dörren (blick -nn)
            loc = lambda x, z: tuple(fr + left * x - nn * z)
            tomt = shapely.Polygon([loc(-W / 2 - lh, -lf + .3), loc(W / 2 + lv, -lf + .3), loc(W / 2 + lv, D + lb), loc(-W / 2 - lh, D + lb)])
            inne = [i for i in T.query(tomt) if bl[i][10].intersection(tomt).area > .4]
            if any(i != k and bl[i][10].area > 60 for i in inne) or g.difference(tomt.buffer(1)).area > 25: continue
            if any(E[i][0].intersects(tomt.buffer(.5)) for i in ET.query(tomt.buffer(.5))): continue
            hh = [H(*loc(x, z)) for x in np.linspace(-W / 2 - lh, W / 2 + lv, 6) for z in np.linspace(-1, D + lb, 7)]; lut = max(hh) - min(hh); gy = H(*loc(0, -lf))
            if lut > (.75 if lag < 0 else 1.7) or max(hh) - gy > (.7 if lag < 0 else 1.3): continue
            nb = len(T.query(tomt.buffer(60))); s = lut * 90 + P.distance(c) * .012 + abs(max(hh) - gy) * 60 + abs(nb - 14) * 1.5 - (min(H(c.x, c.y), 260) * .2 if lag > 0 else 0)
            if best is None or s < best[0]: best = (s, k, fr, nn, left, tomt, max(hh), lut, gy, w['nm'], inne, dist, loc)
        if not best: print('INGEN TOMT', namn); continue
        s, k, fr, nn, left, tomt, y, lut, gy, nm, inne, dist, loc = best; y = gy + .06   # tomten jämnas ut i nivå med gatan (build.py)
        if isinstance(namn, int): namn = f'{namn} {(nm or omr).upper()}'
        px, pz, pw, pd = pool; ring = [loc(px - pw / 2, pz - pd / 2), loc(px + pw / 2, pz - pd / 2), loc(px + pw / 2, pz + pd / 2), loc(px - pw / 2, pz + pd / 2)]
        r2 = lambda q: [[round(float(a), 2), round(float(b), 2)] for a, b in q]
        ut.append(dict(id=id_, plan=plan, name=namn, area=omr, street=nm, y=round(y, 2), gy=round(gy, 2), door=[round(float(fr[0]), 2), round(float(fr[1]), 2), round(float(nn[0]), 4), round(float(nn[1]), 4), W], W=W, D=D, lot=[lv, lh, lf, lb], pool=pool))
        res.append(dict(id=id_, ids=[bl[i][0] for i in inne], y=round(y, 2), lot=r2(tomt.exterior.coords[:-1]), pool=r2(ring), mark=[[m, r2([loc(a, c), loc(e, c), loc(e, f), loc(a, f)])] for m, a, c, e, f in MARK[{'familj': 'casa', 'lyx': 'mesa'}[plan]]], trad=[[BYT.get(t, t), *map(lambda v: round(float(v), 2), loc(x, z)), s] for t, x, z, s in TRAD[{'familj': 'casa', 'lyx': 'mesa'}[plan]]])); print(namn, nm, fr.round(), nn.round(2), 'y', round(y, 1), 'lutning', round(lut, 2), 'gata', round(gy, 1), 'hus', round(bl[k][10].area), 'ersätter', len(inne), 'avst', round(dist, 1))
    json.dump(dict(homes=ut), open(f'{OUT}/homes.json', 'w'), separators=(',', ':'), ensure_ascii=False); json.dump(res, open(HQ, 'w'))
    print('block', sorted({(math.floor(x / CHUNK), math.floor(z / CHUNK)) for r in res for x, z in r['lot']}))


if __name__ == '__main__': main()
