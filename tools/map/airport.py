"""Trafikflyg: plan vid gaterna, passagerarbryggor, taxivägar för landande och startande plan -> public/<stad>/airport.json.
   python airport.py (Harry Reid), STAD=nyc (LaGuardia), STAD=la (LAX). Körs efter aero.py."""
import json, math, heapq, os, numpy as np, pyarrow.parquet as pq, shapely
from shapely.geometry import LineString, Point, Polygon; from shapely.strtree import STRtree
from config import RAW, OUT, ll2xz, STAD
# ruta (x0, z0, x1, z1) runt flygplatsen; ben = (landningsbana, landar från, startbana, startar från, vilka gater, antal). Las Vegas har sina banor längre ner.
FALT = dict(vegas=dict(ruta=(300, 1500, 5200, 5400)),
    # LaGuardia: landar på 22 in över vattnet från nordost, startar på 13 mot sydost
    nyc=dict(ruta=(8300, -3400, 11300, -700), ben=[('04/22', 'n', '13/31', 'w', lambda p: True, 5)]),
    # LAX: fyra banor, allt går västerut mot havet. Ytterbanorna tar landningarna, innerbanorna starterna
    la=dict(ruta=(-9300, 16300, -3500, 19000), stora=lambda p: p[0] < -6480, ben=[('06L/24R', 'e', '06R/24L', 'e', lambda p: p[1] < 17420, 3), ('07R/25L', 'e', '07L/25R', 'e', lambda p: p[1] >= 17420, 3)]))[STAD]
