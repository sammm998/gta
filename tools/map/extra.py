"""Detaljer ovanpå kartblocken: garage och ytterdörrar på villor, tomtmurar, kraftledningar (public/world/x/*.bin)
samt skyltportaler, bensinstationer och reklamtavlor (public/world/city.json). Kör: python extra.py [block|stad] [x0 z0 x1 z1 i km]"""
import json, math, os, sys, time, collections
import numpy as np, shapely
from shapely import STRtree, box
from shapely.geometry import LineString, MultiLineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import linemerge, unary_union
from scipy.spatial import Voronoi
import build
from build import OUT, RAW, polys, rng, btype
from build_bin import Bin
from config import ROOT
CHUNK, Q = 500, 50
OX = f'{OUT}/x'


def house_front(p, cx_, cz_, D):
    """Garageport, ytterdörr och uppfart: [gx, gz, vinkel, portbredd, uppfart, dx, dz, dörrvinkel]"""
    c = p.centroid; best = None
    for i in D.sT.query(c.buffer(48)):
        e = D.n.edges[D.sI[i]]; L = D.sL[i]; d = L.distance(c)
        if best is None or d < best[0]: best = (d, L, D.n.ways[e['w']]['w'] / 2)
    if best is None or best[0] > 46: return None
    _, L, hw = best; q = L.interpolate(L.project(c)); fx, fz = q.x - c.x, q.y - c.y; l = math.hypot(fx, fz) or 1; fx /= l; fz /= l
    C = np.asarray(p.exterior.coords); g = d = None
    for a, b in zip(C[:-1], C[1:]):
        w = math.hypot(*(b - a))
        if w < 1.3: continue
        nx, nz = (b - a)[1] / w, -(b - a)[0] / w; f = nx * fx + nz * fz
        if f < .72: continue
        m = (a + b) / 2; s = L.distance(Point(m)); r = dict(a=a, b=b, w=w, n=(nx, nz), m=m, s=s)
        if w > 3.3 and (g is None or s - min(w, 7) * .35 < g['s'] - min(g['w'], 7) * .35): g = r
        if d is None or w > 1.3 and abs(w - 3) < abs(d['w'] - 3): d = r
    if g is None: return None
    gw = 4.9 if g['w'] > 5.5 else 2.7; t = (g['b'] - g['a']) / g['w']; side = 1 if rng(round(c.x), round(c.y)).random() < .5 else -1
    off = max(0, g['w'] / 2 - gw / 2 - .7); off = side * min(off, g['w'] / 2) if g['w'] < 9.5 else side * off
    G = g['m'] + t * off; nx, nz = g['n']; run = 0.
    fz_ = nx * fx + nz * fz
    for k in range(1, 60):
        P = Point(G[0] + nx * k * .5, G[1] + nz * k * .5)
        if L.distance(P) < hw + .1: run = k * .5; break
    if d is None or d is g:
        if g['w'] > gw + 3.4: dp = g['m'] - t * side * (g['w'] / 2 - 1.3); dn = g['n']
        else: dp, dn = None, None
    else: dp, dn = d['m'], d['n']
    ang = math.atan2(nx, nz)
    return [G[0], G[1], ang, gw, run, dp[0] if dp is not None else 0, dp[1] if dp is not None else 0, math.atan2(*dn) if dn is not None else 99]


