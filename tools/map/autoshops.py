"""Fyller stadens butikshus med riktiga butiker: skriver public/world/auto.json (kedjor, gator) och auto.bin.
Varje väggbit mot en gata eller parkering delas i lägen, och varje läge får en kedja som ryms på djupet.
  python tools/map/autoshops.py            # behöver data/cache/prep.pkl (build.py prep) och shops.json
  STAD=nyc python tools/map/autoshops.py   # läser husen ur de färdiga kvarteren (public/nyc/c): flaggan 2 = butik i gatuplan
Listan granskas sedan av tests/auto.test.ts; dörrar som inte går att gå in genom skrivs till tools/map/auto_bort.json och hoppas över nästa gång."""
import gzip, json, math, os, pickle
import numpy as np, shapely
from shapely import LineString, Point, STRtree
from shapely.geometry.polygon import orient
from config import *
from build import CACHE, STOR, btype, polys
from chains import C
from shops import DJUP

DEPTH = {**{k: 15 for k in ('klader', 'mat', 'elektronik', 'inredning', 'verkstad', 'arkad', 'juvel', 'pant', 'bank', 'klinik')}, 'diner': 14, 'frisor': 11, 'tatuering': 13, **DJUP}
GRUND = [n for n, k in enumerate(C) if k[0] == 'frisor']  # ryms där inget annat går in på djupet
GLEST = dict(bio=2300, tatuering=560, klinik=640)  # minsta avstånd mellan två av samma sort: så många som i en riktig stad
STRIP = LineString(dict(nyc=[(-2500, 5700), (-1000, 3000), (-300, 1500), (0, 0), (600, -2600)], la=[(-3500, 300), (0, 0), (2500, 0), (6800, 5200), (8600, 5600)]).get(STAD, [(0, 3600), (0, -2600), (2300, -5200), (3200, -6800)]))   # stadens livligaste gata
BORT = f'{ROOT}/tools/map/auto_bort{"_" + STAD if STOR else ""}.json'; RYMS = .8 if STOR else .93   # hur stor del av rummet som måste rymmas i huset


def stor():
    """Husen i New York och Los Angeles, precis som de står i de färdiga kvarteren."""
    from siluett import las
    g = f'{CACHE}/auto_vag.pkl'
    if not os.path.exists(g) or os.path.getmtime(g) < os.path.getmtime(f'{CACHE}/prep.pkl'):
        dem, n, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); pickle.dump((dem, [(np.asarray(e['q']), n.ways[e['w']]['cid'], n.ways[e['w']]['nm']) for e in n.edges if 3 <= n.ways[e['w']]['cid'] <= 13]), open(g, 'wb'), 5)
    dem, E = pickle.load(open(g, 'rb')); bl, B = [], []
    for f in sorted(os.listdir(f'{OUT}/c')):
        cx, cz = map(int, f[:-4].split('_')); a = las(f'{OUT}/c/{f}')
        if 'hb' not in a: continue
        hb = a['hb'].reshape(-1, 15); hv = a['hv'].reshape(-1, 2) / 50. + np.array([cx, cz]) * 500; o = 0
        for r in hb:
            q = hv[o:o + r[10]]; o += int(r[10:10 + r[9]].sum())
            if len(q) < 3 or r[4] > 25: continue
            p = shapely.Polygon(q); p = p if p.is_valid else p.buffer(0)
            if p.is_empty: continue
            i = len(bl); b = (f'{f}/{i}', '', '', '', r[3] / 10, 0, False, '', '', '', p); bl.append(b)
            if r[8] & 2 and p.geom_type == 'Polygon' and p.area > 90 and r[4] < 10: B.append((i, p, 2, b))
    print(len(bl), 'hus,', len(B), 'med butik i gatuplan', flush=True); return dem, bl, B, E


