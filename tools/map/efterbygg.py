"""Det som läggs till i kvarteren efter build.py: trottoarlampor, bänkar, papperskorgar och tidningsställ längs the Strip samt hotellens trädgårdar. Ändrar public/world/c/*.bin.
  python tools/map/efterbygg.py            # behöver data/cache/prep.pkl. Kan köras om: det som lades till förra gången tas bort först (rubriken 'bas' i filen).
  Kör sedan python tools/map/lampspill.py (lampor som lyser över kvartersgränser).
"""
import gzip, json, math, os, pickle, sys
from collections import defaultdict
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from config import *
CACHE = f'{ROOT}/data/cache'; OUT = f'{ROOT}/public/world'; STEG, S = 24.0, 50   # meter mellan lamporna, heltal per meter i filen
LAMP, SIGNAL, BIN, BENCH, NEWS, PARKED = 0, 2, 5, 6, 14, 16; GRUPP = 44.0   # meter mellan bänkgrupperna
ROAD, GRASS, GRAVEL, DESERT, WATER, DIRT = 0, 4, 5, 6, 13, 16; PALM, DATE, MESQ, PINE, SHRUB, AGAVE, OLEA = 0, 1, 2, 3, 4, 5, 10
# Trädgårdar: hotell, ruta (x0, z0, x1, z1), marksorter som blir gräs, kvadratmeter per planta, blandning. The Mirage är en byggarbetsplats på dagens karta, men i spelet står hotellet kvar med sin tropiska trädgård.
TRADGARD = [('mirage', (-480, -1070, 130, -540), (DIRT,), 52, [(PALM, .34), (DATE, .10), (OLEA, .26), (SHRUB, .20), (MESQ, .10)]),
            ('wynn', (404, -1346, 490, -1252), (GRASS,), 12.5, [(PINE, .62), (MESQ, .06), (OLEA, .10), (SHRUB, .22)])]

# Stenlagda promenader: (ruta x0, z0, x1, z1), marksorter som blir stenplattor. Buskar, agaver och stenar där tas bort, träden står kvar. Bellagios strandpromenad: räcket byggs i src/world/promenad.ts.
PLATTOR = [((-56, 60, -24, 376), (GRAVEL,))]; PLAZA = 3; ROCK, CACT = 8, 9

# Hus i kartan som egentligen är något annat och ritas av spelet: Luxors obelisk (src/world/skyltar.ts).
BORT = [(-47.4, 2141.1)]

# Konstgjorda berg som kartan saknar: mitt x, z, halvaxlar (längs, tvärs), riktning längs (dx, dz), höjd. Höjden läggs i kvarterets terräng, så att man kan gå dit och träden står rätt.
# Wynn: det skogsklädda berget mellan the Strip och Lake of Dreams. Ändras måtten: hämta först tillbaka kvarterets fil ur git.
KULLAR = [(446, -1298, 43, 28, .4, -.917, 18.5)]


# Dammar som kartan saknar: mitt x, z, halvaxlar öst och syd, strandens höjd. Marken planas ut runt om, gräs och grus innanför blir vatten, gångar och vägar ligger kvar. Stenar längs stranden.
# Mirage: lagunen runt vulkanen.
DAMMAR = [(16, -746, 30, 48, 8.5)]


def strand(k, ut=0.0, n=72):
    x0, z0, a, b, _ = k; r = lambda w: 1 + .06 * math.sin(3 * w + 1) + .04 * math.sin(7 * w + 2)
    return Polygon([(x0 + math.cos(w) * (a * r(w) + ut), z0 + math.sin(w) * (b * r(w) + ut)) for w in np.linspace(0, 2 * math.pi, n + 1)[:-1]])


def stada(h, d):
    """tar bort allt efterbygg lagt till sist, så att kvarterets egna delar kan ändras"""
    if 'bas' in h:
        B = h.pop('bas'); d = d[:B['len']]; h['a']['pp'] = B['pp']; h['a']['tr'] = B['tr']
        if B['tr'] is None: del h['a']['tr']
        for i, m in B['pm']: d[h['a']['pm'][1] + i] = m
    return d