def block(cx, cz):
    D = build.D; n = D.n; X0, Z0 = cx * CHUNK, cz * CHUNK; R = box(X0, Z0, X0 + CHUNK, Z0 + CHUNK); M = 70; RM = box(X0 - M, Z0 - M, X0 + CHUNK + M, Z0 + CHUNK + M); out = Bin(); rel = lambda x, z: (round((x - X0) * Q), round((z - Z0) * Q)); any_ = False
    bi = [i for i in D.bT.query(RM, predicate='intersects')]; H = []; other = []; stora = []  # hotell och landmärken: inga tomtmurar framför entrén
    lus = [(D.lu[k][1], D.lu[k][-1]) for k in D.luT.query(RM, predicate='intersects') if D.lu[k][1] in ('residential', 'retail', 'commercial', 'industrial', 'works') and D.lu[k][-1].geom_type.endswith('Polygon')]
    for i in bi:
        b = D.bl[i]
        if b[0] in D.hot: other.append(b[10]); stora.append(b[10]); continue
        for p in polys(b[10]):
            if p.area < 8: continue
            c = p.centroid; ty = btype(b, p.area, next((t for t, q in lus if q.contains(c)), ''))
            if ty == 0 and p.area > 60: H.append(orient(p.simplify(.18), 1.0))
            elif ty != 9 or p.area > 60: other.append(p)
    hf = []
    for p in H:
        c = p.centroid
        if not R.contains(c) or not p.is_valid: continue
        f = house_front(p, cx, cz, D)
        if f: hf += [*rel(f[0], f[1]), round(f[2] * 1e4), round(f[3] * 100), round(f[4] * 100), *(rel(f[5], f[6]) if f[7] < 90 else (0, 0)), round(f[7] * 1e4) if f[7] < 90 else 999999]
    # tomtmurar: gränsen mellan närmaste hus, borta från gatan
    lines = []
    if len(H) > 5:
        P = []; own = []
        for k, p in enumerate(H):
            L = p.exterior; m = max(4, int(L.length / 5))
            for t in range(m): q = L.interpolate(t / m, normalized=True); P.append((q.x, q.y)); own.append(k)
        V = Voronoi(np.array(P) + np.random.default_rng(1).normal(0, 1e-3, (len(P), 2))); by = collections.defaultdict(list)
        for (a, b), v in zip(V.ridge_points, V.ridge_vertices):
            if own[a] == own[b] or -1 in v: continue
            s = V.vertices[v]
            if np.hypot(*(s[0] - P[a])) > 34 or np.hypot(*(s[0] - s[1])) > 60 or np.hypot(*(s[0] - s[1])) < .02: continue
            by[tuple(sorted((own[a], own[b])))].append(LineString(s))
        W = []
        for k, s in by.items():
            m = linemerge(s) if len(s) > 1 else s[0]
            for q in (m.geoms if hasattr(m, 'geoms') else [m]): W.append(q.simplify(2.6))
        rd = [D.eL[i].buffer(n.ways[n.edges[i]['w']]['w'] / 2 + (6.2 if n.ways[n.edges[i]['w']]['cid'] in (10, 11, 12) else 3.2 if n.ways[n.edges[i]['w']]['cid'] < 13 else 1.2)) for i in D.eT.query(RM) if not n.edges[i].get('hid') and not n.ways[n.edges[i]['w']]['tunnel']]
        # muren mot huvudgatan bakom villorna
        hu = unary_union([p.buffer(24, quad_segs=2) for p in H]); near = unary_union([p.buffer(5.5, quad_segs=2) for p in H])
        for i in D.eT.query(RM):
            e = n.edges[i]; w = n.ways[e['w']]
            if w['cid'] not in (4, 6, 8) or D.elev[i] or w['tunnel']: continue
            for s in (1, -1):
                o = D.eL[i].offset_curve(s * (w['w'] / 2 + 3.7))
                if not o.is_empty: W.append(o.intersection(hu).difference(near.buffer(-3)))
        rd2 = [D.eL[i].buffer(n.ways[n.edges[i]['w']]['w'] / 2 + 2.9) for i in D.eT.query(RM) if n.ways[n.edges[i]['w']]['cid'] in (4, 6, 8)]
        cut = unary_union([g for g, i in zip(rd, [i for i in D.eT.query(RM) if not n.edges[i].get('hid') and not n.ways[n.edges[i]['w']]['tunnel']]) if n.ways[n.edges[i]['w']]['cid'] not in (4, 6, 8)] + rd2 + [p.buffer(.25) for p in H] + [p.buffer(1.5) for p in other] + [p.buffer(16) for p in stora])
        wat = [D.wa[k][-1] for k in D.waT.query(RM, predicate='intersects')]; inf = [D.inf[k][-1] for k in D.infT.query(RM, predicate='intersects') if D.inf[k][1] in ('parking', 'runway', 'taxiway') and D.inf[k][-1].geom_type.endswith('Polygon')]
        cut = unary_union([cut] + [g.buffer(1) for g in wat + inf]).buffer(0); U = unary_union([g for g in W if not g.is_empty]).difference(cut).intersection(R)
        def lin(g):
            if g.geom_type == 'LineString': return [g]
            return [q for h in getattr(g, 'geoms', []) for q in lin(h)]
        g = lin(U); g = lin(linemerge(MultiLineString(g))) if len(g) > 1 else g
        lines = [q.simplify(.25) for q in g if q.length > 2.4]
    if hf: out.put('hf', np.array(hf, np.int32)); any_ = True
    if lines:
        out.put('wb', np.array([len(q.coords) for q in lines], np.uint16)); out.put('wv', np.array([rel(*v) for q in lines for v in q.coords], np.int32).ravel()); any_ = True
    # kraftledningar: spann mellan stolpar
    pw = []
    for i in D.infT.query(RM, predicate='intersects'):
        t = D.inf[i]
        if t[1] not in ('power_line', 'minor_line') or t[-1].geom_type != 'LineString': continue
        c = np.asarray(t[-1].coords); kind = 1 if t[1] == 'minor_line' else 0
        for a, b in zip(c[:-1], c[1:]):
            m = (a + b) / 2; L = math.hypot(*(b - a))
            if L < 8 or L > 700 or not (X0 <= m[0] < X0 + CHUNK and Z0 <= m[1] < Z0 + CHUNK): continue
            ta = 1 if kind or not near_tower(D, a) else 0; tb = 1 if kind or not near_tower(D, b) else 0
            pw += [*rel(*a), *rel(*b), ta, tb]
    if pw: out.put('pw', np.array(pw, np.int32)); any_ = True
    f = f'{OX}/{cx}_{cz}.bin'
    if any_: out.save(f); return len(hf) // 8, len(lines), len(pw) // 6, os.path.getsize(f)
    if os.path.exists(f): os.remove(f)
    return 0, 0, 0, 0


