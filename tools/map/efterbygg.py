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
GRASS, GRAVEL, DIRT = 4, 5, 16; PALM, DATE, MESQ, PINE, SHRUB, AGAVE, OLEA = 0, 1, 2, 3, 4, 5, 10
# Trädgårdar: hotell, ruta (x0, z0, x1, z1), marksorter som blir gräs, kvadratmeter per planta, blandning. The Mirage är en byggarbetsplats på dagens karta, men i spelet står hotellet kvar med sin tropiska trädgård.
TRADGARD = [('mirage', (-480, -1070, 130, -540), (DIRT,), 52, [(PALM, .34), (DATE, .10), (OLEA, .26), (SHRUB, .20), (MESQ, .10)])]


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
    H = {h['id']: h for h in json.load(open(f'{OUT}/hotels.json'))['hotels']}; gron = defaultdict(list); rnd = np.random.default_rng(7); hh = [Polygon(p).buffer(2.5) for h in H.values() for p in h['pod'] + [t['p'] for t in h['tow']]]; HT = STRtree(hh)
    for hid, (x0, z0, x1, z1), frm, yta, bl_ in TRADGARD:
        for cx in range(math.floor(x0 / CHUNK), math.floor(x1 / CHUNK) + 1):
            for cz in range(math.floor(z0 / CHUNK), math.floor(z1 / CHUNK) + 1): gron[cx, cz].append((hid, box(x0, z0, x1, z1), frm, yta, bl_))
    tot = trad = 0
    for cx, cz in sorted(set(per) | set(gron)):
        p = f'{OUT}/c/{cx}_{cz}.bin'
        if not os.path.exists(p): continue
        h, d = las(p); d = bytearray(d); forr = 'bas' in h; bas = h.setdefault('bas', dict(len=len(d), pp=h['a']['pp'], tr=h['a'].get('tr'), pm=[])); d = d[:bas['len']]; h['a']['pp'] = bas['pp']; h['a']['tr'] = bas['tr']; pmo = h['a']['pm'][1]
        if bas['tr'] is None: del h['a']['tr']
        for i, m in bas['pm']: d[pmo + i] = m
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
        if not (add or plant or bas['pm'] or forr): continue
        if add: lagg('pp', add, 5)
        if plant: lagg('tr', plant, 5)
        skriv(p, h, bytes(d)); tot += len(add); trad += len(plant); print(cx, cz, '+', len(add), 'lampor och bänkar', len(plant), 'plantor', len(bas['pm']), 'gräsytor')
    print(tot, 'trottoarlampor, bänkar, papperskorgar och tidningsställ,', trad, 'plantor')


if __name__ == '__main__': main()
