"""Gångnät för fotgängare: trottoarer, övergångsställen, trappor och gångbroar -> public/world/walk/<x>_<z>.bin (1 km-rutor).

  python tools/map/walk.py            # behöver data/cache/prep.pkl från build.py prep
OSM:s egna gångvägar används där de finns. Gator utan ritad trottoar får linjer mitt på den trottoar som spelet bygger.
"""
import glob, json, math, os, sys, time
from collections import defaultdict
import numpy as np, shapely
from shapely import STRtree, LineString, Point
from shapely.ops import substring
import build
from build import Bin, STRIP, DOWNTOWN, SW_STRIP, num
from config import *

KM = 1000.0
WALK, CROSS, STAIR, BRIDGE, PATH = range(5)


def main():
    t0 = time.time(); build.init(); build.foot_heights(); D = build.D; n, dem = D.n, D.dem; print('data', round(time.time() - t0), 's', flush=True)
    segs = []                                                   # (x0,z0,y0,x1,z1,y1,typ,halvbredd,styrning)
    # ---- 1. gångvägar i OSM
    osm = []; use = defaultdict(int)
    for k, (wid, t, _, xz) in enumerate(n.foot):
        h = t.get('highway'); lay = num(t.get('layer'), 0) or 0
        if t.get('indoor') == 'yes' or h in ('corridor', 'platform') or t.get('tunnel') not in (None, 'no') or lay < 0 or t.get('access') in ('no',) or t.get('area') == 'yes' or len(xz) < 2: continue
        kind = STAIR if h == 'steps' or t.get('conveying') not in (None, 'no') else BRIDGE if (k, 0) in D.fy else CROSS if t.get('footway') == 'crossing' or t.get('crossing') else PATH if h in ('path', 'bridleway', 'cycleway') else WALK
        osm.append((k, kind, xz, t))
    print('gångvägar', len(osm), flush=True)
    lines = [LineString(o[2]) for o in osm]; side = [i for i, o in enumerate(osm) if o[1] in (WALK, PATH)]; T = STRtree([lines[i] for i in side])
    keep = set()
    for o in osm: keep.add((round(o[2][0][0], 1), round(o[2][0][1], 1))); keep.add((round(o[2][-1][0], 1), round(o[2][-1][1], 1)))
    cnt = defaultdict(int)
    for o in osm:
        for q in o[2]: cnt[(round(q[0], 1), round(q[1], 1))] += 1
    for (k, kind, xz, t), L in zip(osm, lines):
        # förenkla men behåll korsande punkter
        P = [xz[0]]; last = 0
        for i in range(1, len(xz)):
            if i == len(xz) - 1 or cnt[(round(xz[i][0], 1), round(xz[i][1], 1))] > 1:
                P += list(np.asarray(LineString(xz[last:i + 1]).simplify(.3).coords)[1:]); last = i
        P = np.asarray(P); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = d / max(d[-1], 1e-6)
        y = D.fy[(k, 0)] * (1 - s) + D.fy[(k, 1)] * s if (k, 0) in D.fy else dem(P[:, 0], P[:, 1]) + .15
        inS = STRIP.contains(Point(P[0])) or DOWNTOWN.contains(Point(P[0])); hw = min(4., (num(t.get('width')) or (3.4 if inS else 1.9)) / 2 - .35); hw = 1.0 if kind == CROSS else .55 if kind == STAIR else max(.35, hw)
        for i in range(1, len(P)): segs.append((*P[i - 1], y[i - 1], *P[i], y[i], kind, hw, -1))
    print('delar från OSM', len(segs), round(time.time() - t0), 's', flush=True)
    # ---- 2. trottoarer där OSM saknar dem
    mr = [i for i in range(len(n.edges)) if n.ways[n.edges[i]['w']]['cid'] <= 11 and not n.ways[n.edges[i]['w']]['tunnel'] and not D.elev[i]]; RT = STRtree([D.eL[i] for i in mr])
    hd = lambda i: (lambda d: d / max(np.hypot(*d), 1e-6))(n.edges[i]['q'][-1] - n.edges[i]['q'][0])
    def blocked(p, i, left):
        """Punkten ligger i en annan gata, eller i mittremsan mellan två enkelriktade gator."""
        for q in RT.query(p, predicate='dwithin', distance=26):
            j = mr[q]
            if j == i: continue
            v = n.ways[n.edges[j]['w']]; d = D.eL[j].distance(p)
            if d < v['w'] / 2 - .7: return True
            if left and v['ow'] and d < v['w'] / 2 + 14 and hd(i) @ hd(j) < -.8: return True
        return False
    ends = {}                                                  # (kant, ände, sida) -> punkt
    made = 0
    for i, e in enumerate(n.edges):
        w = n.ways[e['w']]; c = w['cid']
        if not (2 <= c <= 11) or not w['sw'] or w['tunnel'] or D.elev[i] or e['inside']: continue
        a, b = e['t'][0], e['L'] - e['t'][1]
        if b - a < 6: continue
        L = substring(D.eL[i], a, b); m = L.interpolate(.5, normalized=True); st = STRIP.contains(m); sw = SW_STRIP if st and w['nm'].endswith('Las Vegas Boulevard South') else w['sw'] + (1.0 if st or DOWNTOWN.contains(m) else 0)
        for s in (1, -1):
            O = L.offset_curve(s * (w['w'] / 2 + sw / 2 + .1))          # + = vänster i (x, z)-planet = höger på kartan
            if O.is_empty or O.geom_type != 'LineString' or O.length < 5: continue
            O = O.simplify(.25); N = max(2, int(O.length / 9) + 1); ds = np.linspace(0, O.length, N); pts = shapely.line_interpolate_point(O, ds)
            free = np.array([len(T.query(p, predicate='dwithin', distance=4.2)) == 0 and not blocked(p, i, bool(w['ow'] and s < 0)) for p in pts])
            k = 0
            while k < N:
                if not free[k]: k += 1; continue
                j = k
                while j + 1 < N and free[j + 1]: j += 1
                u0 = 0 if k == 0 else (ds[k] + ds[k - 1]) / 2; u1 = O.length if j == N - 1 else (ds[j] + ds[j + 1]) / 2
                if u1 - u0 > 8:
                    q = np.asarray(substring(O, u0, u1).coords); y = dem(q[:, 0], q[:, 1]) + .15; made += 1
                    for z in range(1, len(q)): segs.append((*q[z - 1], y[z - 1], *q[z], y[z], WALK, max(.4, sw / 2 - .45), -1))
                    if k == 0: ends[(i, 0, s)] = q[0]
                    if j == N - 1: ends[(i, 1, s)] = q[-1]
                k = j + 1
    print('egna trottoarer', made, round(time.time() - t0), 's', flush=True)
    bl = [L for (k, kind, _, _), L in zip(osm, lines) if kind == BRIDGE]; BT = STRtree(bl)
    # hörn och övergångar mellan egna trottoarer
    byc = defaultdict(list)
    for i, e in enumerate(n.edges):
        w = n.ways[e['w']]
        if e['inside'] or w['cid'] > 11 or w['tunnel'] or D.elev[i]: continue
        for en in (0, 1): byc[n.cl[e['a'] if en == 0 else e['b']]].append((i, en))
    corner = crossn = 0
    for c, L in byc.items():
        A_dir = {}; arms = []; ce = np.mean([n.pos[n.edges[i]['a' if en == 0 else 'b']] for i, en in L], axis=0)
        for i, en in L:
            q = n.edges[i]['q'] if en == 0 else n.edges[i]['q'][::-1]; d = q[min(len(q) - 1, 1)] - q[0]; arms.append((i, en, q, d)); A_dir[(i, en)] = d / max(np.hypot(*d), 1e-6)
        nobridge = not len(BT.query(Point(ce), predicate='dwithin', distance=75))     # där gångbroar finns är övergångarna i marken avstängda
        E = [(i, en, s, ends[(i, en, s)]) for i, en in L for s in (1, -1) if (i, en, s) in ends]
        ctr = [LineString(D.eL[i].coords) for i, _ in L]
        for x in range(len(E)):
            for z in range(x + 1, len(E)):
                A, B = E[x], E[z]; p, q = A[3], B[3]; d = np.hypot(*(p - q))
                if d < .3 or d > 46: continue
                if (A[0], A[1]) == (B[0], B[1]):                            # tvärs över samma gata
                    w = n.ways[n.edges[A[0]]['w']]
                    if len(L) >= 3 and w['cid'] >= 4 and nobridge: segs.append((*p, float(dem(*p)) + .15, *q, float(dem(*q)) + .15, CROSS, 1.0, -1)); crossn += 1
                    continue
                g = LineString([p, q])
                hit = {L[k][0] for k, v in enumerate(ctr) if g.intersects(v)}
                if hit:
                    da, db = A_dir[(A[0], A[1])], A_dir[(B[0], B[1])]
                    if hit <= {A[0], B[0]} and len(hit) == 2 and da @ db > .85 and len(L) >= 4 and nobridge and n.ways[n.edges[A[0]]['w']]['cid'] >= 4: segs.append((*p, float(dem(*p)) + .15, *q, float(dem(*q)) + .15, CROSS, 1.0, -1)); crossn += 1
                    continue
                if len(RT.query(g, predicate='intersects')): continue
                if len(L) == 2 or d < 26: segs.append((*p, float(dem(*p)) + .15, *q, float(dem(*q)) + .15, WALK, .6, -1)); corner += 1
    print('hörn', corner, 'övergångar', crossn, flush=True)
    # ---- 3. knyt ihop ändar som ligger nära varandra
    S = np.array([[s[0], s[1], s[2], s[3], s[4], s[5]] for s in segs]); meta = np.array([[s[6], s[7]] for s in segs])
    P = np.r_[S[:, :3], S[:, 3:]]; key = np.round(P * [10, 10, 1]).astype(np.int64)
    u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); pos = np.zeros((len(u), 3)); np.add.at(pos, inv, P); pos /= np.bincount(inv)[:, None]
    m = len(segs); a, b = inv[:m].copy(), inv[m:].copy(); deg = np.bincount(np.r_[a, b], minlength=len(pos))
    from scipy.spatial import cKDTree
    tr = cKDTree(pos * [1, 1, .8]); par = np.arange(len(pos))
    def fd(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    loose = np.where(deg == 1)[0]
    for x in loose:
        for y in tr.query_ball_point(pos[x] * [1, 1, .8], 3.2):
            if y != x and fd(x) != fd(y): par[fd(x)] = fd(y); break
    root = np.array([fd(x) for x in range(len(pos))]); a, b = root[a], root[b]
    # lösa ändar mot mitten av en annan del: ny nod där
    deg = np.bincount(np.r_[a, b], minlength=len(pos)); loose = [x for x in np.where(deg == 1)[0]]; G = shapely.linestrings(np.stack([pos[a][:, :2], pos[b][:, :2]], 1)); gt = STRtree(G); extra = []; split = defaultdict(list)
    for x in loose:
        p = Point(pos[x][:2]); best = None
        for j in gt.query(p, predicate='dwithin', distance=5.5):
            if a[j] == x or b[j] == x or meta[j][0] == CROSS or abs((pos[a[j]][2] + pos[b[j]][2]) / 2 - pos[x][2]) > 1.6: continue
            d = G[j].distance(p)
            if best is None or d < best[0]: best = (d, j)
        if best: split[best[1]].append((G[best[1]].project(p) / max(G[best[1]].length, 1e-6), x))
    pos = list(pos); ea, eb, em = [], [], []
    for j in range(m):
        if a[j] == b[j]: continue
        cur = a[j]
        for s, x in sorted(split.get(j, [])):
            if .02 < s < .98: pos.append(pos[a[j]] * (1 - s) + pos[b[j]] * s); q = len(pos) - 1; ea.append(cur); eb.append(q); em.append(meta[j]); cur = q
            else: q = a[j] if s <= .02 else b[j]
            ea.append(x); eb.append(q); em.append((WALK, .4))
        ea.append(cur); eb.append(b[j]); em.append(meta[j])
    pos = np.array(pos); ea, eb, em = np.array(ea), np.array(eb), np.array(em); print('noder', len(pos), 'delar', len(ea), 'lösa ändar', (np.bincount(np.r_[ea, eb], minlength=len(pos)) == 1).sum(), round(time.time() - t0), 's', flush=True)
    # ---- 4. övergångar: vilken signal gäller?
    ctl = np.full(len(ea), -1, np.int32); arms = defaultdict(list)
    for (i, en), ph in n.phase.items():
        e = n.edges[i]; q = e['q'] if en == 1 else e['q'][::-1]; d = q[-1] - q[max(0, len(q) - 3)]; k = e['b'] if en == 1 else e['a']; arms[n.cl[k]].append((math.atan2(d[1], d[0]) % math.pi, ph))
    sigN = np.where(n.signal)[0]; st = cKDTree(n.pos[sigN]); main_ = [i for i in range(len(n.edges)) if n.ways[n.edges[i]['w']]['cid'] <= 11 and not n.ways[n.edges[i]['w']]['tunnel']]; MT = STRtree([D.eL[i] for i in main_]); nx = 0
    for j in np.where(em[:, 0] == CROSS)[0]:
        g = LineString([pos[ea[j]][:2], pos[eb[j]][:2]]); hit = [main_[q] for q in MT.query(g, predicate='dwithin', distance=6)]
        if not hit: continue
        c = np.asarray(g.interpolate(.5, normalized=True).coords[0]); d, k = st.query(c)
        if d > 48: continue
        cl = n.cl[sigN[k]]; i = min(hit, key=lambda q: D.eL[q].distance(g.centroid)); q = n.edges[i]['q']; dv = q[-1] - q[0]; th = math.atan2(dv[1], dv[0]) % math.pi
        if not arms[cl]: continue
        df = lambda x: abs((x - th + math.pi / 2) % math.pi - math.pi / 2); ph = min(arms[cl], key=lambda x: df(x[0])); ctl[j] = build.cluster_id(cl) << 1 | ph[1]; nx += 1
    print('övergångar med signal', nx, 'av', (em[:, 0] == CROSS).sum(), flush=True)
    # ---- 5. rutor
    out = f'{OUT}/walk'; os.makedirs(out, exist_ok=True)
    for f in glob.glob(f'{out}/*.bin'): os.remove(f)
    mid = (pos[ea][:, :2] + pos[eb][:, :2]) / 2; tile = np.floor(mid / KM).astype(int); order = defaultdict(list)
    for j, (x, z) in enumerate(tile): order[(x, z)].append(j)
    tot = 0
    for (x, z), js in order.items():
        js = np.array(js); used, iv = np.unique(np.r_[ea[js], eb[js]], return_inverse=True); iv = iv.ravel(); k = len(js); q = pos[used]
        b_ = Bin(); b_.put('id', used.astype(np.int32)); b_.put('p', np.round((q - [x * KM, z * KM, 0]) * 20).astype(np.int32).ravel()); b_.put('e', np.c_[iv[:k], iv[k:], em[js, 0], np.round(em[js, 1] * 50), ctl[js]].astype(np.int32).ravel()); f = f'{out}/{x}_{z}.bin'; b_.save(f); tot += os.path.getsize(f)
    json.dump(sorted(os.path.basename(f)[:-4] for f in glob.glob(f'{out}/*.bin')), open(f'{out}/lista.json', 'w'), separators=(',', ':'))   # spelet frågar bara efter rutor som finns
    print('rutor', len(order), round(tot / 1e6, 1), 'MB', round(time.time() - t0), 's')


if __name__ == '__main__': main()
