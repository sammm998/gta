"""Parkeringsrutor på asfaltplaner där kartan saknar inritade körgångar: rader av rutor med körbana emellan, som på en vanlig amerikansk parkering.
Läggs i public/world/x/*.bin som 'pk' = [x, z, riktning, antal rutor, rutans mitt i sidled] per rad (heltal). chunkBuild.ts målar rutorna och ställer dit bilar.
  python tools/map/rutor.py [x0 z0 x1 z1 i km]      # STAD=la för en annan stad; körs efter build.py, efterbygg.py och extra.py. Kan köras om.
"""
import gzip, json, math, os, pickle, re, sys, glob
import multiprocessing as mp
import numpy as np, shapely
from shapely import STRtree, box
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from build_bin import Bin
from config import *
CACHE = f'{ROOT}/data/cache' if STAD == 'vegas' else f'{ROOT}/data/cache/{STAD}'; S = 50; LOT = 1; W, L, GANG = 2.75, 5.2, 7.2; MOD = 2 * L + GANG
D = {}


def las(p):
    b = gzip.decompress(open(p, 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); return h, b[4 + n:]


def init():
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); D['bl'] = [b[10] for b in bl]; D['bT'] = STRtree(D['bl'])
    V = n.ways; e = [(LineString(e['q']), V[e['w']]) for e in n.edges if not V[e['w']]['tunnel'] and len(e['q']) > 1]; D['e'] = e; D['eT'] = STRtree([g for g, _ in e])
    H = json.load(open(f'{OUT}/hotels.json')); fri = []
    for h in H.get('landmarks', []) if STAD != 'vegas' else []: fri.append(Polygon(h['p']).buffer(12) if len(h.get('p') or []) > 2 else Point(h['x'], h['z']).buffer(40))
    for h in H.get('hotels', []):
        if h.get('door'): fri.append(Point(h['door'][0] + h['door'][2] * 14, h['door'][1] + h['door'][3] * 14).buffer(24))
    C = json.load(open(f'{OUT}/city.json')) if os.path.exists(f'{OUT}/city.json') else {}
    for f in C.get('fuel', []): x, z = (f['x'], f['z']) if isinstance(f, dict) else f[:2]; fri.append(Point(x, z).buffer(22))
    # platser som spelet använder (uppdrag, tävlingar, hamnar, flyg): inga nya bilar där
    for f in glob.glob(f'{ROOT}/src/game/*.ts') + glob.glob(f'{ROOT}/src/world/*.ts') if STAD == 'vegas' else []:
        for a, b in re.findall(r'(-?\d{2,5}(?:\.\d+)?),\s*(-?\d{2,5}(?:\.\d+)?)', open(f).read()):
            a, b = float(a), float(b)
            if abs(a) + abs(b) > 300: fri.append(Point(a, b).buffer(13))
    D['fri'] = STRtree(fri); D['fl'] = fri