def lite():
    f = f'{CACHE}/auto.pkl'; src = f'{CACHE}/prep.pkl'
    if STOR: return stor()
    if os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(src): return pickle.load(open(f, 'rb'))
    dem, n, bl, lu, *_ = pickle.load(open(src, 'rb')); LU = [(x[1], x[-1]) for x in lu if x[1] in ('residential', 'retail', 'commercial', 'industrial', 'works') and x[-1].geom_type.endswith('Polygon')]; LT = STRtree([g for _, g in LU]); B = []
    E = [(np.asarray(e['q']), n.ways[e['w']]['cid'], n.ways[e['w']]['nm']) for e in n.edges if 3 <= n.ways[e['w']]['cid'] <= 13]
    for i, b in enumerate(bl):
        for p in polys(b[10]):
            if p.area < 34: continue
            c = p.centroid; ks = sorted(LT.query(c, predicate='within')); ty = btype(b, p.area, LU[ks[0]][0] if len(ks) else '')
            if ty in (2, 3): B.append((i, p, ty, b))
    d = (dem, bl, B, E); pickle.dump(d, open(f, 'wb'), 5); return d


def main():
    dem, bl, B, E = lite(); used = {i for u in json.load(open(f'{ROOT}/tools/map/hotels.json')) for i in u['ids']}; H = json.load(open(f'{OUT}/hotels.json')); S = json.load(open(f'{OUT}/shops.json')).get('shops', []); hem = json.load(open(f'{OUT}/homes.json')).get('homes', [])
    nej = [shapely.Polygon(p).buffer(3) for h in H['hotels'] for p in h['pod'] + [t['p'] for t in h['tow']]] + [shapely.Polygon(m['p']).buffer(6) for m in H['landmarks'] if m.get('p') and len(m['p']) > 3] + [Point(m['x'], m['z']).buffer(30) for m in H['landmarks'] if not m.get('p') and not m.get('br')] + [Point(h['door'][:2]).buffer(24) for h in hem]
    def rum(m, nn, W, D): tv = np.array([nn[1], -nn[0]]); return shapely.Polygon([m + tv * W / 2, m - tv * W / 2, m - tv * W / 2 - nn * D, m + tv * W / 2 - nn * D])
    for s in S: d = s['door']; m, nn = np.array(d[:2]), np.array(d[2:4]); nej += [rum(m, nn, s['w'] + 2, DJUP.get(s['kind'], 15)), rum(m + nn * 9, nn, 11, 9)]
    nej = [p if p.is_valid else p.buffer(0) for p in nej]; NT = STRtree(nej); EL = [LineString(q) for q, _, _ in E]; ET = STRtree(EL); allt = STRtree([b[10] for b in bl]); bort = set(map(tuple, json.load(open(BORT)))) if os.path.exists(BORT) else set()
    out, streets, near, stat = [], {}, {}, {}; gles = {k: [tuple(s['door'][:2]) for s in S if s['kind'] == k] for k in GLEST}
    def gata(m, nn, R=75):
        """Vetter väggen mot en gata eller infart? Tre siktlinjer rakt fram och snett. Ger (avstånd, kant) eller None. Gator med namn går först."""
        best = None
        for a in (0, -.55, .55):
            c, s_ = math.cos(a), math.sin(a); r = np.array([nn[0] * c - nn[1] * s_, nn[0] * s_ + nn[1] * c]); p0 = Point(m + nn * .6); ray = LineString([m + nn * .6, m + r * R]); db = min((bl[x][10].intersection(ray).distance(p0) for x in allt.query(ray, predicate='intersects')), default=1e9)
            if db < 9: continue
            for x in ET.query(ray, predicate='intersects'):
                d = EL[x].intersection(ray).distance(p0)
                if d > db: continue
                w = d - (45 if E[x][2] else 0)
                if best is None or w < best[0]: best = (w, d, x)
        return best and best[1:]
    for i, p, ty, b in B:
        if b[0] in used or b[6]: continue
        h = float(b[4] or 0) or (b[5] * 3.4 + 1.2 if b[5] else 5.6 if ty == 2 else 8.5)
        if h < 4.3 or h > 60 and not STOR: continue
        cc = p.centroid; ds = STRIP.distance(cc); cap = 5 if STOR else 12 if ds < 8000 else 8; key = (math.floor(cc.x / 500), math.floor(cc.y / 500))
        q = np.asarray(orient(p.simplify(.4), 1.0).exterior.coords); pb = p.buffer(.3); r = np.random.default_rng([i, 7]); mine, pal, full, w0 = [], [], None, None
        walls = []
        for a, c in zip(q[:-1], q[1:]): # väggar mot en namngiven gata går först
            L = math.hypot(*(c - a))
            if L < (9.4 if STOR else 13.2): continue
            n0 = np.array([(c - a)[1], -(c - a)[0]]) / L; v = gata((a + c) / 2, n0); walls.append((L * (1 if not v or not E[v[1]][2] or v[0] > 60 else 4.5 if E[v[1]][1] <= 9 else 2.5), L, a, c, v))
        walls.sort(key=lambda w: -w[0])
        for _, L, a, c, v0 in walls:
            if len(mine) >= cap: break
            u = (c - a) / L; nn = np.array([u[1], -u[0]])
            if L < 40 and not v0: continue
            t = .3 if L < 30 else .8
            smal = STOR and L < 17   # smalt hus: dörren mitt på, rummet får gå in lite bakom grannens vägg
            stor = ty == 3 and L >= 27 and h >= 5 and not any(C[x][7] == 'S' for x in pal); rest = [] if not stor else [None]
            while rest or (L - t > (8.9 if smal else 12.9) and len(mine) < cap):
                big = bool(rest); rest = []; c0 = L / 2 if big or smal else t + 7
                if not big and ty == 3 and any(C[x][7] == 'S' for x in pal[:1]) and L >= 27 and w0 is a and t + 18 > L / 2 - 13 and t < L / 2 + 13: t = L / 2 + 13; continue
                m0 = a + u * c0; v = gata(m0, nn, 150 if big else 75); hopp = 0 if big else 99 if smal else 4
                if not v: t += 0 if big else 99 if smal else 6; continue
                d, j = v; nog = {k for k, r0 in GLEST.items() if any(math.dist(o, m0) < r0 for o in gles[k])}
                w = np.array([k[6] * (k[0] not in nog) * ((k[7] == 'S') == big) * (0 if k[7] == 'c' and ds > 1800 else 1.6 if k[7] == 'c' else 2.2 if k[7] == 'i' and ty == 3 else 1) * (1 if big or smal or L - t >= k[3] + 1 else 0) * (0 if any(o[0] == n and math.dist(o[1], m0) < 700 for o in near.get(key, [])) else 1) * (.25 if k[0] in [C[x][0] for x in pal[-2:]] and k[0] != 'diner' else 1) for n, k in enumerate(C)]); ok = None
                if w.sum() == 0: t += hopp; continue
                for n in [*r.choice(len(C), size=min(9, int((w > 0).sum())), replace=False, p=w / w.sum()), *[x for x in GRUND if w[x] > 0]]:
                    k = C[n]; W, D = k[3], DEPTH[k[0]]; m = a + u * (c0 if big or smal else t + (W + .9) / 2); R = rum(m, nn, W, D)
                    if R.intersection(pb).area / R.area < (.62 if smal else RYMS): continue
                    ok = (n, k, W, D, m, R); break
                if not ok: t += hopp; continue
                n, k, W, D, m, R = ok; ute = rum(m + nn * 8.4, nn, 9.4, 8); V = rum(m, nn, W + .5, D)
                if any(math.dist(m, x) < 16 for x in bort) or any(nej[x].intersects(V) or nej[x].intersects(ute) for x in NT.query(shapely.union(V, ute))) or any(bl[x][10].intersection(ute).area > .5 for x in allt.query(ute)) or any(v.intersection(V).area > .4 or v.intersects(ute) for v in mine): t += hopp; continue
                tv = np.array([nn[1], -nn[0]]); g = [float(dem(*(m + nn * s + tv * e))) for s in (0, 2, 5) for e in (-4, 0, 4)]
                if max(g) - min(g) > .4: t += hopp; continue
                if full is None: full = max(float(dem(*v)) for v in q)
                if full - g[1] > .9 or full + h - g[1] < 4.3: t += hopp; continue
                nm = E[j][2] or ''; si = streets.setdefault(nm, len(streets)); mine.append(V); pal.append(n); w0 = a if big else w0
                for e in [(key[0] + x, key[1] + y) for x in (-1, 0, 1) for y in (-1, 0, 1)]: near.setdefault(e, []).append((n, (float(m[0]), float(m[1]))))
                out.append([round(m[0] * 100), round(m[1] * 100), round(math.atan2(nn[0], nn[1]) * 1e4), round(g[1] * 100), n, round((full + h - g[1]) * 10), si, key[0], key[1]]); stat[k[0]] = stat.get(k[0], 0) + 1; k[0] in gles and gles[k[0]].append((float(m[0]), float(m[1])))
                if not big: t += W + 1.1 + (20 if ty == 3 and L > 60 else 0)
    out.sort(key=lambda s: (s[7], s[8])); out = np.array(out)[glesa(np.array(out), [k[3] for k in C])].tolist(); open(f'{OUT}/auto.bin', 'wb').write(gzip.compress(np.array(out, '<i4').tobytes(), 9, mtime=0)); json.dump(dict(n=len(out), chains=[dict(kind=k[0], name=k[1], sub=k[2], w=k[3], col=k[4], **({'like': k[5]} if k[5] else {}), **({'big': 1} if k[7] == 'S' else {})) for k in C], streets=list(streets)), open(f'{OUT}/auto.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    print(len(out), 'butiker', stat, len(streets), 'gator', os.path.getsize(f'{OUT}/auto.bin') // 1024, 'kB'); x = np.array(out)[:, :2] / 100; print('inom 600 m från the Strip/centrum', int((shapely.distance(shapely.points(x), STRIP) < 600).sum()))


def glesa(b, w):
    """Butiker som ligger delvis i varandra (hus vägg i vägg, husdelar i samma vägg): behåll en. b = raderna, w = kedjornas bredd. Svaret är vilka rader som ska vara kvar."""
    from scipy.spatial import cKDTree
    P = b[:, :2] / 100; a = b[:, 2] / 1e4; n = np.c_[np.sin(a), np.cos(a)]; w = np.array(w)[b[:, 4]]; i, j = cKDTree(P).query_pairs(25, output_type='ndarray').T; v = P[j] - P[i]
    bad = ((n[i] * n[j]).sum(1) > .95) & (np.abs((v * n[i]).sum(1)) < 2.5) & ((w[i] + w[j]) / 2 - np.abs(v[:, 0] * n[i][:, 1] - v[:, 1] * n[i][:, 0]) > .5); E = list(zip(i[bad].tolist(), j[bad].tolist())); bort = set()
    while True:
        cnt = {}
        for e in E:
            if e[0] in bort or e[1] in bort: continue
            for x in e: cnt[x] = cnt.get(x, 0) + 1
        if not cnt: break
        bort.add(max(cnt, key=lambda q: (cnt[q], w[q], q)))
    k = np.ones(len(b), bool); k[list(bort)] = False; return k


def bara_bort():
    """BARA=bort: tar bort dörrarna i auto_bort ur den färdiga listan utan att räkna om allt (annars flyttar nya butiker in på platserna)."""
    b = np.frombuffer(gzip.decompress(open(f'{OUT}/auto.bin', 'rb').read()), '<i4').reshape(-1, 9); X = set(map(tuple, json.load(open(BORT)))); k = np.array([(round(r[0] / 100), round(r[1] / 100)) not in X and (math.floor(r[0] / 100 + .5), math.floor(r[1] / 100 + .5)) not in X for r in b]); J = json.load(open(f'{OUT}/auto.json')); q = np.where(k)[0]; k[q[~glesa(b[q], [c['w'] for c in J['chains']])]] = False; J['n'] = int(k.sum())
    open(f'{OUT}/auto.bin', 'wb').write(gzip.compress(b[k].tobytes(), 9, mtime=0)); json.dump(J, open(f'{OUT}/auto.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(len(b), '->', J['n'], 'butiker')


if __name__ == '__main__': bara_bort() if os.environ.get('BARA') == 'bort' else main()
