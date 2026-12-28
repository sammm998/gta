"""Trafikflyg på Harry Reid: plan vid gaterna, passagerarbryggor, taxivägar för landande och startande plan -> public/world/airport.json."""
import json, math, heapq, os, numpy as np, pyarrow.parquet as pq, shapely
from shapely.geometry import LineString, Point, Polygon; from shapely.strtree import STRtree
from config import RAW, OUT, ll2xz
R = lambda a: [round(float(v), 1) for v in np.asarray(a).ravel()]
def main():
    t = pq.read_table(f'{RAW}/osm_way.parquet'); br = []
    for k, w in zip(t['tags'].to_pylist(), t['wkt']):
        if dict(k).get('aeroway') == 'jet_bridge': g = shapely.from_wkt(str(w)); g = shapely.transform(g, lambda c: np.stack(ll2xz(c[:, 0], c[:, 1]), 1)); br.append(g if g.geom_type == 'LineString' else LineString(g.exterior.coords))
    b = pq.read_table(f'{RAW}/ov_building.parquet', columns=['wkb', 'height'])['wkb'].to_pylist(); from config import xz2ll
    lo0, la0 = xz2ll(300, 5400); lo1, la1 = xz2ll(5200, 1500); bx = shapely.box(min(lo0, lo1), min(la0, la1), max(lo0, lo1), max(la0, la1)); B = []
    for w in b:
        g = shapely.from_wkb(bytes(w))
        if bx.contains(g.centroid): B.append(shapely.transform(g, lambda c: np.stack(ll2xz(c[:, 0], c[:, 1]), 1)))
    big = [g for g in B if g.area > 2500]; T = STRtree(big); A = json.load(open(f'{OUT}/aero.json')); brid, jets, foot = [], [], []
    box = lambda c, y, l, w: Polygon([(c[0] + math.sin(y) * a * l / 2 + math.cos(y) * s * w / 2, c[1] + math.cos(y) * a * l / 2 - math.sin(y) * s * w / 2) for a, s in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    for g in br:
        p = np.asarray(g.coords)
        if not (300 < p[0][0] < 5200 and 1500 < p[0][1] < 5400): continue
        d = [min(q.distance(Point(e)) for q in (big[i] for i in T.query(Point(e).buffer(120)))) if len(T.query(Point(e).buffer(120))) else 999 for e in (p[0], p[-1])]
        if min(d) > 60: continue
        if d[0] > d[1]: p = p[::-1]
        brid.append(R(LineString(p).simplify(.6).coords)); E = p[-1]; near = min((big[i] for i in T.query(Point(E).buffer(120))), key=lambda q: q.distance(Point(E)))
        # nosen mot terminalens vägg
        C = np.asarray(near.exterior.coords if near.geom_type == 'Polygon' else max(near.geoms, key=lambda q: q.area).exterior.coords); best = None
        for a, c in zip(C[:-1], C[1:]):
            L = math.hypot(*(c - a))
            if L < 4: continue
            q = LineString([a, c]).distance(Point(E)); n = np.array([(c - a)[1], -(c - a)[0]]) / L
            n = n if near.contains(Point(*((a + c) / 2 - n * .5))) else -n; s = q - 4 * float(np.dot(E - (a + c) / 2, n) > 0) - min(L, 40) * .12
            if best is None or s < best[0]: best = (s, n)
        if best is None: continue
        n = best[1]; yaw = math.atan2(-n[0], -n[1]); f = np.array([math.sin(yaw), math.cos(yaw)]); l = np.array([f[1], -f[0]]); ok = None
        for ex in (0, .35, -.35, .7, -.7, 1.57, -1.57):
            y = yaw + ex; f = np.array([math.sin(y), math.cos(y)]); l = np.array([f[1], -f[0]]); c = E - f * 13.6 - l * 2.3; fp = box(c, y, 38, 5).union(box(c - f * 1.5, y, 9, 34))
            if any(fp.intersects(big[i]) for i in T.query(fp)) or any(fp.buffer(1.5).intersects(q) for q in foot): continue
            ok = (c, y, fp); break
        if ok: jets.append([*R(ok[0]), round(ok[1], 3), len(jets) % 4]); foot.append(ok[2])
    print('bryggor', len(brid), 'plan', len(jets))
    # --- taxigraf
    G = {}; P = {}; key = lambda p: (round(p[0] / 2), round(p[1] / 2))
    def link(a, c):
        ka, kc = key(a), key(c)
        if ka == kc: return
        P.setdefault(ka, a); P.setdefault(kc, c); d = math.hypot(a[0] - c[0], a[1] - c[1]); G.setdefault(ka, {})[kc] = d; G.setdefault(kc, {})[ka] = d
    for x in A['taxi']:
        p = np.array(x['p']).reshape(-1, 2)
        if not (0 < p[0][0] < 5200 and 1500 < p[0][1] < 5400): continue
        for a, c in zip(p[:-1], p[1:]): link(a, c)
    def path(a, c):
        D = {a: 0}; pr = {}; h = [(0, a)]
        while h:
            d, k = heapq.heappop(h)
            if k == c: break
            if d > D[k]: continue
            for m, w in G[k].items():
                if d + w < D.get(m, 1e18): D[m] = d + w; pr[m] = k; heapq.heappush(h, (d + w, m))
        if c not in D: return None
        r = [c]
        while r[-1] != a: r.append(pr[r[-1]])
        return [P[k] for k in r[::-1]]
    seg = [(k, m) for k in list(G) for m in G[k] if k < m]; SL = [LineString([P[k], P[m]]) for k, m in seg]; TS = STRtree(SL)
    for i, L in enumerate(SL):
        for j in TS.query(L, predicate='intersects'):
            if j <= i or set(seg[i]) & set(seg[j]): continue
            q = L.intersection(SL[j])
            if q.geom_type == 'Point':
                for k in (*seg[i], *seg[j]): link(P[k], (q.x, q.y))
    for k in [k for k in G if len(G[k]) == 1]:
        for j in TS.query(Point(P[k]).buffer(26)):
            if k in seg[j]: continue
            q = SL[j].interpolate(SL[j].project(Point(P[k]))); link(P[k], (q.x, q.y)); [link(P[m], (q.x, q.y)) for m in seg[j]]
    # största sammanhängande delen
    seen, comp = set(), []
    for k in G:
        if k in seen: continue
        st, c = [k], []; seen.add(k)
        while st:
            q = st.pop(); c.append(q)
            for m in G[q]:
                if m not in seen: seen.add(m); st.append(m)
        comp.append(c)
    comp.sort(key=len, reverse=True); print('delar', [len(c) for c in comp[:6]]); main_ = set(comp[0])
    K = list(main_); PT = STRtree([Point(P[k]) for k in K]); near = lambda q: K[int(PT.nearest(Point(q)))]
    rw = {r['ref']: np.array(r['p']).reshape(2, 2) for r in A['run'] if r['w'] == 46 and abs(r['p'][1]) < 5000}
    # landar västerut på 26L, startar västerut på 26R eller norrut på 01R; plats = fri uppställning längs taxivägen
    L26, T26 = rw['08R/26L'], rw['08L/26R']; routes = []; east = lambda r: (r[0], r[1]) if r[0][0] > r[1][0] else (r[1], r[0]); a0, a1 = east(L26); d0, d1 = east(T26)
    free = []
    for g in jets: c = np.array(g[:2]); f = np.array([math.sin(g[2]), math.cos(g[2])]); free.append((c - f * 34, g))
    rng = np.random.default_rng(4); order = rng.permutation(len(free)); used = set()
    for i in order:
        if len(routes) >= 5: break
        s, g = free[i]; k = near(s)
        if math.hypot(P[k][0] - s[0], P[k][1] - s[1]) > 60: continue
        ex = near(a0 + (a1 - a0) * .66); hold = near(d0 + (d1 - d0) * .02 + np.array([0, 60 if s[1] > d0[1] else -60])); p1, p2 = path(ex, k), path(k, hold)
        if not p1 or not p2: continue
        nose = np.array(g[:2]); r1 = LineString([a0 + (a1 - a0) * .62, *p1[1:], nose]).simplify(.8); r2 = LineString([nose, *p2, d0 + (d1 - d0) * .035, d0 + (d1 - d0) * .06]).simplify(.8)
        if r1.length > 7500 or r2.length > 8000: continue
        used.add(i); routes.append(dict(gate=[*g[:3]], inn=R(r1.coords), ut=R(r2.coords))); print('rutt', R(nose), round(r1.length), round(r2.length))
    jets = [j for i, j in enumerate(jets) if i not in used]
    json.dump(dict(bridges=brid, jets=jets, routes=routes, land=R([a0, a1]), start=R([d0, d1])), open(f'{OUT}/airport.json', 'w'), separators=(',', ':')); print(len(jets), 'plan', len(routes), 'rutter', os.path.getsize(f'{OUT}/airport.json'))
main()
