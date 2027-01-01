"""Byggarbetsplatser: planket runt tomten och hur högt det halvfärdiga huset hunnit. Ritas i src/world/byggplats.ts."""
import hashlib
import numpy as np, shapely
from config import STAD
from shapely import Polygon
from shapely.geometry.polygon import orient


# de stora flygplatsernas plattor: kartan har byggen där som skulle ställa plank mitt bland planen
FLYG = dict(la=[(-7500, 16850, -5250, 18250)], nyc=[(9000, -2250, 10950, -950)])


def _ytor(g):
    return [p for p in ([g] if g.geom_type == 'Polygon' else getattr(g, 'geoms', [])) if p.geom_type == 'Polygon' and not p.is_empty]


def ut(out, D, R, RM, rel, U, gang, foot, park):
    """xb: hörn i planket, hörn i bjälklaget, våningar, frö. xv: hörnen."""
    xb, xv = [], []; upptaget = shapely.union_all([U.buffer(.4), gang, foot.buffer(1.2), park])
    for k in D.luT.query(RM, predicate='intersects'):
        s, cl, nm, g = D.lu[k]
        if cl != 'construction' or not g.geom_type.endswith('Polygon') or g.area > 60000: continue
        for p in _ytor(shapely.difference(g.buffer(0).intersection(RM), upptaget).buffer(-1.5).buffer(1.2, join_style='mitre')):
            if p.area < 220 or not R.contains(p.centroid): continue
            r = orient(Polygon(p.exterior).simplify(.5), 1.0); q = r.buffer(-3.2, join_style='mitre').simplify(1.0); q = max(_ytor(q), key=lambda a: a.area, default=None)
            if r.is_empty or not r.is_valid or any(a <= r.centroid.x <= c and b <= r.centroid.y <= d for a, b, c, d in FLYG.get(STAD, [])): continue
            h = int(hashlib.md5(f'{r.centroid.x:.0f},{r.centroid.y:.0f}'.encode()).hexdigest()[:6], 16); v = 0; hv = []
            if q is not None and q.area > 160 and q.is_valid and q.area / q.minimum_rotated_rectangle.area > .55 and q.area < 9000:
                N = [D.bl[i][4] or 0 for i in D.bT.query(r.buffer(70)) if (D.bl[i][4] or 0) > 5]; m = float(np.percentile(N, 75)) if N else 9
                v = int(np.clip(m * (.45 + (h % 97) / 97 * .5) / 3.7, 2, 26)); v = min(v, 4 + int(q.area / 55)); hv = np.asarray(orient(q, 1.0).exterior.coords)[:-1]
            a = np.asarray(r.exterior.coords)[:-1]; xb.append([len(a), len(hv), v, h & 65535]); xv.append(rel(a))
            if len(hv): xv.append(rel(hv))
    if xb: out.put('xb', np.array(xb, np.int32).ravel()); out.put('xv', np.concatenate(xv).astype(np.int32).ravel())
