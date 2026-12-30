"""Var utryckningsfordon står: framför brandstationerna, och på parkeringarna vid sjukhus och polisstationer.
Skriver src/game/depots.ts. python tools/map/larm.py   (körs om bara om kartan ändras)"""
import json, math, pickle, sys
import numpy as np, pyarrow.parquet as pq, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from config import *
dem, n, bl, *_ = pickle.load(open(f'{ROOT}/data/cache/prep.pkl', 'rb')); B = [b[10] for b in bl]; T = STRtree(B); V = n.ways
E = [(LineString(e['q']), V[e['w']]) for e in n.edges if not V[e['w']]['tunnel'] and len(e['q']) > 1]; ET = STRtree([g for g, _ in E])
P = pq.ParquetFile(f'{RAW}/ov_building.parquet').read(columns=['class', 'name', 'wkb']).to_pydict(); st = []
for k, nm, w in zip(P['class'], P['name'], P['wkb']):
    if k == 'fire_station' or 'fire station' in (nm or '').lower():
        g = shapely.from_wkb(w); q = np.array([ll2xz(*p) for p in shapely.get_coordinates(g.exterior if g.geom_type == 'Polygon' else max(g.geoms, key=lambda a: a.area).exterior)]); st.append(Polygon(q))
def rect(x, z, yaw, w, l): s, c = math.sin(yaw), math.cos(yaw); return Polygon([(x + a * c + b * s, z - a * s + b * c) for a, b in ((-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2))])
out = []
for g in st:
    i = min(T.query(g.buffer(5)), key=lambda i: B[i].distance(g.centroid), default=None); h = B[i] if i is not None else g; h = max(h.geoms, key=lambda a: a.area) if h.geom_type != 'Polygon' else h; r = np.asarray(shapely.geometry.polygon.orient(h, 1).exterior.coords); best = []
    for a, b in zip(r[:-1], r[1:]):
        l = np.hypot(*(b - a)); t = (b - a) / (l or 1); nx, nz = t[1], -t[0]
        if l < 5.5: continue
        for f in np.arange(3, l - 2.4, 1.5): # bilen med nosen utåt, bakdelen 2,5 m från porten
            x, z = a + t * f; X, Z = x + nx * 7.4, z + nz * 7.4; yaw = math.atan2(nx, nz); R = rect(X, Z, yaw, 3.3, 9.6)
            if any(B[k].intersects(R) for k in T.query(R)): continue
            Q = R.buffer(20); W = [(R.distance(E[k][0]) - E[k][1]['w'] / 2, E[k][1]['cid']) for k in ET.query(Q)]
            if any(d < (.6 if c >= 12 else 2.2) for d, c in W): continue
            ray = LineString([(X + nx * 5, Z + nz * 5), (X + nx * 60, Z + nz * 60)]); road = [ray.intersection(E[k][0]).distance(Point(X, Z)) for k in ET.query(ray) if E[k][1]['cid'] <= 11 and ray.intersects(E[k][0])]
            hus = any(B[k].intersects(ray) for k in T.query(ray)); best.append(((min(road) if road else 90) + 40 * hus, X, Z, yaw))
    if not best: print('ingen plats', g.centroid); continue
    best.sort(); s = best[0]; take = [s]
    for q in best[1:]:
        if len(take) < 2 and abs(q[3] - s[3]) < .1 and 4.4 < math.hypot(q[1] - s[1], q[2] - s[2]) < 9: take.append(q)
    out.append([[round(q[1], 1), round(q[2], 1), round(q[3], 2)] for q in take]); print(round(g.centroid.x), round(g.centroid.y), out[-1], round(s[0]))
open(f'{ROOT}/src/game/depots.ts', 'w').write('/** Brandstationernas uppställningsplatser: x, z, riktning. Skapad av tools/map/larm.py ur OpenStreetMap. */\nexport const FIRE: [number, number, number][][] = ' + json.dumps(out, separators=(',', ':')) + ';\n'); print(len(out), 'stationer')