def near_tower(D, p):
    q = Point(p); i = D.tT.nearest(q); return D.tT.geometries[i].distance(q) < 3 if i is not None else False


def run(a):
    try: return (*a, block(*a))
    except Exception:
        import traceback; return (*a, traceback.format_exc()[-500:])


def init():
    build.init(); D = build.D; n = D.n
    D.sI = [i for i, e in enumerate(n.edges) if n.ways[e['w']]['cid'] in (10, 11, 12) and not D.elev[i]]; D.sL = [D.eL[i] for i in D.sI]; D.sT = STRtree(D.sL)
    D.tT = STRtree([t[-1] for t in D.inf if t[1] == 'power_tower' and t[-1].geom_type == 'Point'] or [Point(1e9, 1e9)])


def tags():
    import pyarrow.parquet as pq
    t = pq.read_table(f'{RAW}/osm_way.parquet', columns=['id', 'tags', 'wkt']); return t


def city():
    """Skyltportaler, mackar, reklamtavlor för hela dalen."""
    D = build.D; n = D.n; T = tags(); tg = {}; fuel = []
    from config import ll2xz
    for i, k, w in zip(T['id'].to_pylist(), T['tags'].to_pylist(), T['wkt']):
        d = dict(k)
        if str(d.get('highway', '')).startswith('motorway'): tg[i] = d
        if d.get('amenity') == 'fuel':
            g = shapely.from_wkt(str(w)); fuel.append(shapely.transform(g, lambda c: np.stack(ll2xz(c[:, 0], c[:, 1]), 1)))
    hot = unary_union([b[10] for b in D.bl if b[0] in D.hot]).buffer(3); shapely.prepare(hot)
    # --- avfarter
    out = collections.defaultdict(list); inn = collections.defaultdict(list)
    for i, e in enumerate(n.edges):
        w = n.ways[e['w']]
        if w['cid'] == 0: out[e['a']].append(i); inn[e['b']].append(i)
    gan = []
    for i, e in enumerate(n.edges):
        w = n.ways[e['w']]; t = tg.get(w['id'], {})
        if w['cid'] != 1 or not t.get('destination') and not t.get('destination:street') or not inn.get(e['a']) or not out.get(e['a']): continue
        m = inn[e['a']][0]; name = (t.get('destination:street') or t['destination']).split(';')[0]; dest = [x for x in (t.get('destination') or '').split(';') if x != name][:1]; ref = (t.get('destination:ref') or '').split(';')[0]; ex = t.get('junction:ref', '')
        vx, vz = np.asarray(e['q'])[1] - np.asarray(e['q'])[0]; mv = np.asarray(n.edges[m]['q']); ux, uz = mv[-1] - mv[-2]; side = 1 if ux * vz - uz * vx > 0 else -1   # 1 = höger
        # gå bakåt längs motorvägen
        for dist, lab in ((60, 'EXIT ONLY' if False else ''), (800, '1/2 MILE')):
            k = m; left = dist; ok = True
            while n.edges[k]['L'] < left:
                left -= n.edges[k]['L']; p = inn.get(n.edges[k]['a'])
                if not p: ok = False; break
                k = p[0]
            if not ok or D.n.ways[n.edges[k]['w']]['tunnel']: continue
            L = D.eL[k]; q = L.interpolate(max(.5, L.length - left)); r = L.interpolate(max(0, L.length - left - 1)); a = math.atan2(q.x - r.x, q.y - r.y); W = n.ways[n.edges[k]['w']]['w']
            y = float(np.interp(L.length - left, [0, L.length], [n.y[n.edges[k]['a']], n.y[n.edges[k]['b']]])) if D.elev[k] else float(D.dem(q.x, q.y))
            gan.append(dict(x=round(q.x, 1), z=round(q.y, 1), y=round(y, 2), a=round(a, 4), w=round(W, 1), s=side, t=[name, *dest], r=ref, e=ex, d=lab, f=n.ways[n.edges[k]['w']]['nm'] or ''))
    gan.sort(key=lambda g: (g['d'] != '', g['x'])); keep = []
    for g in gan:
        if all(math.hypot(g['x'] - q['x'], g['z'] - q['z']) > 70 or abs(math.cos(g['a'] - q['a'])) < .5 and math.hypot(g['x'] - q['x'], g['z'] - q['z']) > 40 for q in keep): keep.append(g)
    print('portaler', len(gan), len(keep), keep[:3])
    # --- mackar: skärmtaket inom stationens tomt
    F = []; seen = set(); used = []
    big = [i for i, e in enumerate(n.edges) if n.ways[e['w']]['cid'] in (4, 6, 8) and not D.elev[i]]; bt = STRtree([D.eL[i] for i in big]); allb = STRtree([b[10] for b in D.bl])
    def add(q, a, l, w, bid):
        near = [big[k] for k in bt.query(q.buffer(100))]
        if not near or any(math.hypot(q.x - u[0], q.y - u[1]) < 45 for u in used): return False
        i = min(near, key=lambda k: D.eL[k].distance(q)); L = D.eL[i]; s0 = L.project(q); p = L.interpolate(s0); h = n.ways[n.edges[i]['w']]['w'] / 2 + 5.5; dd = math.hypot(q.x - p.x, q.y - p.y) or 1; t0, t1 = L.interpolate(max(0, s0 - 3)), L.interpolate(s0 + 3); pos = None
        for off in (0, 8, -8, 16, -16, 24, -24, 32):
            c = L.interpolate(max(0, min(L.length, s0 + off))); P = Point(c.x + (q.x - p.x) / dd * h, c.y + (q.y - p.y) / dd * h)
            if len(allb.query(P.buffer(3.5), predicate='intersects')) or any(D.eL[k].distance(P) < n.ways[n.edges[k]['w']]['w'] / 2 + 2.6 for k in D.eT.query(P.buffer(20)) if not n.edges[k].get('hid')): continue
            pos = [round(P.x, 1), round(P.y, 1), round(math.atan2(t1.x - t0.x, t1.y - t0.y), 3)]; break
        used.append((q.x, q.y)); F.append(dict(x=round(q.x, 1), z=round(q.y, 1), a=round(a, 4), l=round(l, 1), w=round(w, 1), id=bid, s=pos, n=len(F))); return True
    def canopy(b, lo=95, hi=900):
        g = b[10]
        if b[3] not in ('roof', 'canopy') or not lo < g.area < hi or hot.intersects(g): return None
        r = g.minimum_rotated_rectangle
        if g.area < r.area * .86: return None
        c = np.asarray(r.exterior.coords); u, v = c[1] - c[0], c[2] - c[1]; lu, lv = math.hypot(*u), math.hypot(*v)
        if lu < lv: u, v, lu, lv = v, u, lv, lu
        return (math.atan2(u[0], u[1]), lu, lv) if lu < lv * 5.5 and 6.5 < lv < 26 else None
    miss = []
    for g in fuel:
        c = [(b[10].area, b[0], canopy(b), b[10].centroid) for b in (D.bl[k] for k in D.bT.query(g.buffer(14), predicate='intersects')) if canopy(b, 60, 1400)]
        if c: _, bid, (a, l, w), q = max(c, key=lambda t: t[0]); add(q, a, l, w, bid)
        else: miss.append(g)
    n1 = len(F)
    # skärmtak vid korsningar mellan stora gator: i Las Vegas nästan alltid mackar
    deg = collections.defaultdict(list)
    for i in big: e = n.edges[i]; deg[e['a']].append(i); deg[e['b']].append(i)
    X = [k for k, v in deg.items() if len(v) > 2]; xp = STRtree([Point(n.pos[k]) for k in X]); hou = [b[10] for b in D.bl if b[3] in ('house', 'detached')]; hT = STRtree(hou)
    for b in D.bl:
        c = canopy(b, 120, 620)
        if not c or b[0] in D.hot: continue
        q = b[10].centroid
        if not len(xp.query(q.buffer(130), predicate='intersects')) or len(hT.query(q.buffer(22), predicate='intersects')): continue
        if len([1 for k in allb.query(b[10].buffer(1.2), predicate='intersects')]) > 1: continue
        if sum(1 for k in allb.query(q.buffer(60), predicate='intersects') if D.bl[k][3] in ('roof', 'canopy', 'carport')) > 3: continue
        add(q, *c, b[0])
    n2 = len(F)
    # stationer där kartan saknar tak: fri plats mellan butiken och gatan
    for g in miss:
        q = g.centroid; best = None
        if hot.intersects(g.buffer(5)): continue
        for d in (13, 17, 22, 27):
            for k in range(16):
                a = k * math.pi / 8; c = Point(q.x + math.sin(a) * d, q.y + math.cos(a) * d); near = [big[k2] for k2 in bt.query(c.buffer(80))]
                if not near: continue
                i = min(near, key=lambda k2: D.eL[k2].distance(c)); L = D.eL[i]; s0 = L.project(c); t0, t1 = L.interpolate(max(0, s0 - 3)), L.interpolate(s0 + 3); ry = math.atan2(t1.x - t0.x, t1.y - t0.y); f = np.array([math.sin(ry), math.cos(ry)]); o = np.array([f[1], -f[0]]); C = np.array([c.x, c.y]); R = Polygon([C + f * 11.5 + o * 5.5, C + f * 11.5 - o * 5.5, C - f * 11.5 - o * 5.5, C - f * 11.5 + o * 5.5])
                if len(allb.query(R.buffer(1), predicate='intersects')) or any(D.eL[k2].distance(R) < n.ways[n.edges[k2]['w']]['w'] / 2 + 1 for k2 in D.eT.query(R.buffer(20)) if n.ways[n.edges[k2]['w']]['cid'] < 13): continue
                m = L.distance(c)
                if best is None or m < best[0]: best = (m, c, ry)
        if best: add(best[1], best[2], 23, 11, '')
    print('mackar', len(fuel), n1, n2, len(F))
    # --- reklamtavlor längs motorvägarna i stan
    B = []; hs = STRtree([b[10] for b in D.bl])
    for i, e in enumerate(n.edges):
        w = n.ways[e['w']]
        if w['cid'] not in (0, 4) or D.elev[i] or e['L'] < 120: continue
        r = rng('tavla', e['a'], e['b']); L = D.eL[i]; hw = w['w'] / 2
        for d in np.arange(40 + r.random() * 120, e['L'] - 30, 420 if w['cid'] == 0 else 900):
            q, p = L.interpolate(d), L.interpolate(d - 1); ux, uz = q.x - p.x, q.y - p.y; o = hw + (13 if w['cid'] == 0 else 9); x, z = q.x - uz * o, q.y + ux * o; P = Point(x, z)
            if abs(x) > 17000 or abs(z) > 17000 or len(D.eT.query(P.buffer(7), predicate='intersects')) or len(hs.query(P.buffer(9), predicate='intersects')) or not len(hs.query(P.buffer(160), predicate='intersects')) or hot.distance(P) < 30: continue
            if any(math.hypot(x - b[0], z - b[1]) < 170 for b in B): continue
            B.append([round(x, 1), round(z, 1), round(math.atan2(ux, uz) , 3), int(r.integers(1 << 16)), round(o, 1)])
    print('tavlor', len(B)); json.dump(dict(gantry=keep, fuel=F, bill=B), open(f'{OUT}/city.json', 'w'), separators=(',', ':'), ensure_ascii=False); print('city.json', os.path.getsize(f'{OUT}/city.json'))


