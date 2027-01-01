"""Los Angeles River och de andra rännorna i Los Angeles. Sedan 1938 går floden i en ränna av betong: platt botten, sluttande sidor och bara en smal
rand vatten i mitten. Vid Griffith Park (Glendale Narrows) är botten naturlig, med stenar, sly och träd. Höjddatan har redan rännans form."""
import math, numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Polygon
from shapely.ops import substring, unary_union

KANAL, RANN, DIRT, DESERT = 24, 25, 16, 6   # samma nummer som M i src/world/format.ts
SMALA = ((5334, -6020), (10100, 1450))      # Glendale Narrows: mellan de här två punkterna är botten naturlig
bitar, trad = [], None


def _sick(L, bas, sv, fr):
    """Vattenrand med ojämna kanter längs linjen L: halva bredden = bas ± sv."""
    s = np.arange(0, L.length, 9.); s = np.append(s, L.length)
    if len(s) < 3: return Polygon()
    p = shapely.get_coordinates(shapely.line_interpolate_point(L, s)); d = np.gradient(p, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; n = np.c_[-d[:, 1], d[:, 0]]
    v = lambda f: bas + sv * (np.sin(s / 23. + f) * .6 + np.sin(s / 61. + f * 2.3) * .7 + np.sin(s / 9.7 + f * 5) * .25)
    return Polygon(np.r_[p + n * v(fr)[:, None], (p - n * v(fr + 2.1)[:, None])[::-1]]).buffer(0)


def init(wa, dem):
    """Går igenom kartans vatten en gång: vilka ytor är rännor, hur breda är de och var rinner vattnet."""
    global trad
    bitar.clear(); P = [(k, w) for k, w in enumerate(wa) if w[0] in ('river', 'stream', 'canal') and w[3].geom_type.endswith('Polygon') and w[2] != 'Ballona Lagoon' and w[3].area > 2500]
    LS = [q for w in wa if w[0] in ('river', 'stream', 'canal') and w[3].geom_type.endswith('LineString') for q in getattr(w[3], 'geoms', [w[3]])]; T = STRtree(LS)
    R = max((q for w in wa if w[2] == 'Los Angeles River' and w[3].geom_type.endswith('LineString') for q in getattr(w[3], 'geoms', [w[3]])), key=lambda q: q.length)
    a, b = sorted(R.project(shapely.Point(p)) for p in SMALA); vild = substring(R, a, b).buffer(150, cap_style='flat')
    for k, (s, cl, nm, g) in P:
        g = g.buffer(0); c = g.representative_point()
        if float(dem(c.x, c.y)) < 3.4: continue   # där havet når in är floden bred på riktigt
        shapely.prepare(g); L = [q for i in T.query(g, predicate='intersects') for q in _delar(LS[i].intersection(g)) if q.length > 12]; tot = sum(q.length for q in L); br = g.area / max(tot, math.sqrt(g.area)); vat = 9.2 if br > 55 else 5.5 if br > 24 else 3
        N = g.intersection(vild); B = g.difference(vild) if not N.is_empty else g
        V = [q.buffer(vat / 2, cap_style='flat') for l in L for q in _delar(l.difference(vild) if not N.is_empty else l)]; S = [_sick(q, 11.5, 5, 1.3) for l in L for q in _delar(l.intersection(vild))] if not N.is_empty else []
        sand = [_sick(q, 15, 5, 4.1) for l in L for q in _delar(l.intersection(vild))] if not N.is_empty else []
        bitar.append((k, g, dict(vatten=unary_union(V + S).intersection(g) if V or S else Polygon(), grus=unary_union(sand).intersection(N) if sand else Polygon(), vild=unary_union(sand).buffer(14).intersection(N) if sand else Polygon(), botten=g, kant=g.buffer(11, join_style='mitre'))))
    trad = STRtree([b[2]['kant'] for b in bitar]); print('rännor', len(bitar), 'st', round(sum(b[1].area for b in bitar) / 1e4), 'ha', flush=True); return {b[0] for b in bitar}


def _delar(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > 1]


def lager(RM):
    """Ytorna i ett kvarter: (botten och vatten, kanter). Den naturliga botten är markslaget torr mark, som får sly, ekar och buskar av gator.props."""
    ov, kant = [], []
    for i in trad.query(RM, predicate='intersects'):
        q = {k: v.intersection(RM) for k, v in bitar[i][2].items()}
        ov += [(RANN, q['vatten']), (DIRT, q['grus']), (DESERT, q['vild']), (KANAL, q['botten'])]; kant.append((KANAL, q['kant'], 3))
    return [x for x in ov if not x[1].is_empty], kant
