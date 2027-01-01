"""Planteringar runt ett landmärke som kartan saknar: palmrader och buskar längs väggarna. Skriver tools/map/extratrad.json, som gator.py läser när kvarteren byggs.
Kör: STAD=la python trad_runt.py   (bygg sedan om kvarteren)   Nya ställen: en rad i STALLEN."""
import json, math, os, random
from config import *; import duckdb, numpy as np, shapely
from shapely import wkb, wkt
from shapely.geometry import LineString, Point, Polygon
# stad: [(husets id, rutan där det planteras (x0, z0, x1, z1), fritt (x, z, r), palmrader [(linje, meter inåt, steg)], buskarnas steg)]
STALLEN = dict(la=[('5655cd51', (-7000, 2200, -6860, 2320), [(-6926, 2262, 14)], [([(-6985, 2352), (-6963, 2368), (-6925, 2338), (-6875, 2297), (-6845, 2272), (-6820, 2250)], 4.6, 8.5)], 2.3)])
FIL = f'{ROOT}/tools/map/extratrad.json'; out = json.load(open(FIL)) if os.path.exists(FIL) else {}
for stad, rad in ((STAD, STALLEN[STAD]),):
    RAW_ = f'{ROOT}/data/raw/{stad}'; c = duckdb.connect(); T = lambda g: shapely.transform(g, lambda q: np.array([ll2xz(*p) for p in q])); L = []
    vag = []
    for t, w in c.execute(f"SELECT tags, wkt FROM '{RAW_}/osm_way.parquet'").fetchall():
        if 'highway' not in str(t) or not w.startswith('LINESTRING'): continue
        g = wkt.loads(w); x, z = ll2xz(*g.coords[0])
        if any(r[1][0] - 300 < x < r[1][2] + 300 and r[1][1] - 300 < z < r[1][3] + 300 for r in rad): vag.append(T(g).buffer(2.2 if 'footway' in str(t) else 4.2))
    V = shapely.unary_union(vag)
    for id_, (x0, z0, x1, z1), fri, rader, steg in rad:
        rnd = random.Random(5); hus = T(wkb.loads(bytes(c.execute(f"SELECT wkb FROM '{RAW_}/ov_building.parquet' WHERE id LIKE '{id_}%'").fetchone()[0]))); hus = max(hus.geoms, key=lambda g: g.area) if hus.geom_type == 'MultiPolygon' else hus
        for linje, inat, st in rader:
            g = LineString(linje); d = st / 2
            while d < g.length:
                p = g.interpolate(d); q = g.interpolate(min(g.length, d + .5)); l = math.hypot(q.x - p.x, q.y - p.y) or 1; best = None
                for s in (1, -1):
                    a = Point(p.x - (q.y - p.y) / l * s * inat, p.y + (q.x - p.x) / l * s * inat)
                    if best is None or a.distance(hus) < best.distance(hus): best = a
                if not V.intersects(best): L.append(['T_HOG' if rnd.random() < .6 else 'T_PALM', round(best.x + rnd.uniform(-.8, .8), 1), round(best.y + rnd.uniform(-.8, .8), 1), round(.85 + rnd.random() * .4, 2)])
                for k in range(1, 4):
                    b = g.interpolate(min(g.length, d + k * st / 4)); a = Point(b.x + best.x - p.x, b.y + best.y - p.y)
                    if not V.intersects(a): L.append([rnd.choice(['T_SHRUB', 'T_SHRUB', 'T_AGAVE']), round(a.x + rnd.uniform(-.9, .9), 1), round(a.y + rnd.uniform(-.9, .9), 1), round(.6 + rnd.random() * .5, 2)])
                d += st
        for ut, st, arter in ((1.7, steg, ['T_SHRUB', 'T_SHRUB', 'T_SHRUB', 'T_AGAVE']), (4.4, steg * 4, ['T_PALM', 'T_HOG', 'T_PALM', 'T_FIK'])):
            r = hus.buffer(ut, join_style=2).exterior; d = 0
            while d < r.length:
                p = r.interpolate(d); d += st * rnd.uniform(.8, 1.25)
                if x0 < p.x < x1 and z0 < p.y < z1 and not V.intersects(p) and all(math.hypot(p.x - a, p.y - b) > q for a, b, q in fri): L.append([rnd.choice(arter), round(p.x, 1), round(p.y, 1), round((.55 if ut < 2 else .7) + rnd.random() * .4, 2)])
    out[stad] = L; print(stad, len(L), {t: sum(q[0] == t for q in L) for t in {q[0] for q in L}})
json.dump(out, open(FIL, 'w'), separators=(',', ':'))