if __name__ == '__main__':
    t = time.time(); init(); print('init', round(time.time() - t), flush=True); cmd = sys.argv[1] if len(sys.argv) > 1 else 'allt'
    if cmd in ('stad', 'allt'): city()
    if cmd in ('block', 'allt'):
        os.makedirs(OX, exist_ok=True); ix = json.load(open(f'{OUT}/index.json')); jobs = [tuple(map(int, k.split('_'))) for k in ix['chunks']]
        if len(sys.argv) > 2: x0, z0, x1, z1 = [float(v) * 2 for v in sys.argv[2:6]]; jobs = [j for j in jobs if x0 <= j[0] < x1 and z0 <= j[1] < z1]
        import multiprocessing as mp; mp.set_start_method('fork'); S = np.zeros(4); k = 0
        with mp.Pool(int(os.environ.get('NP', 3))) as p:
            for r in p.imap_unordered(run, jobs, chunksize=8):
                k += 1
                if isinstance(r[2], str): print(r[0], r[1], r[2], flush=True)
                else: S += r[2]
                if k % 1000 == 0: print(k, '/', len(jobs), S, round(time.time() - t), 's', flush=True)
        ix['x'] = sorted(f[:-4] for f in os.listdir(OX)); json.dump(ix, open(f'{OUT}/index.json', 'w'), separators=(',', ':')); print('klart', S, len(ix['x']), 'filer', round(time.time() - t), 's')