def hojder(h, d, cx, cz, f):
    _, o, n = h['a']['h']; H = np.frombuffer(bytes(d), '<u2', n, o).reshape(51, 51) * .02 + h['lo']; H0 = H.copy()
    for j in range(51):
        for i in range(51): H[j, i] = f(cx * CHUNK + i * 10, cz * CHUNK + j * 10, H[j, i])
    assert H.min() >= h['lo'] - .01; d[o:o + n * 2] = np.round(np.maximum(0, H - h['lo']) * 50).astype('<u2').tobytes(); h['hi'] = round(max(h['hi'], float(H.max())), 2)
    # fotgängarnas gångnät sparar sina egna höjder: flytta dem lika mycket
    def mark(G, x, z): u, v = min(49, int(x // 10)), min(49, int(z // 10)); a, b = x / 10 - u, z / 10 - v; return (G[v, u] * (1 - a) + G[v, u + 1] * a) * (1 - b) + (G[v + 1, u] * (1 - a) + G[v + 1, u + 1] * a) * b
    kx, kz = int(cx * CHUNK // 1000), int(cz * CHUNK // 1000); p = f'{OUT}/walk/{kx}_{kz}.bin'
    if not os.path.exists(p): return
    wh, wd = las(p); wd = bytearray(wd); _, o, n = wh['a']['p']; P = np.frombuffer(bytes(wd), '<i4', n, o).reshape(-1, 3).copy(); k = 0
    for q in P:
        x, z = q[0] / 20 + (kx * 1000 - cx * CHUNK), q[1] / 20 + (kz * 1000 - cz * CHUNK)
        if not (0 <= x < CHUNK and 0 <= z < CHUNK): continue
        a, b = mark(H0, x, z), mark(H, x, z)
        if abs(b - a) > .02 and abs(q[2] / 20 - a) < .4: q[2] += round((b - a) * 20); k += 1
    if k: wd[o:o + n * 4] = P.astype('<i4').tobytes(); skriv(p, wh, bytes(wd)); print(cx, cz, k, 'punkter i gångnätet flyttade')


def byt(h, d, cx, cz, yta, mat, ej=None, bara=None):
    """marken innanför ytan byter slag; lampor, skyltar och träd där tas bort"""
    A = lambda k, t: np.frombuffer(bytes(d), t, h['a'][k][2], h['a'][k][1]); pm, pr, pc, pv = A('pm', 'u1'), A('pr', '<u2'), A('pc', '<u2'), A('pv', '<i2').reshape(-1, 2) / S; ri = vi = 0; M, R, C, V, blev, tagit = [], [], [], [], defaultdict(float), []
    def ut(m, g):
        for p in getattr(g, 'geoms', [g]):
            if p.geom_type != 'Polygon' or p.area < .3: continue
            p = shapely.geometry.polygon.orient(p, 1); rr = [p.exterior, *p.interiors]; M.append(m); R.append(len(rr))
            for q in rr: c = np.round((np.array(q.coords)[:-1] - [cx * CHUNK, cz * CHUNK]) * S).astype('<i2'); C.append(len(c)); V.append(c)
    for i, m in enumerate(pm.tolist()):
        rr = []
        for _ in range(pr[i]): rr.append(pv[vi:vi + pc[ri]] + [cx * CHUNK, cz * CHUNK]); vi += pc[ri]; ri += 1
        g = Polygon(rr[0], [q for q in rr[1:] if len(q) > 2]).buffer(0) if len(rr[0]) > 2 else None; s = g.intersection(yta) if g is not None else None
        if s is None or s.area < .5 or ej and m in ej or bara and m not in bara: M.append(m); R.append(len(rr)); C += [len(q) for q in rr]; V += [np.round((q - [cx * CHUNK, cz * CHUNK]) * S).astype('<i2') for q in rr]; continue
        blev[m] += s.area; tagit.append(s); ut(m, g.difference(yta))
        if mat != WATER: ut(mat, s)
    if mat == WATER: ut(mat, shapely.unary_union([t.buffer(.03) for t in tagit]).buffer(-.03))
    for k2, q, t in (('pm', M, 'u1'), ('pr', R, '<u2'), ('pc', C, '<u2'), ('pv', np.vstack(V).ravel(), '<i2')):
        while len(d) % 4: d += b'\0'
        q = np.array(q, t); h['a'][k2] = [t.strip('<'), len(d), int(q.size)]; d += q.tobytes()
    bort = shapely.unary_union(tagit)
    for k2 in ('pp', 'tr'):
        if not h['a'].get(k2): continue
        q = np.frombuffer(bytes(d), '<i4', h['a'][k2][2], h['a'][k2][1]).reshape(-1, 5); q = q[[not bort.contains(Point(t[1] / S + cx * CHUNK, t[2] / S + cz * CHUNK)) for t in q]]
        while len(d) % 4: d += b'\0'
        h['a'][k2] = ['i4', len(d), int(q.size)]; d += q.astype('<i4').tobytes()
    return dict(blev)


def kulle(h, d, cx, cz):
    for k in KULLAR:
        x0, z0, a, b, tx, tz, top = k
        if math.floor(x0 / CHUNK) != cx or math.floor(z0 / CHUNK) != cz or h.get('kulle') == list(k): continue
        assert 'kulle' not in h, 'hämta kvarteret ur git först'
        d = stada(h, d)
        def f(X, Z, y):
            x, z = X - x0, Z - z0; u, v = (x * tx + z * tz) / a, (-x * tz + z * tx) / b; q = math.hypot(u, v) * (1 + .07 * math.sin(math.atan2(v, u) * 3 + 1))
            return y + top * (1 - q * q) ** 1.15 * (1 + .12 * math.sin(x * .13) * math.cos(z * .11)) if q < 1 else y
        hojder(h, d, cx, cz, f); ell = Polygon([(x0 + tx * a * .97 * math.cos(w) - tz * b * .97 * math.sin(w), z0 + tz * a * .97 * math.cos(w) + tx * b * .97 * math.sin(w)) for w in np.linspace(0, 2 * math.pi, 49)[:-1]])
        print(cx, cz, 'berg', byt(h, d, cx, cz, ell, GRASS, ej=(ROAD, WATER))); h['kulle'] = list(k)
    for k in DAMMAR:
        yta = strand(k); x0, z0, x1, z1 = yta.buffer(42).bounds
        if x1 < cx * CHUNK or x0 > (cx + 1) * CHUNK or z1 < cz * CHUNK or z0 > (cz + 1) * CHUNK or h.get('damm') == list(k): continue
        assert 'damm' not in h, 'hämta kvarteret ur git först'
        d = stada(h, d)
        def g(X, Z, y):
            t = max(0, min(1, (yta.distance(Point(X, Z)) - 12) / 28)); t = t * t * (3 - 2 * t); return k[4] * (1 - t) + y * t
        hojder(h, d, cx, cz, g); print(cx, cz, 'damm', byt(h, d, cx, cz, yta, WATER, bara=(GRASS, GRAVEL, DESERT, DIRT))); h['damm'] = list(k)
    return h, d


def las(p):
    b = gzip.decompress(open(p, 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); return h, b[4 + n:]


def skriv(p, h, d):
    j = json.dumps(h, separators=(',', ':')).encode()
    while (len(j) + 4) % 4: j += b' '
    open(p, 'wb').write(gzip.compress(len(j).to_bytes(4, 'little') + j + d, 9, mtime=0))


def main():
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); W = n.ways; hus = STRtree([b[10] for b in bl])
    gator = [(LineString(e['q']), W[e['w']]['w'] / 2) for e in n.edges if W[e['w']]['cid'] <= 13 and not W[e['w']]['tunnel']]; GT = STRtree([g for g, _ in gator])
    dorr = [h['door'] for h in json.load(open(f'{OUT}/hotels.json'))['hotels'] if h.get('door')]; ny = []
    for e in n.edges:
        w = W[e['w']]; q = np.asarray(e['q'])
        if w['nm'] != 'South Las Vegas Boulevard' or w['bridge'] or w['tunnel'] or not (-2750 < q[:, 1].mean() < 3750): continue
        L = LineString(q); d = 6.0
        while d < L.length - 4:
            for sida in (1,) if w['ow'] else (1, -1):
                p, a, b = L.interpolate(d), L.interpolate(max(0, d - .5)), L.interpolate(min(L.length, d + .5)); tx, tz = b.x - a.x, b.y - a.y; l = math.hypot(tx, tz) or 1; tx, tz = tx / l, tz / l; o = sida * (w['w'] / 2 + 1.5); x, z = p.x - tz * o, p.y + tx * o; P = Point(x, z)
                if any(math.hypot(x - u[0], z - u[1]) < STEG - 3 for u in ny) or any(gator[i][0].distance(P) < gator[i][1] + .9 for i in GT.query(P.buffer(22))) or any(bl[i][10].distance(P) < 1.2 for i in hus.query(P.buffer(3))): continue
                ny.append((x, z, math.atan2(tx, tz)))
            d += 6.0
    # bänk och papperskorg med ryggen mot gatan, var tredje grupp har tidningsställ. Fritt från korsande gator, hus, lampor och entréer.
    mob, mitt = [], []; fri = lambda P, r: not any(gator[i][0].distance(P) < gator[i][1] + .75 for i in GT.query(P.buffer(22))) and not any(bl[i][10].distance(P) < r for i in hus.query(P.buffer(4)))
    for e in n.edges:
        w = W[e['w']]; q = np.asarray(e['q'])
        if w['nm'] != 'South Las Vegas Boulevard' or w['bridge'] or w['tunnel'] or not (-2750 < q[:, 1].mean() < 3750): continue
        L = LineString(q); d = 5.0
        while d < L.length - 5:
            for sida in (1,) if w['ow'] else (1, -1):
                def pa(s, ut=1.35):
                    p, a, b = L.interpolate(s), L.interpolate(max(0, s - .5)), L.interpolate(min(L.length, s + .5)); tx, tz = b.x - a.x, b.y - a.y; l = math.hypot(tx, tz) or 1; o = sida * (w['w'] / 2 + ut); return p.x - tz / l * o, p.y + tx / l * o, math.atan2(-tz * sida, tx * sida)
                x, z, a = pa(d)
                if any(math.hypot(x - u[0], z - u[1]) < GRUPP for u in mitt): continue
                G = [(BENCH, *pa(d)), (BIN, *pa(d + 1.6))] + ([(NEWS, *pa(d - 2.6))] if len(mitt) % 3 == 0 else [])
                if any(not fri(Point(g[1], g[2]), 1.4) or any(math.hypot(g[1] - u[0], g[2] - u[1]) < 1.7 for u in ny) or any(abs((g[1] - t[0]) * t[3] - (g[2] - t[1]) * t[2]) < 26 and -6 < (g[1] - t[0]) * t[2] + (g[2] - t[1]) * t[3] < 34 for t in dorr) for g in G): continue
                mitt.append((x, z)); mob += G
            d += 3.0
    per = defaultdict(list)
    for x, z, a in ny: per[math.floor(x / CHUNK), math.floor(z / CHUNK)].append((LAMP, x, z, a))
    for g in mob: per[math.floor(g[1] / CHUNK), math.floor(g[2] / CHUNK)].append(g)
    # trädgårdar: marken blir gräs och får plantor, fritt från hus, entréer och vulkanens lagun
    H = {h['id']: h for h in json.load(open(f'{OUT}/hotels.json'))['hotels']}; gron = defaultdict(list); R0 = np.random.default_rng(7); hh = [Polygon(p).buffer(2.5) for h in H.values() for p in h['pod'] + [t['p'] for t in h['tow']]]; HT = STRtree(hh)
    for hid, (x0, z0, x1, z1), frm, yta, bl_ in TRADGARD:
        for cx in range(math.floor(x0 / CHUNK), math.floor(x1 / CHUNK) + 1):
            for cz in range(math.floor(z0 / CHUNK), math.floor(z1 / CHUNK) + 1): gron[cx, cz].append((hid, box(x0, z0, x1, z1), frm, yta, bl_))
    plat = defaultdict(list)
    for (x0, z0, x1, z1), frm in PLATTOR:
        for cx in range(math.floor(x0 / CHUNK), math.floor(x1 / CHUNK) + 1):
            for cz in range(math.floor(z0 / CHUNK), math.floor(z1 / CHUNK) + 1): plat[cx, cz].append((box(x0, z0, x1, z1), frm))
    tot = trad = 0
    for cx, cz in sorted(set(per) | set(gron) | set(plat)):
        p = f'{OUT}/c/{cx}_{cz}.bin'
        if not os.path.exists(p): continue
        h, d = las(p); h, d = kulle(h, bytearray(d), cx, cz); forr = 'bas' in h; bas = h.setdefault('bas', dict(len=len(d), pp=h['a']['pp'], tr=h['a'].get('tr'), pm=[])); d = d[:bas['len']]; h['a']['pp'] = bas['pp']; h['a']['tr'] = bas['tr']; pmo = h['a']['pm'][1]
        if bas['tr'] is None: del h['a']['tr']
        for i, m in bas['pm']: d[pmo + i] = m
        for bx_, bz_ in BORT:
            if math.floor(bx_ / CHUNK) != cx or math.floor(bz_ / CHUNK) != cz or 'bb' not in h['a']: continue
            (_, ob, nb), (_, ov, nv) = h['a']['bb'], h['a']['bv']; bb = np.frombuffer(bytes(d), '<i4', nb, ob).reshape(-1, 10); bv = np.frombuffer(bytes(d), '<i2', nv, ov).reshape(-1, 2); i0 = 0; kb, kv = [], []
            for r in bb.tolist():
                m = sum(r[5:5 + r[4]]); q = bv[i0:i0 + r[5]] / S + [cx * CHUNK, cz * CHUNK]
                if Polygon(q).contains(Point(bx_, bz_)): print(cx, cz, 'tar bort hus', r[:2])
                else: kb.append(r); kv.append(bv[i0:i0 + m])
                i0 += m
            kb = np.array(kb, '<i4').ravel(); kv = np.vstack(kv).astype('<i2').ravel(); d[ob:ob + kb.nbytes] = kb.tobytes(); d[ov:ov + kv.nbytes] = kv.tobytes(); h['a']['bb'] = ['i4', ob, int(kb.size)]; h['a']['bv'] = ['i2', ov, int(kv.size)]
        bas['pm'] = []; A = lambda k, t: np.frombuffer(bytes(d), t, h['a'][k][2], h['a'][k][1])
        def lagg(k, rader, n):
            nonlocal d
            while len(d) % 4: d += b'\0'
            q = np.vstack([A(k, '<i4').reshape(-1, n), np.array(rader, '<i4').reshape(-1, n)]) if h['a'].get(k) else np.array(rader, '<i4'); h['a'][k] = ['i4', len(d), int(q.size)]; d += q.astype('<i4').tobytes()
        add = []; pp = A('pp', '<i4').reshape(-1, 5)
        for t, x, z, a in per.get((cx, cz), []):
            X, Z = x - cx * CHUNK, z - cz * CHUNK; D = np.hypot(pp[:, 1] / S - X, pp[:, 2] / S - Z); nara = {LAMP: 7, 1: 8, SIGNAL: 4, PARKED: 0}
            if any(k < (nara.get(int(v), 1.6) if t == LAMP else 0 if v == PARKED else 1.7) for k, v in zip(D, pp[:, 0]) if k < 9): continue
            add.append([t, round(X * S), round(Z * S), int(round((a % (2 * math.pi)) / (2 * math.pi) * 65535)), 1])
        plant = []
        if gron.get((cx, cz)):
            pm, pr, pc, pv = A('pm', 'u1').copy(), A('pr', '<u2'), A('pc', '<u2'), A('pv', '<i2').reshape(-1, 2) / S; ri = vi = 0; ps = pp[pp[:, 0] != PARKED][:, 1:3] / S
            for i, m in enumerate(pm):
                rr = []
                for _ in range(pr[i]): rr.append(pv[vi:vi + pc[ri]] + [cx * CHUNK, cz * CHUNK]); vi += pc[ri]; ri += 1
                for hid, B, frm, yta, bl_ in gron[cx, cz]:
                    if m not in frm or len(rr[0]) < 3: continue
                    g = Polygon(rr[0], rr[1:]).buffer(0).intersection(B)
                    if g.area < .5 * Polygon(rr[0], rr[1:]).buffer(0).area or g.area < 4: continue
                    bas['pm'].append([i, int(m)]); d[pmo + i] = GRASS; g = g.buffer(-.7); hd = H[hid]['door']; la = H[hid].get('at')
                    if g.is_empty: continue
                    rnd = R0 if hid == 'mirage' else np.random.default_rng(i * 977 + len(hid))   # varje trädgård har sin egen slump
                    bx = g.bounds; n = int(rnd.poisson(g.area / yta)); k = 0; pts = []
                    while len(pts) < n and k < n * 12:
                        k += 1; x, z = bx[0] + rnd.random() * (bx[2] - bx[0]), bx[1] + rnd.random() * (bx[3] - bx[1]); P = Point(x, z)
                        if x < -210 and rnd.random() > .3: n -= .7; continue   # tätast mot gatan
                        if not g.contains(P) or len(HT.query(P, predicate='within')) or len(hus.query(P.buffer(1.5), predicate='intersects')): continue
                        X, Z = (x - hd[0]) * hd[3] - (z - hd[1]) * hd[2], (x - hd[0]) * hd[2] + (z - hd[1]) * hd[3]
                        if abs(X) < 30 and -3 < Z < 32 or la and math.hypot((x - la[0]) / 32, (z - la[1]) / 44) < 1 or np.hypot(ps[:, 0] + cx * CHUNK - x, ps[:, 1] + cz * CHUNK - z).min(initial=99) < 2: continue
                        q = rnd.random(); t = bl_[-1][0]
                        for a, w in bl_:
                            if q < w: t = a; break
                            q -= w
                        big = t in (PALM, DATE, MESQ, PINE)
                        if any(math.hypot(x - u[0], z - u[1]) < (4.2 if big and u[2] else 1.7) for u in pts): continue
                        pts.append((x, z, big)); plant.append([t, round((x - cx * CHUNK) * S), round((z - cz * CHUNK) * S), int((.8 + rnd.random() * .5) * 100), int(rnd.integers(65536))])
        for k in DAMMAR:   # stenar och buskar längs stranden, glest där en gång går förbi
            if h.get('damm') != list(k): continue
            pm, pr, pc, pv = A('pm', 'u1'), A('pr', '<u2'), A('pc', '<u2'), A('pv', '<i2').reshape(-1, 2) / S; ri = vi = 0; hard = []; rnd = np.random.default_rng(int(k[0] * 31))
            for i, m in enumerate(pm):
                r0 = None
                for _ in range(pr[i]): r0 = pv[vi:vi + pc[ri]] + [cx * CHUNK, cz * CHUNK] if r0 is None else r0; vi += pc[ri]; ri += 1
                if m in (ROAD, 1, 2, 3) and len(r0) > 2: hard.append(Polygon(r0).buffer(.5))
            hard = shapely.unary_union(hard); L = strand(k).exterior; t = 0.0
            while t < L.length:
                q = L.interpolate(t); w = math.atan2(q.y - k[1], q.x - k[0]); u, st = .25 + rnd.random() * .7, .7 + rnd.random() ** 2 * 1.5; b_ = rnd.random() < .22; u += 1.4 * b_; x, z = q.x + math.cos(w) * u, q.y + math.sin(w) * u; fr = int(rnd.integers(65536)); t += st * (.9 if not b_ else .3)
                if math.floor(x / CHUNK) == cx and math.floor(z / CHUNK) == cz and not hard.contains(Point(x, z)): plant.append([SHRUB if b_ else ROCK, round((x - cx * CHUNK) * S), round((z - cz * CHUNK) * S), int((.8 if b_ else st) * 100), fr])
        if plat.get((cx, cz)):
            pm, pr, pc, pv = A('pm', 'u1').copy(), A('pr', '<u2'), A('pc', '<u2'), A('pv', '<i2').reshape(-1, 2) / S; ri = vi = 0; nya = []
            for i, m in enumerate(pm):
                rr = []
                for _ in range(pr[i]): rr.append(pv[vi:vi + pc[ri]] + [cx * CHUNK, cz * CHUNK]); vi += pc[ri]; ri += 1
                for B, frm in plat[cx, cz]:
                    if m not in frm or len(rr[0]) < 3: continue
                    g = Polygon(rr[0], rr[1:]).buffer(0)
                    if g.area < .5 or g.intersection(B).area < .6 * g.area: continue
                    bas['pm'].append([i, int(m)]); d[pmo + i] = PLAZA; nya.append(g)
            if nya and h['a'].get('tr'):
                tr = A('tr', '<i4').reshape(-1, 5); U = shapely.unary_union(nya).buffer(.3); k = np.array([int(t[0]) in (SHRUB, AGAVE, ROCK, CACT) and U.contains(Point(t[1] / S + cx * CHUNK, t[2] / S + cz * CHUNK)) for t in tr]); q = tr[~k]
                while len(d) % 4: d += b'\0'
                h['a']['tr'] = ['i4', len(d), int(q.size)]; d += q.astype('<i4').tobytes(); print(cx, cz, len(nya), 'ytor med plattor,', int(k.sum()), 'buskar bort')
        if not (add or plant or bas['pm'] or forr): continue
        if add: lagg('pp', add, 5)
        if plant: lagg('tr', plant, 5)
        skriv(p, h, bytes(d)); tot += len(add); trad += len(plant); print(cx, cz, '+', len(add), 'lampor och bänkar', len(plant), 'plantor', len(bas['pm']), 'gräsytor')
    print(tot, 'trottoarlampor, bänkar, papperskorgar och tidningsställ,', trad, 'plantor')


if __name__ == '__main__': main()