X0, Z0, X1, Z1 = FALT['ruta']
R = lambda a: [round(float(v), 1) for v in np.asarray(a).ravel()]
def main():
    t = pq.read_table(f'{RAW}/osm_way.parquet'); br = []
    for k, w in zip(t['tags'].to_pylist(), t['wkt']):
        if dict(k).get('aeroway') == 'jet_bridge': g = shapely.from_wkt(str(w)); g = shapely.transform(g, lambda c: np.stack(ll2xz(c[:, 0], c[:, 1]), 1)); br.append(g if g.geom_type == 'LineString' else LineString(g.exterior.coords))
    b = pq.read_table(f'{RAW}/ov_building.parquet', columns=['wkb', 'height'])['wkb'].to_pylist(); from config import xz2ll
    lo0, la0 = xz2ll(X0, Z1); lo1, la1 = xz2ll(X1, Z0); bx = shapely.box(min(lo0, lo1), min(la0, la1), max(lo0, lo1), max(la0, la1)); B = []
    b = shapely.from_wkb(np.array([bytes(w) for w in b], object)); ce = shapely.centroid(b)
    for g in b[shapely.contains(bx, ce)]: B.append(shapely.transform(g, lambda c: np.stack(ll2xz(c[:, 0], c[:, 1]), 1)))
    big = [g for g in B if g.area > 2500]; T = STRtree(big); A = json.load(open(f'{OUT}/aero.json')); brid, jets, foot = [], [], []
    box = lambda c, y, l, w: Polygon([(c[0] + math.sin(y) * a * l / 2 + math.cos(y) * s * w / 2, c[1] + math.cos(y) * a * l / 2 - math.sin(y) * s * w / 2) for a, s in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    def vagg(E, hus):
        """Riktningen ut från terminalens vägg vid punkten E."""
        C = np.asarray(hus.exterior.coords if hus.geom_type == 'Polygon' else max(hus.geoms, key=lambda q: q.area).exterior.coords); best = None
        for a, c in zip(C[:-1], C[1:]):
            L = math.hypot(*(c - a))
            if L < 4: continue
            q = LineString([a, c]).distance(Point(E)); n = np.array([(c - a)[1], -(c - a)[0]]) / L
            n = n if hus.contains(Point(*((a + c) / 2 - n * .5))) else -n; s = q - 4 * float(np.dot(E - (a + c) / 2, n) > 0) - min(L, 40) * .12
            if best is None or s < best[0]: best = (s, n)
        return best and best[1]
    def stall(E, yaws, k=(1, 1)):
        """Ställer planet med främre vänstra dörren vid E. k = hur mycket bredare och längre än ett vanligt plan."""
        for y in yaws:
            f = np.array([math.sin(y), math.cos(y)]); l = np.array([f[1], -f[0]]); c = E - f * 13.6 * k[1] - l * 2.3 * k[0]; fp = box(c, y, 38 * k[1], 5 * k[0]).union(box(c - f * 1.5, y, 9 * k[1], 34 * k[0]))
            if any(fp.intersects(big[i]) for i in T.query(fp)) or any(fp.buffer(1.5).intersects(q) for q in foot): continue
            return c, y, fp
    narm = lambda e, r=120: min(((big[i].distance(Point(e)), i) for i in T.query(Point(e).buffer(r))), default=(999, -1)); K = []
    for g in br:
        p = np.asarray(g.coords)
        if not (X0 < p[0][0] < X1 and Z0 < p[0][1] < Z1): continue
        d = [narm(p[0])[0], narm(p[-1])[0]]
        if min(d) > 60: continue
        if d[0] > d[1]: p = p[::-1]
        K.append((p, False))
    if STAD != 'vegas':
        # gater som kartan känner till men som saknar brygga
        import duckdb; L = [LineString(p) for p, _ in K]
        for (w,) in duckdb.sql(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class='airport_gate'").fetchall():
            q = shapely.from_wkb(bytes(w)).centroid; q = np.array(ll2xz(q.x, q.y), float)
            if not (X0 < q[0] < X1 and Z0 < q[1] < Z1) or any(b.distance(Point(q)) < 24 for b in L): continue
            dd, i = narm(q, 40)
            if i < 0: continue
            g = big[i] if big[i].geom_type == 'Polygon' else max(big[i].geoms, key=lambda u: u.area); e = g.exterior.interpolate(g.exterior.project(Point(q))); e = np.array([e.x, e.y]); n = vagg(e + (e - q) * .01, g)
            if n is None: continue
            p = np.array([e, e + n * 20]); K.append((p, True)); L.append(LineString(p))
        # två bryggor tätt ihop = ett stort långdistansplan
        tagna = set()
        for i in range(len(K)):
            for j in range(len(K)):
                if i == j or i in tagna or j in tagna or K[i][1] or K[j][1]: continue
                a, c = K[i][0][-1], K[j][0][-1]; v = a - c; m = math.hypot(*v)
                if not 9 < m < 27: continue
                n = vagg(a, big[narm(a)[1]])
                if n is None or float(np.dot(v / m, -n)) < .35: continue
                y = math.atan2(-n[0], -n[1]); ok = stall(a, [y, math.atan2(*v), y + .25, y - .25], (1.45, 1.6))
                if ok: jets.append([*R(ok[0]), round(ok[1], 3), len(jets) % 4, 1]); foot.append(ok[2]); tagna |= {i, j}; brid += [R(LineString(K[q][0]).simplify(.6).coords) for q in (i, j)]
        print('stora plan', len(jets)); K = [k for i, k in enumerate(K) if i not in tagna]
    for p, egen in K:
        E = p[-1]; n = vagg(E, big[narm(E)[1]]); ok = None
        if n is not None: yaw = math.atan2(-n[0], -n[1]); ok = stall(E, [yaw + e for e in (0, .35, -.35, .7, -.7, 1.57, -1.57)])
        # internationella terminalen: långdistansplan där de får plats
        stor = n is not None and FALT.get('stora', lambda p: False)(E) and stall(E, [yaw, yaw + .2, yaw - .2], (1.45, 1.6))
        if stor: ok = stor
        if not egen or ok: brid.append(R(LineString(p).simplify(.6).coords))
        if ok: jets.append([*R(ok[0]), round(ok[1], 3), len(jets) % 4, *([1] if stor else [])]); foot.append(ok[2])
    print('bryggor', len(brid), 'plan', len(jets))
    # --- taxigraf
    G = {}; P = {}; key = lambda p: (round(p[0] / 2), round(p[1] / 2))
    def link(a, c):
        ka, kc = key(a), key(c)
        if ka == kc: return
        P.setdefault(ka, a); P.setdefault(kc, c); d = math.hypot(a[0] - c[0], a[1] - c[1]); G.setdefault(ka, {})[kc] = d; G.setdefault(kc, {})[ka] = d
    for x in A['taxi']:
        p = np.array(x['p']).reshape(-1, 2)
        if not ((0 if STAD == 'vegas' else X0) < p[0][0] < X1 and Z0 < p[0][1] < Z1): continue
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
    rw = {}
    for q in A['run']:
        p = np.array(q['p']).reshape(2, 2)
        if STAD == 'vegas' and not (q['w'] == 46 and abs(q['p'][1]) < 5000): continue
        if STAD == 'vegas': rw[q['ref']] = p; continue
        if not (X0 < p[0][0] < X1 and Z0 < p[0][1] < Z1): continue
        # banor i flera bitar: de två punkter som ligger längst isär
        u = np.concatenate([rw[q['ref']], p]) if q['ref'] in rw else p; D = np.hypot(*(u[:, None] - u[None]).transpose(2, 0, 1)); i, j = np.unravel_index(D.argmax(), D.shape); rw[q['ref']] = np.array([u[i], u[j]])
    # Las Vegas: landar västerut på 26L, startar västerut på 26R; plats = fri uppställning längs taxivägen
    sida = dict(e=lambda q: -q[0], w=lambda q: q[0], n=lambda q: q[1], s=lambda q: -q[1]); fran = lambda q, v: sorted(q, key=sida[v]); routes = []
    free = []
    for g in jets: c = np.array(g[:2]); f = np.array([math.sin(g[2]), math.cos(g[2])]); free.append((c - f * 34, g))
    rng = np.random.default_rng(4); order = rng.permutation(len(free)); used = set()
    for lb, lv, sb, sv, vilka, antal in FALT.get('ben') or [('08R/26L', 'e', '08L/26R', 'e', lambda p: True, 5)]:
        a0, a1 = fran(rw[lb], lv); d0, d1 = fran(rw[sb], sv); n0 = len(routes)
        for i in order:
            if len(routes) - n0 >= antal: break
            s, g = free[i]; k = near(s)
            if i in used or len(g) > 4 or not vilka(g) or math.hypot(P[k][0] - s[0], P[k][1] - s[1]) > 60: continue
            ex = near(a0 + (a1 - a0) * .66); hold = near(d0 + (d1 - d0) * .02 + np.array([0, 60 if s[1] > d0[1] else -60])); p1, p2 = path(ex, k), path(k, hold)
            if not p1 or not p2: continue
            nose = np.array(g[:2]); r1 = LineString([a0 + (a1 - a0) * .62, *p1[1:], nose]).simplify(.8); r2 = LineString([nose, *p2, d0 + (d1 - d0) * .035, d0 + (d1 - d0) * .06]).simplify(.8)
            if r1.length > 7500 or r2.length > 8000: continue
            used.add(i); o = dict(gate=[*g[:3]], inn=R(r1.coords), ut=R(r2.coords)); print('rutt', R(nose), round(r1.length), round(r2.length))
            if STAD != 'vegas': o |= dict(land=R([a0, a1]), start=R([d0, d1]))
            routes.append(o)
    jets = [j for i, j in enumerate(jets) if i not in used]; ut = dict(bridges=brid, jets=jets, routes=routes, land=R([a0, a1]), start=R([d0, d1]))
    if STAD != 'vegas': u = np.array([j[:2] for j in jets]); m = (u.min(0) + u.max(0)) / 2; ut |= dict(mitt=R(m), rad=round(float(np.hypot(*(u - m).T).max())))
    json.dump(ut, open(f'{OUT}/airport.json', 'w'), separators=(',', ':')); print(len(jets), 'plan', len(routes), 'rutter', ut.get('mitt'), ut.get('rad'), os.path.getsize(f'{OUT}/airport.json'))
main()