def block(k):
    cx, cz = map(int, k.split('_')); X0, Z0 = cx * CHUNK, cz * CHUNK; h, d = las(f'{OUT}/c/{k}.bin'); a = h['a']; ty = dict(i4='<i4', u1='u1', u2='<u2', i2='<i2', u4='<u4')
    A = lambda q: np.frombuffer(d, ty[a[q][0]], a[q][2], a[q][1])
    if 'pm' not in a: return k, [], 0
    pm, pr, pc, pv = A('pm'), A('pr'), A('pc'), A('pv').reshape(-1, 2) / S; ri = vi = 0; lot = []
    for i, m in enumerate(pm):
        rr = []
        for _ in range(pr[i]): rr.append(pv[vi:vi + pc[ri]]); vi += pc[ri]; ri += 1
        if m == LOT and len(rr[0]) > 2: lot.append(Polygon(rr[0], [r for r in rr[1:] if len(r) > 2]).buffer(0))
    if not lot: return k, [], 0
    U = unary_union(lot).buffer(.2).buffer(-.2); R = box(X0 - 30, Z0 - 30, X0 + CHUNK + 30, Z0 + CHUNK + 30); T = lambda g: shapely.affinity.translate(g, -X0, -Z0)
    hus = [T(D['bl'][i]) for i in D['bT'].query(R)]; bort = [g.buffer(5, quad_segs=2) for g in hus]; langs = []
    for i in D['eT'].query(R):
        g, w = D['e'][i]; c = w['cid']; g = T(g); bort.append(g.buffer(w['w'] / 2 + (5.4 if c == 14 else .05 if c == 13 else 1.8), quad_segs=2, cap_style='flat' if c >= 13 else 'round')); c == 13 and langs.append((g, w['w'] / 2))
    bort += [T(D['fl'][i]) for i in D['fri'].query(R)]
    F = U.difference(unary_union(bort)); shapely.prepare(F); rader = []; rutor = []
    # rutor längs servicevägarna, på båda sidor där det är asfalt
    for g, hw in langs:
        q = np.asarray(g.coords)
        for a0, a1 in zip(q[:-1], q[1:]):
            l = np.hypot(*(a1 - a0))
            if l < 18: continue
            t = (a1 - a0) / l; vv = math.atan2(t[1], t[0]); o = hw + .1 + L / 2
            for sida in (-1, 1):
                run = []; ut = []
                for i in range(int((l - 9) // W)):
                    x = 4.5 + i * W; m = a0 + t * (x + W / 2) + np.array([-t[1], t[0]]) * sida * o; B = rotate(box(m[0] - W / 2 + .1, m[1] - L / 2 + .1, m[0] + W / 2 - .1, m[1] + L / 2 - .1), vv, origin=(m[0], m[1]), use_radians=True)
                    if F.contains(B) and len(run) < 26: run.append((x, B)); continue
                    if len(run) >= 4: ut.append(run)
                    run = []
                if len(run) >= 4: ut.append(run)
                for run in ut:
                    if any(B.intersects(C) for _, B in run for C in rutor): continue
                    p = a0 + t * run[0][0]; rader.append((p[0], p[1], vv, len(run), sida * o)); rutor += [B for _, B in run]
    F = F.difference(unary_union([g.buffer(hw + 1.2, quad_segs=2) for g, hw in langs] + [B.buffer(1.1, join_style='mitre') for B in rutor])); K = F.buffer(-6).buffer(6, join_style='mitre').intersection(F)
    kant = [(np.asarray(g.exterior.coords[j]), np.asarray(g.exterior.coords[j + 1])) for g in hus if g.geom_type == 'Polygon' for j in range(len(g.exterior.coords) - 1)]; kl = [(LineString(e), np.hypot(*(e[1] - e[0]))) for e in kant]
    for g in getattr(K, 'geoms', [K]):
        if g.is_empty or g.geom_type != 'Polygon' or g.area < 420: continue
        # rikta raderna längs närmaste långa husvägg, annars längs planens långsida
        b = max(((l / (4 + e.distance(g)), e) for e, l in kl if l > 14 and e.distance(g) < 26), key=lambda q: q[0], default=None)
        if b is None: q = np.asarray(g.minimum_rotated_rectangle.exterior.coords); b = max(((np.hypot(*(q[j + 1] - q[j])), LineString(q[j:j + 2])) for j in range(4)), key=lambda e: e[0])
        q = np.asarray(b[1].coords); v = math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]); basta = []
        for vv in (v, v + math.pi / 2):
            c, s = math.cos(vv), math.sin(vv); G = shapely.transform(g, lambda p: np.stack([p[:, 0] * c + p[:, 1] * s, -p[:, 0] * s + p[:, 1] * c], 1)); u0, w0, u1, w1 = G.bounds; shapely.prepare(G); n = max(1, int((w1 - w0 + .6) // MOD)); st = w0 + (w1 - w0 - n * MOD) / 2 if (w1 - w0) >= MOD else w0; ny = []
            for i in range(n):
                mid = st + i * MOD + MOD / 2
                for sida in (-1, 1):
                    y0, y1 = sorted((mid + sida * GANG / 2, mid + sida * (GANG / 2 + L))); x = u0 + .3; run = None; antal = 0
                    while x + W <= u1:
                        ok = G.contains(box(x + .1, y0 + .1, x + W - .1, y1 - .1)) and G.contains(Point(x + W / 2, mid)); full = antal >= 24
                        if ok and not full: run = run if run is not None else x; antal += 1; x += W; continue
                        if run is not None and antal >= 4: ny.append((run, mid, sida, antal))
                        run = None; antal = 0; x += 7 if full else W
                    if run is not None and antal >= 4: ny.append((run, mid, sida, antal))
            if sum(r[3] for r in ny) > sum(r[3] for r in basta or [(0, 0, 0, 0)]): basta = [(r[0] * c - r[1] * s, r[0] * s + r[1] * c, vv, r[3], r[2] * (GANG + L) / 2) for r in ny]
        rader += basta
    return k, [[round(x * S), round(z * S), round((v % math.tau) * 1e4), int(n), round(s * S)] for x, z, v, n, s in rader], K.area


def main():
    init(); ks = json.load(open(f'{OUT}/index.json'))['chunks']
    if len(sys.argv) > 4: x0, z0, x1, z1 = [float(v) * 2 for v in sys.argv[1:5]]; ks = [k for k in ks if x0 <= int(k.split('_')[0]) < x1 and z0 <= int(k.split('_')[1]) < z1]
    print(len(ks), 'kvarter', flush=True); mp.set_start_method('fork'); tot = np.zeros(4)
    with mp.Pool(int(os.environ.get('NP', 3))) as p:
        for k, r, ar in p.imap_unordered(block, ks, chunksize=8):
            f = f'{OUT}/x/{k}.bin'; b = Bin()
            if os.path.exists(f):
                h, d = las(f); ty = dict(i4='<i4', u1='u1', u2='<u2', i2='<i2', u4='<u4')
                for n, (t, o, c) in h['a'].items():
                    if n != 'pk': b.put(n, np.frombuffer(d, ty[t], c, o).copy())
                if not r and 'pk' not in h['a']: continue
                extra = {q: v for q, v in h.items() if q != 'a'}; assert not extra, extra
            elif not r: continue
            if r: b.put('pk', np.array(r, np.int32).ravel())
            b.save(f); tot += [1, len(r), sum(q[3] for q in r), ar]
    ix = json.load(open(f'{OUT}/index.json')); ix['x'] = sorted(f[:-4] for f in os.listdir(f'{OUT}/x')); json.dump(ix, open(f'{OUT}/index.json', 'w'), separators=(',', ':')); print('kvarter %d, rader %d, rutor %d, yta %d m2' % tuple(tot))


if __name__ == '__main__': main()
