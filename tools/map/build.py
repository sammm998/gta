"""Bygger spelvärlden: OSM + USGS + Sentinel -> public/world/ (500 m-block, terräng, nav-graf, karta).

  python tools/map/build.py prep            # vägnät, nav-graf, fjärrterräng (ca 2 min)
  python tools/map/build.py chunks [x0 z0 x1 z1]   # block, i kilometer runt origo (utan argument: allt)
"""
import gzip, json, math, os, pickle, sys, time, hashlib
from collections import defaultdict
import numpy as np, shapely, duckdb
from shapely import STRtree, LineString, Polygon, MultiPolygon, Point, box, unary_union
from shapely.geometry.polygon import orient
from shapely.ops import substring
from config import *
import flod
from net import Dem, all_net, CLS, num, wkt_pts, FOOT

STOR = STAD != 'vegas'         # New York och Los Angeles: egna husstilar (stadshus.py), trottoarer och träd
CACHE = os.path.join(ROOT, 'data', 'cache') if not STOR else os.path.join(ROOT, 'data', 'cache', STAD); Q = 50.0           # 2 cm upplösning
import gravar
if STOR: import stadshus, gator, byggplats
STRIP = LineString([ll2xz(-115.1733, 36.0800), ll2xz(-115.1728, 36.1147), ll2xz(-115.1690, 36.1290), ll2xz(-115.1560, 36.1475)]).buffer(520)
DOWNTOWN = LineString([ll2xz(-115.1475, 36.1725), ll2xz(-115.1360, 36.1655)]).buffer(380)
if STOR: STRIP = DOWNTOWN = Polygon()

# markmaterial (index i ground-shadern)
ROAD, LOT, WALK, PLAZA, GRASS, GRAVEL, DESERT, MEDIAN, POOL, SAND, GREEN, RUNWAY, BALLAST, WATER, PATH, FIELD, DIRT = range(17); SETT = 22   # gatsten


from build_bin import Bin  # noqa: E402



def polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    if hasattr(g, 'geoms'): return [p for q in g.geoms for p in polys(q)]
    return []


def areal(g):
    """Behåller bara ytor (skärningar kan ge kvar lösa linjer och punkter)."""
    p = polys(g); return MultiPolygon(p) if len(p) != 1 else p[0]


def wkb_xz(wkb):
    g = shapely.from_wkb(bytes(wkb))
    return shapely.transform(g, lambda c: np.stack(ll2xz(c[:, 0], c[:, 1]), 1))


def rng(*a): return np.random.default_rng(int(hashlib.md5(repr(a).encode()).hexdigest()[:12], 16))


# ------------------------------------------------------------------ förberedelse
def prep():
    t = time.time(); dem = Dem(); n = all_net(dem, gator.bredder if STOR else None); print('vägnät', len(n.edges), round(time.time() - t), 's', flush=True)
    c = duckdb.connect()
    B = c.execute(f"SELECT id,name,subtype,class,height,num_floors,min_height,roof_shape,has_parts,src,wkb FROM '{RAW}/ov_building.parquet'").fetchall()
    bl = [(b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9], wkb_xz(b[10])) for b in B] if not STOR else gator.husrader(c, wkb_xz); print('byggnader', len(bl), round(time.time() - t), flush=True)
    get = lambda tab, cols: [(*r[:-1], wkb_xz(r[-1])) for r in c.execute(f"SELECT {cols}, wkb FROM '{RAW}/{tab}.parquet'").fetchall()]
    lu = get('ov_land_use', 'subtype,class,name'); wa = get('ov_water', 'subtype,class,name')
    ld = get('ov_land', 'subtype,class,map_entries(source_tags)'); inf = get('ov_infrastructure', 'subtype,class,height,map_entries(source_tags)')
    bt = STRtree([b[10] for b in bl]); hid = 0
    for e in n.edges:
        w = n.ways[e['w']]
        if w['cid'] >= 13 and not w['tunnel']:
            L = LineString(e['q']); m = L.interpolate(.5, normalized=True)
            for k in bt.query(L, predicate='intersects'):
                b = bl[k]
                if (b[6] or 0) < 3 and b[3] not in ('roof', 'canopy', 'carport') and b[10].contains(m) and L.intersection(b[10]).length > .6 * e['L']: e['hid'] = True; hid += 1; break
    print('dolda garagevägar', hid)
    os.makedirs(CACHE, exist_ok=True)
    for w in n.ways: w.pop('k', None); w.pop('p', None)
    if STOR: gator.vatten(dem, wa, ld); gator.dack(n, dem)
    pickle.dump((dem, n, bl, lu, wa, ld, inf), open(f'{CACHE}/prep.pkl', 'wb'), 5); print('sparat', round(time.time() - t), flush=True)
    far(dem); nav(n, dem)


def far(dem):
    """Fjärrterräng: 40 m-höjder, satellitfärg, och nattljus."""
    from PIL import Image
    g = dem.g[::4, ::4]
    if STOR: g = np.where(dem.vat[::4, ::4], gator.HAV - 4, g).astype(np.float32)   # havsbottnen: vattenytan ritas för sig i spelet
    lo = float(g.min()); st = 0.03
    b = Bin(); b.put('h', np.clip((g - lo) / st, 0, 65535).astype(np.uint16)); b.save(f'{OUT}/terrain.bin', nx=g.shape[1], nz=g.shape[0], x0=dem.x0, z0=dem.z0, step=40, lo=lo, scale=st)
    im = Image.open(f'{RAW}/sat.png'); W_, H_ = im.size; x0, z0 = ll2xz(W, N); x1, z1 = ll2xz(E, S)
    fx = lambda x: (x - x0) / (x1 - x0) * W_; fz = lambda z: (z - z0) / (z1 - z0) * H_
    im = im.transform((8192, 5120), Image.EXTENT, (fx(dem.x0), fz(dem.z0), fx(dem.x1), fz(dem.z1)), Image.BICUBIC)
    a = np.asarray(im).astype(np.float32)[..., :3]
    os.makedirs(f'{OUT}/sat', exist_ok=True)
    for j in range(5):
        for i in range(8): Image.fromarray(a[j * 1024:j * 1024 + 1024, i * 1024:i * 1024 + 1024].astype(np.uint8)).save(f'{OUT}/sat/{i}_{j}.webp', quality=82, method=6)
    im.resize((1024, 640), Image.LANCZOS).save(f'{OUT}/sat/low.webp', quality=80)
    ix = json.load(open(f'{OUT}/index.json')) if os.path.exists(f'{OUT}/index.json') else {}   # behåll listorna över block (chunks) och detaljfiler (x)
    ix.update(x0=dem.x0, z0=dem.z0, x1=dem.x1, z1=dem.z1, chunk=CHUNK); json.dump(ix, open(f'{OUT}/index.json', 'w'), separators=(',', ':'))
    print('fjärrterräng klar', g.shape, flush=True)


def nav(n, dem):
    """Global graf för trafik, GPS och karta."""
    E_ = [(i, e) for i, e in enumerate(n.edges) if n.ways[e['w']]['cid'] <= 13 and not n.ways[e['w']]['tunnel'] and not e.get('hid')]
    used = sorted({k for _, e in E_ for k in (e['a'], e['b'])}); idx = {k: i for i, k in enumerate(used)}
    pts = []; off = [0]; ints = []; fl = []
    for i, e in E_:
        w = n.ways[e['w']]; q = np.asarray(LineString(e['q']).simplify(.35).coords); pts.append(q); off.append(off[-1] + len(q))
        ph = [n.phase.get((i, k), 0) for k in (0, 1)]
        ints.append([idx[e['a']], idx[e['b']], w['cid'] | w['ow'] << 5 | w['f'] << 6 | w['b'] << 10 | w['ctr'] << 14 | int(e['inside']) << 15, e['ctl'][0] | e['ctl'][1] << 2 | ph[0] << 4 | ph[1] << 5, w['name'], round(w['w'] * 100)])
        fl.append([e['L'], w['sp'], w['lw'], w['sr'], w['sl'], e['t'][0], e['t'][1]])
    P = np.concatenate(pts); y = np.concatenate([profile(n, e, dem, q) for (i, e), q in zip(E_, pts)])
    cl = {}; cid = np.array([cl.setdefault(n.cl[k], len(cl)) for k in used]); sig = np.array([n.signal[k] for k in used])
    b = Bin(); b.put('nx', n.pos[used].astype(np.float32).ravel()); b.put('ncl', (cid * 2 + sig).astype(np.int32)); b.put('ny', n.y[used].astype(np.float32))
    b.put('e', np.array(ints, np.int32).ravel()); b.put('ef', np.array(fl, np.float32).ravel()); b.put('off', np.array(off, np.int32))
    b.put('p', np.round(P * 10).astype(np.int32).ravel()); b.put('py', np.round(y * 20).astype(np.int16))
    names = sorted(n.names, key=n.names.get); b.save(f'{OUT}/nav.bin', names=names); print('nav', len(E_), 'kanter', os.path.getsize(f'{OUT}/nav.bin') / 1e6, 'MB', flush=True)


def profile(n, e, dem, q):
    """Höjd längs en kant. Upphöjda delar går rakt mellan noderna, annars följs marken."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = d / max(d[-1], 1e-6)
    ya, yb = n.y[e['a']], n.y[e['b']]; la, lb = ya - n.ground[e['a']], yb - n.ground[e['b']]
    w = n.ways[e['w']]; g = dem(q[:, 0], q[:, 1])
    if (w['bridge'] or w['layer'] > 0) and not e.get('low'): return ya + (yb - ya) * s
    if la < .25 and lb < .25: return g
    lin = ya + (yb - ya) * s; return np.maximum(g, lin) if min(la, lb) < .25 else np.maximum(g - 1, lin)


# ------------------------------------------------------------------ block
D = None
def init():
    global D
    dem, n, bl, lu, wa, ld, inf = pickle.load(open(f'{CACHE}/prep.pkl', 'rb'))
    class C: pass
    D = C(); D.dem, D.n, D.bl = dem if STOR else DamDem(dem), n, bl
    for k, q in () if STOR else (n.pos.items() if isinstance(n.pos, dict) else enumerate(n.pos)):
        if abs(q[0] - HD[0]) < 200 and abs(q[1] - HD[1]) < 200: n.y[k] = float(D.dem(q[0], q[1])) if float(D.dem(q[0], q[1])) < float(dem(q[0], q[1])) - .01 else n.y[k]
    D.eL = [LineString(e['q']) for e in n.edges]; D.eT = STRtree(D.eL)
    D.elev = np.zeros(len(n.edges), bool)
    for i, e in enumerate(n.edges):
        w = n.ways[e['w']]; D.elev[i] = (w['bridge'] or w['layer'] > 0) and not e.get('low') or n.y[e['a']] - n.ground[e['a']] > .3 or n.y[e['b']] - n.ground[e['b']] > .3
    D.bT = STRtree([b[10] for b in bl]); D.lu = lu; D.luT = STRtree([x[-1] for x in lu]); D.wa = wa; D.waT = STRtree([x[-1] for x in wa]); D.rann = flod.init(wa, dem) if STAD == 'la' else set()
    D.ld = ld; D.ldT = STRtree([x[-1] for x in ld]); D.inf = inf; D.infT = STRtree([x[-1] for x in inf])
    D.fL = [LineString(f[3]) for f in n.foot]; D.fT = STRtree(D.fL)
    if STOR and os.path.exists(f'{OUT}/aero.json'):   # taxibanor som saknas bland kartans vägar (37 st) finns i Overtures lista: utan dem växer det gräs under den gula linjen
        har = unary_union([LineString(a[2]).buffer(9) for a in n.aero if a[1].get('aeroway') in ('taxiway', 'taxilane', 'runway')]); shapely.prepare(har); D.extrataxi = []
        for t in json.load(open(f'{OUT}/aero.json'))['taxi']:
            L = LineString(np.array(t['p']).reshape(-1, 2))
            if L.difference(har).length > 15: n.aero.append((0, {'aeroway': 'taxilane' if t['k'] else 'taxiway'}, np.array(t['p']).reshape(-1, 2))); D.extrataxi.append(L)
    D.rL = [LineString(r[2]) for r in n.rail]; D.rT = STRtree(D.rL); D.aL = [LineString(a[2]) for a in n.aero]; D.aT = STRtree(D.aL)
    if STOR: gator.init(D)
    if STOR: import hogbana; globals()['hogbana'] = hogbana; hogbana.init(D)
    hp = f'{ROOT}/tools/map/hotels.json' if not STOR else f'{ROOT}/tools/map/marken_{STAD}.json'; D.hot = {}
    if os.path.exists(hp):
        for h in json.load(open(hp)):
            for k in h['ids']: D.hot[k] = h['id']
        if STOR: Y = [h for h in json.load(open(hp)) if h.get('fri')]; D.fri = unary_union([Polygon(h['fri']) for h in Y]) if Y else Polygon(); D.dem = LotDem(D.dem, [(Polygon(h['fri']).buffer(-h.get('in', 0)), h['y']) for h in Y if h.get('y') is not None]); D.golv = [(h['golv'], Polygon(h['fri'])) for h in Y if h.get('golv')]   # planer och isbanor: jämn mark, inga träd. golv = stenlagt
    hq = f'{ROOT}/tools/map/homes.json' if not STOR else f'{ROOT}/tools/map/homes_{STAD}.json'; D.tomt = []; D.tmark = []; D.ttrad = []   # hus som går att köpa: egna byggen, egen pool, inga gamla träd på tomten
    if os.path.exists(hq):
        for h in json.load(open(hq)):
            for k in h['ids']: D.hot[k] = h['id']
            D.tomt.append((Polygon(h['lot']), Polygon(h['pool']))); D.tmark.append([(m, Polygon(r)) for m, r in h['mark']]); D.ttrad.append(h['trad'])
        D.dem = LotDem(D.dem, [(Polygon(h['lot']), h['y']) for h in json.load(open(hq))])


HD = (39106.0, 11041.0)   # Hoover Dams mitt (krönets cirkel, radie 150 m)
class DamDem:
    """Höjddata där krönet på Hoover Dam är jämnt. Själva dammen byggs i places.ts."""
    def __init__(s, d): s.d = d
    def __getattr__(s, k): return getattr(s.d, k)
    def __call__(s, x, z):
        h = s.d(x, z); X, Z = np.asarray(x, float) - HD[0], np.asarray(z, float) - HD[1]; r = np.hypot(X, Z)
        if np.all(r > 200): return h
        a = np.arctan2(Z, X); on = (np.abs(r - 150.5) < 15) & (a > -2.02) & (a < .44); return np.where(on, np.minimum(h, -254.62), h)
class LotDem:
    """Höjddata där tomterna till husen som går att köpa är jämna. Ändringen läggs i 10 m-nätets punkter, så att mark och vägmarkeringar följs åt."""
    def __init__(s, d, lots):
        s.d = d; s.g = {}; s.b = []
        for lot, y in lots:
            a, b, c, e = lot.buffer(24).bounds; s.b.append((a, b, c, e))
            for i in range(math.floor(a / 10), math.ceil(c / 10) + 1):
                for k in range(math.floor(b / 10), math.ceil(e / 10) + 1):
                    r = lot.distance(Point(i * 10., k * 10.)); w = 1 - min(1, max(0, (r - 9) / 14)); w = w * w * (3 - 2 * w)
                    if w > 0: s.g[i, k] = (y - float(d(i * 10., k * 10.))) * w
    def __getattr__(s, k): return getattr(s.d, k)
    def __call__(s, x, z):
        h = s.d(x, z); X, Z = np.asarray(x, float), np.asarray(z, float)
        if not any(np.any((X > a) & (X < c) & (Z > b) & (Z < e)) for a, b, c, e in s.b): return h
        i, k = np.floor(X / 10).astype(int), np.floor(Z / 10).astype(int); u, v = X / 10 - i, Z / 10 - k; G = np.vectorize(lambda a, b: s.g.get((int(a), int(b)), 0.), otypes=[float])
        return h + G(i, k) * (1 - u) * (1 - v) + G(i + 1, k) * u * (1 - v) + G(i, k + 1) * (1 - u) * v + G(i + 1, k + 1) * u * v
SW_STRIP = 4.6
def block(cx, cz, M=60.0):
    """Ett 500 m-block. Geometrin beräknas med marginal M så att grannblock passar ihop."""
    n, dem = D.n, D.dem; X0, Z0 = cx * CHUNK, cz * CHUNK; R = box(X0, Z0, X0 + CHUNK, Z0 + CHUNK); RM = box(X0 - M, Z0 - M, X0 + CHUNK + M, Z0 + CHUNK + M)
    strip = R.intersects(STRIP); dt = R.intersects(DOWNTOWN); rnd = rng('b', cx, cz)
    out = Bin(); meta = {}
    # höjdnät 10 m
    gx, gz = np.meshgrid(np.arange(51) * 10. + X0, np.arange(51) * 10. + Z0); H = dem(gx, gz); lo = float(H.min())
    out.put('h', np.round((H - lo) * 50).astype(np.uint16)); meta['lo'] = round(lo, 3); meta['hi'] = round(float(H.max()), 2)
    rel = lambda g: np.round((np.asarray(g) - [X0, Z0]) * Q).astype(np.int32)

    # ---- vägar på marken
    road, lots, walk, keep, ribbons, decks, fram, sett = [], [], [], [], [], [], [], []; STEN = ('sett', 'cobblestone', 'unhewn_cobblestone'); tat = STOR and gator.NYC and gator.omrade(X0 + 250, Z0 + 250) in ('fidi', 'tribeca', 'soho', 'flatiron', 'chelsea', 'garment', 'hudson', 'midtown', 'dtbk', 'lic')
    ei = D.eT.query(RM)
    for i in ei:
        e = n.edges[i]; w = n.ways[e['w']]
        if w['tunnel'] or e.get('hid'): continue
        L = D.eL[i]; c = w['cid']
        if D.elev[i]: decks.append(i); continue
        dead = [k for k in (e['a'], e['b']) if len(n.adj[k]) == 1]
        g = L.buffer(w['w'] / 2, cap_style='round', quad_segs=5)
        if c == 11:
            for k in dead: g = g.union(Point(n.pos[k]).buffer(11.5, quad_segs=6))
        (lots if c in (13, 14, 15) else road).append(g)
        if STOR and w['surf'] in STEN and c not in (13, 14, 15): sett.append(((e['w'],), L.buffer(w['w'] / 2, cap_style='flat')))
        if STOR:
            if c <= 12 and c not in (0, 1, 2, 3):
                walk.append(L.buffer(w['w'] / 2 + gator.TROTT, cap_style='flat'))
                if gator.NYC and (c in gator.AVENY or gator.omrade(X0 + 250, Z0 + 250) in stadshus.GAMMAL): fram.append(L.buffer(w['w'] / 2 + gator.TROTT + 6, cap_style='flat'))
        elif w['sw'] and c not in (0, 1): walk.append(L.buffer(w['w'] / 2 + (SW_STRIP if strip and w['nm'].endswith('Las Vegas Boulevard South') else w['sw'] + (1.0 if strip or dt else 0)), cap_style='flat'))
    U = unary_union(road) if road else Polygon()
    big = U.buffer(6.5, quad_segs=6, join_style='round').buffer(-6.5, quad_segs=6, join_style='round') if road else U
    fill = big.difference(U); med = []; fil = []
    for p in polys(fill):
        if p.area < .02: continue
        (med if p.area > 45 and p.buffer(-.45).area > 8 else fil).append(p)
    U = unary_union([U] + [p.buffer(.02) for p in fil]).buffer(0)
    med = unary_union([p.buffer(-.12) for p in med]) if med else Polygon()
    LU = unary_union(lots) if lots else Polygon()
    # parkeringsytor
    inf = [D.inf[k] for k in D.infT.query(RM, predicate='intersects')]
    park = [g[-1] for g in inf if g[1] == 'parking' and g[-1].geom_type.endswith('Polygon')]
    LU = unary_union([LU] + [p.buffer(0) for p in park]).buffer(1.5, quad_segs=3).buffer(-1.5, quad_segs=3).difference(U) if (lots or park) else LU
    fills = []
    for k in D.luT.query(RM, predicate='intersects'):
        s, cl, nm, g = D.lu[k]
        m = {'grass': GRASS, 'park': GRASS, 'garden': GRASS, 'fairway': GREEN, 'green': GREEN, 'tee': GREEN, 'golf_course': GRASS, 'rough': GRASS, 'driving_range': GREEN, 'bunker': SAND, 'pedestrian': PLAZA, 'pitch': FIELD, 'cemetery': GRASS, 'grave_yard': GRASS, 'dog_park': GRASS, 'recreation_ground': GRASS,
             'flowerbed': GRASS, 'meadow': GRASS, 'construction': DIRT, 'brownfield': DIRT, 'quarry': DIRT, 'playground': SAND, 'golf_hole': None}.get(cl)
        if STOR and m == GRASS and g.area < 90: continue   # en rabatt runt en staty mitt på torget blir annars en grön fyrkant
        if m is not None and g.geom_type.endswith('Polygon'): fills.append((m, g.buffer(0), 1 if cl in ('golf_course', 'park', 'recreation_ground', 'construction', 'brownfield', 'quarry') else 2))
    wat = []
    for k in D.waT.query(RM, predicate='intersects'):
        s, cl, nm, g = D.wa[k]
        if k in D.rann: continue   # betongrännorna i Los Angeles läggs av flod.py
        if g.geom_type.endswith('Polygon'):
            if cl in ('basin', 'wastewater') and g.area > 4000 and s == 'reservoir' and cl == 'basin': fills.append((DIRT, g.buffer(0), 2)); continue   # torra regnbassänger
            wat.append((POOL if cl in ('swimming_pool', 'fountain') else WATER, g.buffer(0)))
        elif cl in ('drain', 'canal', 'ditch') and g.geom_type.endswith('LineString'):
            c = np.asarray(g.segmentize(15).coords) if g.geom_type == 'LineString' else np.concatenate([np.asarray(q.segmentize(15).coords) for q in g.geoms]); hh = dem(c[:, 0], c[:, 1])
            if np.abs(np.diff(hh)).sum() > .07 * g.length + 3: continue   # tunnlar genom berget (Hoover Dams rör), inte diken
            fills.append((RUNWAY, g.buffer(3.2, cap_style='flat'), 2))
    if not STOR and math.hypot(X0 + 250 - HD[0], Z0 + 250 - HD[1]) < 620:   # Lake Mead går ända fram till dammens baksida
        an = np.linspace(-1.80, .22, 40); ring = Polygon([(HD[0] + math.cos(t) * 155.2, HD[1] + math.sin(t) * 155.2) for t in an] + [(HD[0] + math.cos(t) * 196, HD[1] + math.sin(t) * 196) for t in an[::-1]]); W0 = [g for m, g in wat if m == WATER and g.area > 2e3]
        if W0: wat = [(m, g) for m, g in wat if not (m == WATER and g.area > 2e3)] + [(WATER, unary_union(W0 + [ring]).intersection(RM))]
    for (lot, pool), mk in zip(D.tomt, D.tmark):
        if lot.intersects(RM): wat = [(m, g.difference(lot)) for m, g in wat] + [(POOL, pool)]; fills = [(m, g.difference(lot), p) for m, g, p in fills] + [(m, g, 4) for m, g in mk]
    for g in inf:
        if g[1] == 'fountain' and g[-1].geom_type.endswith('Polygon'): wat.append((POOL, g[-1].buffer(0)))
        if g[1] in ('apron', 'helipad') and g[-1].geom_type.endswith('Polygon'): fills.append((RUNWAY, g[-1].buffer(0), 3))
    for k in D.aT.query(RM, predicate='intersects'):
        _, t, xz = n.aero[k]; a = t.get('aeroway'); wd = num(t.get('width')) or {'runway': 45, 'taxiway': 23, 'taxilane': 18}.get(a, 0)
        if a in ('runway', 'taxiway', 'taxilane'): fills.append((RUNWAY, D.aL[k].buffer(wd / 2, cap_style='flat' if a == 'runway' else 'round'), 4))
        elif a == 'apron' and len(xz) > 3 and np.allclose(xz[0], xz[-1]): fills.append((RUNWAY, Polygon(xz).buffer(0), 3))
    for k in D.rT.query(RM, predicate='intersects'):
        _, t, xz = n.rail[k]
        if t.get('railway') in ('rail', 'light_rail', 'narrow_gauge') and t.get('bridge') is None and t.get('tunnel') is None: fills.append((BALLAST, D.rL[k].buffer(2.3, cap_style='flat'), 5))
    # gångvägar + övergångsställen
    cross = []; hi = []; gata = []
    for k in D.fT.query(RM, predicate='intersects'):
        wid, t, _, xz = n.foot[k]; h = t.get('highway'); L = D.fL[k]
        lay = num(t.get('layer'), 0) or 0; br = t.get('bridge') not in (None, 'no')
        if t.get('indoor') == 'yes' or t.get('tunnel') not in (None, 'no') or lay < 0: continue
        if br or lay > 0 or h == 'steps' or t.get('conveying'): hi.append(k); continue
        if t.get('footway') == 'crossing' or t.get('crossing'):
            cross.append((L, t)); continue
        if t.get('area') == 'yes' and len(xz) > 3 and np.allclose(xz[0], xz[-1]): fills.append((SETT if t.get('surface') in STEN else PLAZA, Polygon(xz).buffer(0), 3)); continue
        if STOR and h == 'pedestrian' and t.get('surface') in STEN: gata.append(L); continue
        if tat and t.get('surface') not in ('wood', 'dirt', 'gravel'): continue   # marken är redan stensatt mellan husen
        wd = num(t.get('width')) or (3.4 if strip or dt else 1.9)
        fills.append((WALK if h != 'path' else PATH, L.buffer(min(wd, 9) / 2, cap_style='square', join_style='mitre', mitre_limit=2), 3 if h != 'path' else 1))
    # ---- byggnader
    bi = D.bT.query(RM); bg = [D.bl[k] for k in bi]; foot = unary_union([b[10] for b in bg if not (b[6] or 0) > 2.5 and b[10].is_valid and not (STOR and b[3] in ('roof', 'canopy', 'carport'))]) if len(bg) else Polygon()
    nb = sum(1 for b in bg if R.contains(b[10].centroid)); urban = nb > 14 or strip or dt; meta['urban'] = int(urban); meta['strip'] = int(strip); meta['dt'] = int(dt)
    if STOR: urban = nb > 3 or bool(road)
    if fram and not foot.is_empty: walk.append(unary_union(fram).intersection(foot.buffer(6.5)))   # i New York går trottoaren ända in till husväggen
    W_ = unary_union(walk).difference(unary_union([U, LU])) if walk and urban else Polygon()
    for L in gata: fills.append((SETT, L.buffer(9, cap_style='flat', join_style='mitre').difference(foot.buffer(2.6)), 3))   # gågata av gatsten med trottoar av plattor längs husen
    if STOR:
        for g in D.sand:
            if g.intersects(RM): fills.append((SAND, g, 2))
        for g in D.pir:
            if g.intersects(RM): wat = [(m, w.difference(g)) for m, w in wat]; fills.append((PATH, g, 3 if any(g.contains(Point(q)) for q in gator.BETONG) else 1))
        vv = [g for m, g in wat if m == WATER]   # havet och floden är flera ytor i kartan: utan hopslagning blir det en kajmur mitt ute i vattnet där de möts
        if len(vv) > 1: wat = [(m, g) for m, g in wat if m != WATER] + [(WATER, unary_union([g.intersection(RM).buffer(.05) for g in vv]))]
    # ---- partition i prioritetsordning; varje punkt på marken får exakt ett material
    layers = [(SETT, unary_union([g for q, g in sett if q == k]).intersection(U)) for k in sorted({q for q, _ in sett})] + [(ROAD, U)]   # en yta per gata: raderna läggs tvärs över just den gatan
    if not med.is_empty: layers.append((MEDIAN, med))
    layers += [(m, g) for m, g in wat]
    if D.rann: ov, kant = flod.lager(RM); layers += ov; fills += kant
    if STOR: layers += [(m, g) for m, g in D.golv if g.intersects(R)]
    layers += [(m, g) for m, g, p in fills if p >= 4]
    layers += [(LOT, LU), (WALK, W_)]
    for pr in (3, 2, 1): layers += [(m, g) for m, g, p in fills if p == pr]
    if strip: layers.append((PLAZA, STRIP.intersection(RM).intersection(foot.buffer(38)) if not foot.is_empty else Polygon()))
    if dt: layers.append((PLAZA, DOWNTOWN.intersection(RM)))
    layers += gator.mark(R, X0, Z0, foot, bg) if STOR else [(GRAVEL if urban else DESERT, R)]
    taken = None; P_ = []
    for m, g in layers:
        if g.is_empty: continue
        g = areal(shapely.intersection(areal(g.buffer(0) if not g.is_valid else g), R, grid_size=1 / Q))
        if taken is not None and not g.is_empty: g = areal(shapely.difference(g, taken, grid_size=1 / Q))
        if g.is_empty: continue
        for p in polys(g):
            if p.area > .05: P_.append((m, p))
        taken = g if taken is None else areal(shapely.union(taken, g, grid_size=1 / Q))
    pm, pr_, pc, pv = [], [], [], []
    for m, p in P_:
        p = p.simplify(.03) if m not in (ROAD, LOT, SETT) else p
        if p.is_empty or p.geom_type != 'Polygon': continue
        rs = [np.asarray(r.coords)[:-1] for r in [p.exterior, *p.interiors]]; pm.append(m); pr_.append(len(rs))
        for r in rs: pc.append(len(r)); pv.append(rel(r))
    out.put('pm', np.array(pm, np.uint8)); out.put('pr', np.array(pr_, np.uint16)); out.put('pc', np.array(pc, np.uint16)); out.put('pv', np.concatenate(pv).astype(np.int16).ravel())

    # ---- vägmarkeringar: band per kant (ägs av blocket där mittpunkten ligger)
    rb, rv = [], []
    def ribbon(i, elevated):
        e = n.edges[i]; w = n.ways[e['w']]; L = D.eL[i]; c = w['cid']; mid = L.interpolate(.5, normalized=True)
        if not R.contains(mid) or c in (15, 17): return
        t0, t1 = e['t']; a, b = t0, e['L'] - t1
        if e['inside'] or b - a < 1.5: return
        # stopplinje och övergångsställen vid respektive ände: läs av riktiga crossing-vägar
        q = substring(L, a, b) if (a > 0 or t1 > 0) else L
        q = np.asarray(q.simplify(.05).coords); f = min(8, max(0, w['f'])); bk = min(8, w['b'])
        rb.append([c, f, bk, w['ctr'] | w['ow'] << 1 | int(elevated) << 2 | e['ctl'][0] << 3 | e['ctl'][1] << 5, round(w['w'] * 100), round(w['lw'] * 100), round(w['sr'] * 100), round(w['sl'] * 100), len(q), w['name'], round(t0 * 50), round(t1 * 50), n.phase.get((i, 0), 0) | n.phase.get((i, 1), 0) << 1])
        y = profile(n, e, dem, q); rv.append(np.c_[rel(q), np.round((y - lo) * 50)])
    for i in ei:
        if not n.ways[n.edges[i]['w']]['tunnel'] and not n.edges[i].get('hid'): ribbon(i, D.elev[i])
    if rb: out.put('rb', np.array(rb, np.int32).ravel()); out.put('rv', np.concatenate(rv).astype(np.int32).ravel())
    # upphöjda vägar (däck)
    db, dv = [], []
    for i in decks:
        e = n.edges[i]; w = n.ways[e['w']]
        if not R.contains(D.eL[i].interpolate(.5, normalized=True)): continue
        q = np.asarray(D.eL[i].segmentize(18).coords); y = profile(n, e, dem, q)
        fr = lambda k: int(len(n.adj[k]) >= 3)
        db.append([w['cid'], round(w['w'] * 100), len(q), fr(e['a']) | fr(e['b']) << 1 | (4 if STOR and w.get('del') else 0)]); dv.append(np.c_[rel(q), np.round((y - lo) * 50)])
    # gångbroar, trappor och rulltrappor
    fb, fv = footbridges(hi, R, rel, lo)
    if STOR: a, b = hogbana.ut(out, meta, R, rel, lo); fb += a; fv += b
    if db: out.put('db', np.array(db, np.int32).ravel()); out.put('dv', np.concatenate(dv).astype(np.int32).ravel())
    if fb: out.put('fb', np.array(fb, np.int32).ravel()); out.put('fv', np.concatenate(fv).astype(np.int32).ravel())
    # övergångsställen: klipp mot vägytan
    cb = []
    for L, t in cross:
        x = L.intersection(U)
        for s in ([x] if x.geom_type == 'LineString' else getattr(x, 'geoms', [])):
            if s.geom_type != 'LineString' or not 3 < s.length < 60: continue
            if not R.contains(s.centroid): continue
            a, b = np.asarray(s.coords)[[0, -1]]; mk = t.get('crossing:markings', ''); k = 1 if STAD == 'nyc' and mk not in ('no', 'none', 'lines') and t.get('crossing') != 'unmarked' else 1 if any(q in mk for q in ('zebra', 'ladder', 'continental')) or strip else 0 if mk in ('no', 'none') or t.get('crossing') == 'unmarked' else 2
            if k: cb.append([*rel(a), *rel(b), k])
    if cb: out.put('cb', np.array(cb, np.int32).ravel())
    if STOR:
        hb, hv = stadshus.hus(D, bg, bi, R, rel, lo, dem, gator.butik)
        if hb: out.put('hb', np.array(hb, np.int32).ravel()); out.put('hv', np.concatenate(hv).astype(np.int16).ravel())
    else: buildings(out, bg, bi, R, rel, lo, strip, dt)
    (gator.props if STOR else props)(out, cx, cz, R, RM, rel, U, LU, W_, med, foot, inf, strip, dt, urban, rnd, ei, P_)
    if STOR: byggplats.ut(out, D, R, RM, rel, U, W_, foot, LU)
    gravar.ut(out, D, R, RM, rel, foot, P_, STAD == 'la')
    # räls
    tb, tv, te = [], [], []
    for k in D.rT.query(R, predicate='intersects'):
        _, t, xz = n.rail[k]; ty = t.get('railway'); el = t.get('bridge') not in (None, 'no') or ty in ('monorail',)
        if ty not in ('rail', 'light_rail', 'narrow_gauge', 'monorail') + (('subway',) if STOR else ()) or t.get('tunnel') not in (None, 'no') or STOR and (num(t.get('layer'), 0) or 0) < 0: continue
        x = D.rL[k].intersection(R)
        for s in ([x] if x.geom_type == 'LineString' else getattr(x, 'geoms', [])):
            if s.geom_type != 'LineString' or s.length < 1: continue
            q = np.asarray(s.segmentize(12).coords); y = dem(q[:, 0], q[:, 1]) + (8.5 if el else 0)
            hb_ = hogbana.hojd(k, D.rL[k], q) if STOR and el else None
            if hb_ is not None: y = hb_
            elif STOR and el: y = np.array([max(b, gator.brohojd(n, *p) or 0) for p, b in zip(q, y)])
            te += hogbana.flaggor(k, q, y, dem, n) if hb_ is not None else [0] * len(q)
            tb.append([1 if ty == 'monorail' else 0, int(el), len(q)]); tv.append(np.c_[rel(q), np.round((y - lo) * 50)])
    if tb: out.put('tb', np.array(tb, np.int32).ravel()); out.put('tv', np.concatenate(tv).astype(np.int32).ravel()); out.put('te', np.array(te, np.uint8))
    out.save(f'{OUT}/c/{cx}_{cz}.bin', **meta)
    return cx, cz, nb


def footbridges(hi, R, rel, lo):
    n, dem = D.n, D.dem; fb, fv = [], []
    for k in hi:
        wid, t, _, xz = n.foot[k]; L = D.fL[k]
        if not R.contains(L.interpolate(.5, normalized=True)) or t.get('area') == 'yes': continue
        if STOR and any(g.contains(L.interpolate(.5, normalized=True)) for _, g in D.golv): continue   # landmärket har egna trappor
        if STOR and hogbana.perrongvag(L): continue   # perrongerna och deras trappor byggs i hogbana.py
        st = t.get('highway') == 'steps' or t.get('conveying') not in (None, 'no'); y0 = D.fy.get((k, 0)); y1 = D.fy.get((k, 1))
        if y0 is None: continue
        if abs(y0 - float(dem(*xz[0]))) < .5 and abs(y1 - float(dem(*xz[-1]))) < .5 and not st: continue
        q = np.asarray(L.segmentize(14).coords); wd = num(t.get('width')) or (2.4 if st else 2.6 if k in D.trott else 5.0)
        fb.append([1 if t.get('conveying') not in (None, 'no') else 2 if st else 0, round(min(wd, 9) * 100), len(q)]); fv.append(np.c_[rel(q), np.round((foty(k, q) - lo) * 50)])
    return fb, fv


def brotrottoar(hiw):
    """Trottoarer på vägbroar: kartan har dem ofta som egna gångvägar bredvid körbanan. De ska ligga i höjd med bron, inte sväva över den. Ger gångväg -> vägbitarna den följer."""
    n = D.n; T = {}
    for k in hiw:
        L = D.fL[k]; t = n.foot[k][1]
        if L.length < 5 or 'Promenade' in (t.get('name') or '') or 'Brooklyn Bridge' in (t.get('name') or ''): continue
        tr = 0; I = set(); F = (.12, .35, .5, .65, .88)
        for f in F:
            p = L.interpolate(f, normalized=True); a = L.interpolate(max(0, f - .08), normalized=True); b = L.interpolate(min(1, f + .08), normalized=True); d = np.array([b.x - a.x, b.y - a.y]); d /= max(np.hypot(*d), 1e-6); hit = False
            for i in D.eT.query(p.buffer(24), predicate='intersects'):
                e = n.edges[i]; w = n.ways[e['w']]
                if w['tunnel'] or w['cid'] > 14 or not (w['bridge'] or w['layer'] > 0) or D.eL[i].distance(p) > w['w'] / 2 + 6.5: continue
                s = D.eL[i].project(p); u, v = D.eL[i].interpolate(max(0, s - 3)), D.eL[i].interpolate(s + 3); c = np.array([v.x - u.x, v.y - u.y]); c /= max(np.hypot(*c), 1e-6)
                if abs(float(c @ d)) > .93: hit = True; I.add(int(i))
            tr += hit
        if tr >= 3: T[k] = sorted(I)
    print('trottoarer på broar', len(T), 'av', len(hiw), 'höga gångvägar', flush=True); return T


def foty(k, P):
    """Höjden längs en gångväg i bronätet, i punkterna P."""
    n = D.n; P = np.asarray(P, float)
    if k not in D.trott:
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = d / max(d[-1], 1e-6); return D.fy[(k, 0)] * (1 - s) + D.fy[(k, 1)] * s
    y = []
    for x, z in P:
        p = Point(x, z); i = min(D.trott[k], key=lambda i: D.eL[i].distance(p)); e = n.edges[i]; s = D.eL[i].project(p) / max(D.eL[i].length, 1e-6); y.append(max(n.y[e['a']] * (1 - s) + n.y[e['b']] * s, float(D.dem(x, z)) - .05) + .02)
    return np.array(y)


def foot_heights():
    """Höjder i gångbronätet: bro = 6,3 m över högsta vägen under, trappor binder ihop med marken."""
    n, dem = D.n, D.dem; key = lambda q: (round(q[0], 2), round(q[1], 2)); high = {}; D.fy = {}
    hiw = [k for k, (w, t, _, xz) in enumerate(n.foot) if (t.get('bridge') not in (None, 'no') or (num(t.get('layer'), 0) or 0) > 0) and t.get('indoor') != 'yes' and t.get('highway') != 'steps' and not t.get('conveying')]
    D.trott = brotrottoar(hiw) if STOR else {}; hiw = [k for k in hiw if k not in D.trott]
    for k in D.trott:
        y = foty(k, np.asarray(n.foot[k][3], float)); D.fy[(k, 0)], D.fy[(k, 1)] = float(y[0]), float(y[-1])
        for q, v in zip(n.foot[k][3], y): high[key(q)] = float(v)
    lev = {}
    for k in hiw:
        L = D.fL[k]; m = float(max(dem(*np.asarray(L.coords).T))); 
        for i in D.eT.query(L, predicate='intersects'):
            e = n.edges[i]; p = L.intersection(D.eL[i]).centroid
            if n.ways[e['w']]['tunnel']: continue
            s = D.eL[i].project(p) / e['L']; m = max(m, n.y[e['a']] * (1 - s) + n.y[e['b']] * s)
        lev[k] = m + 6.3
    # sammanhängande broar får samma nivå
    par = {k: k for k in hiw}
    def fd(a):
        while par[a] != a: a = par[a]
        return a
    ends = defaultdict(list)
    for k in hiw:
        for q in n.foot[k][3]: ends[key(q)].append(k)
    for v in ends.values():
        for k in v[1:]: par[fd(k)] = fd(v[0])
    grp = defaultdict(list)
    for k in hiw: grp[fd(k)].append(k)
    for g, ks in grp.items():
        y = max(lev[k] for k in ks) if sum(D.fL[k].length for k in ks) < 900 else None
        for k in ks:
            yy = y if y is not None else lev[k]; D.fy[(k, 0)] = D.fy[(k, 1)] = yy
            for q in n.foot[k][3]: high[key(q)] = yy
    for k, (w, t, _, xz) in enumerate(n.foot):
        if t.get('highway') == 'steps' or t.get('conveying') not in (None, 'no'):
            a, b = high.get(key(xz[0])), high.get(key(xz[-1])); ga, gb = float(dem(*xz[0])) + .15, float(dem(*xz[-1])) + .15
            if a is None and b is None:
                if t.get('incline') == 'up' and D.fL[k].length > 3 and False: b = gb + D.fL[k].length * .5
                else: D.fy[(k, 0)], D.fy[(k, 1)] = ga, gb; continue
            D.fy[(k, 0)] = a if a is not None else ga; D.fy[(k, 1)] = b if b is not None else gb


# byggnadstyper: 0 villa, 1 lägenhetshus, 2 butik/låg handel, 3 stormarknad/lager, 4 kontor, 5 hotell/höghus, 6 parkeringshus, 7 hangar/industri, 8 skola/institution, 9 litet skjul, 10 kyrka, 11 tak/skärmtak
def btype(b, area, lus):
    _, name, sub, cl, h, fl = b[:6]; h = h or 0
    if cl in ('carport', 'roof', 'canopy') : return 11
    if cl in ('garage', 'garages', 'shed') or area < 34: return 9
    if cl in ('parking',): return 6
    if cl in ('hangar', 'warehouse', 'industrial', 'manufacture', 'factory'): return 7
    if cl in ('church', 'chapel', 'temple', 'mosque', 'synagogue', 'cathedral'): return 10
    if cl in ('school', 'university', 'hospital', 'college', 'government', 'civic', 'public', 'fire_station', 'library', 'kindergarten') or sub in ('education', 'medical', 'civic'): return 8
    if cl == 'hotel' and h > 14 or h > 30: return 5
    if cl in ('house', 'detached', 'residential', 'semidetached_house', 'bungalow', 'terrace', 'static_caravan', 'mobile_home'): return 0 if area < 700 else 1
    if cl in ('apartments', 'dormitory'): return 1
    if cl in ('retail', 'supermarket', 'kiosk', 'commercial', 'service'): return 2 if area < 4500 else 3
    if cl == 'office' or h > 13: return 4
    if lus in ('industrial', 'works', 'railway'): return 7 if area > 260 else 2
    if lus in ('retail', 'commercial'): return 2 if area < 4500 else 3
    if lus == 'residential': return 0 if area < 560 else 1
    if area > 4500: return 7 if h < 12 else 3
    return 0 if area < 420 and h < 8.5 else 2 if area < 1400 else 3


FREM = LineString([(2399, -6303.9), (2886, -6046)])
def buildings(out, bg, bi, R, rel, lo, strip, dt):
    bb, bv = [], []
    lus = [(D.lu[k][1], D.lu[k][-1]) for k in D.luT.query(R, predicate='intersects') if D.lu[k][1] in ('residential', 'retail', 'commercial', 'industrial', 'works') and D.lu[k][-1].geom_type.endswith('Polygon')]
    for b, k in zip(bg, bi):
        g = b[10]
        if b[0] in D.hot: continue
        for p in polys(g):
            c = p.centroid
            if not R.contains(c) or p.area < 8: continue
            p = orient(p.simplify(.18 if p.area < 900 else .1), 1.0); a = p.area
            if p.is_empty or not p.is_valid: continue
            lt = next((t for t, q in lus if q.contains(c)), ''); ty = btype(b, a, lt); h = b[4] or 0
            if dt and ty in (0, 1, 3, 9) and p.distance(FREM) < 24: ty = 2; h = max(h, 7.4)   # gågatan Fremont Street: butiker, inte baksidor
            r = rng(b[0]); 
            if not h: h = {0: 4.6, 1: 7.2, 2: 5.6, 3: 8.5, 4: 11, 5: 32, 6: 12, 7: 8, 8: 7, 9: 2.9, 10: 9, 11: 4.2}[ty] * (1 if not b[5] else 1) if not b[5] else b[5] * 3.4 + 1.2
            if ty == 0: h = min(max(h, 3.6), 9.5)
            rs = [np.asarray(q.coords)[:-1] for q in [p.exterior, *p.interiors]]
            bb.append([ty, round(h * 10), round((b[6] or 0) * 10), int(r.integers(256)), len(rs), *[len(q) for q in rs[:5]], *([0] * (5 - min(5, len(rs))))]); bb[-1][4] = min(5, len(rs))
            for q in rs[:5]: bv.append(rel(q))
    if bb: out.put('bb', np.array(bb, np.int32).ravel()); out.put('bv', np.concatenate(bv).astype(np.int16).ravel())


# rekvisita: typ-id måste matcha src/world/props.ts
P_LAMP, P_LAMP2, P_SIGNAL, P_STOP, P_HYDRANT, P_BIN, P_BENCH, P_BUS, P_POLE, P_TOWER, P_UTIL, P_SPEED, P_NAME, P_BOLLARD, P_NEWS, P_BILL, P_PARKED, P_ATM, P_CONE, P_PALMLIGHT, P_METER, P_HYDBOX = range(22)
T_PALM, T_DATE, T_MESQ, T_PINE, T_SHRUB, T_AGAVE, T_JOSH, T_CREO, T_ROCK, T_CACT, T_OLEA = range(11)


def props(out, cx, cz, R, RM, rel, U, LU, W_, med, foot, inf, strip, dt, urban, rnd, ei, P_):
    n, dem = D.n, D.dem; pr, tr = [], []; X0, Z0 = cx * CHUNK, cz * CHUNK
    inR = lambda x, z: X0 <= x < X0 + CHUNK and Z0 <= z < Z0 + CHUNK
    over = unary_union([D.eL[i].buffer(n.ways[n.edges[i]['w']]['w'] / 2 + .9) for i in D.eT.query(R.buffer(30)) if D.elev[i] and not n.ways[n.edges[i]['w']]['tunnel']] or [Polygon()]); shapely.prepare(over)   # under broar växer inget
    solid = unary_union([U, LU, foot.buffer(.6), *[l for l, _ in D.tomt if l.intersects(RM)]]); shapely.prepare(solid); shapely.prepare(foot); shapely.prepare(U)
    hard = unary_union([p for m, p in P_ if m in (WATER, POOL, RUNWAY, BALLAST, flod.KANAL, flod.RANN)]).buffer(.3) if P_ else Polygon(); shapely.prepare(hard)
    def add(t, x, z, a, v=0):
        if inR(x, z): pr.append([t, *rel((x, z)), int(round((a % (2 * math.pi)) / (2 * math.pi) * 65535)), int(v)])
    def tree(t, x, z, s=1.0):
        if inR(x, z) and not over.contains(Point(x, z)) and not any(l.contains(Point(x, z)) for l, _ in D.tomt): tr.append([t, *rel((x, z)), int(round(s * 100)), int(rnd.integers(65536))])
    for l in D.ttrad:
        for t, x, z, s in l:
            if inR(x, z): tr.append([globals()[t], *rel((x, z)), int(round(s * 100)), int(rnd.integers(65536))])
    # --- kartlagda objekt
    lamps = []
    for g in inf:
        if g[-1].geom_type != 'Point': continue
        x, z = g[-1].x, g[-1].y
        if not inR(x, z): continue
        t = {'street_lamp': P_LAMP, 'fire_hydrant': P_HYDRANT, 'waste_basket': P_BIN, 'bench': P_BENCH, 'bus_stop': P_BUS, 'power_tower': P_TOWER, 'power_pole': P_POLE, 'utility_pole': P_POLE, 'bollard': P_BOLLARD, 'atm': P_ATM, 'transformer': P_UTIL}.get(g[1])
        if t is None or U.contains(g[-1]): continue
        a = facing(x, z); add(t, x, z, a)
        if t == P_LAMP: lamps.append((x, z))
    # --- längs vägarna
    for i in ei:
        e = n.edges[i]; w = n.ways[e['w']]; c = w['cid']; L = D.eL[i]
        if w['tunnel'] or e.get('hid') or c > 13 and c != 14: continue
        el = D.elev[i]; hw = w['w'] / 2; sr = strip and w['nm'].endswith('Las Vegas Boulevard South')
        def at(d, off):
            p = L.interpolate(d); q = L.interpolate(min(e['L'], d + .5)); o = L.interpolate(max(0, d - .5)); tx, tz = q.x - o.x, q.y - o.y; l = math.hypot(tx, tz) or 1; tx /= l; tz /= l
            return p.x - tz * off, p.y + tx * off, math.atan2(tx, tz), tx, tz
        r = rng('e', e['a'], e['b'], w['id'])
        # gatlyktor
        sp = {0: 62, 1: 48, 2: 55, 4: 44, 5: 40, 6: 46, 8: 48, 10: 60, 11: 62}.get(c)
        if sp and (urban or c <= 1) and not el:
            d = e['t'][0] + 5 + (r.random() * sp * .4); s = 1; k = 0
            while d < e['L'] - e['t'][1] - 3:
                side = 1 if w['ow'] else (1 if k % 2 == 0 else -1); x, z, a, tx, tz = at(d, side * (hw + (1.0 if c > 1 else 2.2)))
                if all(abs(x - q[0]) + abs(z - q[1]) > 22 for q in lamps) and not U.contains(Point(x, z)) and not foot.contains(Point(x, z)): add(P_LAMP2 if c in (0, 1, 2) else P_LAMP, x, z, math.atan2(-side * -tz, -side * tx), 1 if sr else 0); lamps.append((x, z))
                d += sp / (2 if not w['ow'] and c <= 6 else 1); k += 1
        # trafikljus, stoppskyltar, gatunamn
        for en in (0, 1):
            ct = e['ctl'][en]
            if not ct: continue
            into = en == 1 or not w['ow']
            if not into: continue
            d = e['t'][en]; s = e['L'] - d if en == 1 else d; sgn = 1 if en == 1 else -1
            x, z, a, tx, tz = at(s, sgn * (hw + .9))
            if ct == 1 and c <= 11:
                # stolpe på bortre sidan av korsningen, till höger
                far_ = 2 * d + 1; k = e['b'] if en == 1 else e['a']; cl = [q for q in np.where(n.cl[near_nodes(n.pos[k], 60)] == n.cl[k])[0]]
                nn = near_nodes(n.pos[k], 60); nn = nn[n.cl[nn] == n.cl[k]]; dx, dz = tx * sgn, tz * sgn; far_ = max(((n.pos[q] - n.pos[k]) @ [dx, dz]) for q in nn) + d
                px = n.pos[k][0] + dx * (far_ + .5) + (-dz) * (hw + 1.2) ; pz = n.pos[k][1] + dz * (far_ + .5) + dx * (hw + 1.2)
                add(P_SIGNAL, px, pz, math.atan2(dx, dz), min(255, round(hw * 8)) | n.phase.get((i, en), 0) << 8 | (cluster_id(n.cl[k]) & 0x3FFFF) << 9)
            elif ct == 2 and c <= 13: add(P_STOP, x, z, math.atan2(tx * sgn, tz * sgn))
            if c <= 11 and w['name'] and ct == 2: pass
        # fartskyltar, brandposter, kopplingsskåp, papperskorgar
        if c in (2, 4, 6, 8) and not el and e['L'] > 90 and r.random() < .5: x, z, a, tx, tz = at(e['L'] * .5, hw + .8); add(P_SPEED, x, z, math.atan2(tx, tz), round(w['sp'] / .44704))
        if urban and c in (4, 6, 8, 10, 11) and not el:
            for d in np.arange(20 + r.random() * 60, e['L'] - 20, 110):
                x, z, a, tx, tz = at(d, hw + .7)
                if not solid.contains(Point(x, z)): add(P_HYDRANT, x, z, math.atan2(-tz, tx))
            for d in np.arange(30 + r.random() * 80, e['L'] - 20, 170):
                x, z, a, tx, tz = at(d, hw + 2.6)
                if not solid.contains(Point(x, z)): add(P_UTIL, x, z, a)
        if (sr or dt and c <= 11) and not el:
            for d in np.arange(14 + r.random() * 12, e['L'] - 8, 38):
                x, z, a, tx, tz = at(d, hw + 1.1)
                if not solid.contains(Point(x, z)): add([P_BIN, P_NEWS, P_BENCH, P_BIN][int(r.integers(4))], x, z, math.atan2(tz, -tx))
        # palmer och träd längs gatan
        if urban and not el and c in (4, 6, 8) or sr or dt and c <= 11 and c > 1:
            st = 12 if sr else 17
            for d in np.arange(6 + r.random() * 8, e['L'] - 6, st):
                for side in ((1,) if w['ow'] else (1, -1)):
                    x, z, a, tx, tz = at(d, side * (hw + (1.6 if sr else 3.1) + r.random() * .5)); p = Point(x, z)
                    if solid.contains(p) or r.random() < (.12 if sr else .45): continue
                    tree(T_PALM if sr or r.random() < .55 else [T_DATE, T_MESQ, T_MESQ, T_PINE, T_OLEA][int(r.integers(5))], x, z, .8 + r.random() * .5)
        # parkerade bilar: parkeringsgångar och bostadsgator
        if c == 14 and e['L'] > 9 and not el:
            for d in np.arange(4 + r.random() * 2.7, e['L'] - 4, 2.75):
                for side in (1, -1):
                    if r.random() > (.42 if not strip else .6): continue
                    x, z, a, tx, tz = at(d, side * (hw + 2.65))
                    if inR(x, z) and LU.contains(Point(x, z).buffer(.8)) and not foot.contains(Point(x, z)): add(P_PARKED, x, z, math.atan2(-tz * side, tx * side) + (math.pi if r.random() < .3 else 0), int(r.integers(65536)))
        if c == 11 and not el:
            for d in np.arange(8 + r.random() * 10, e['L'] - 8, 13):
                for side in (1, -1):
                    if r.random() > .22: continue
                    x, z, a, tx, tz = at(d, side * (hw - 1.05)); add(P_PARKED, x, z, math.atan2(tx * side, tz * side), int(r.integers(65536)))
    # refuger: palmer
    for p in polys(med):
        L = p.minimum_rotated_rectangle; co = np.asarray(L.exterior.coords); e0, e1 = co[1] - co[0], co[2] - co[1]; ax = e0 if np.hypot(*e0) > np.hypot(*e1) else e1; ln = np.hypot(*ax); ax = ax / ln
        c = p.centroid
        for d in np.arange(-ln / 2 + 4, ln / 2 - 3, 9.5 if strip else 15):
            l = LineString([(c.x + ax[0] * d - ax[1] * 40, c.y + ax[1] * d + ax[0] * 40), (c.x + ax[0] * d + ax[1] * 40, c.y + ax[1] * d - ax[0] * 40)]).intersection(p)
            for s in ([l] if l.geom_type == 'LineString' else getattr(l, 'geoms', [])):
                if s.length > 1.6: q = s.centroid; tree(T_PALM if strip or rnd.random() < .5 else [T_MESQ, T_AGAVE, T_SHRUB][int(rnd.integers(3))], q.x + rnd.normal() * .2, q.y + rnd.normal() * .2, .85 + rnd.random() * .5); tree(T_SHRUB if rnd.random() < .5 else T_AGAVE, q.x + ax[0] * 3, q.y + ax[1] * 3, .7 + rnd.random() * .5)
    # kartlagda träd
    for k in D.ldT.query(R, predicate='intersects'):
        s, cl, tg, g = D.ld[k]
        if g.geom_type != 'Point' or cl not in ('tree', 'shrub'): continue
        if solid.contains(g): continue
        tg = {q['key']: q['value'] for q in tg or []}; lt = tg.get('leaf_type'); tree(T_SHRUB if cl == 'shrub' else T_PALM if lt == 'palm' or strip or dt and rnd.random() < .7 else T_PINE if lt == 'needleleaved' else [T_PALM, T_MESQ, T_OLEA, T_DATE, T_MESQ][int(rnd.integers(5))], g.x, g.y, .8 + rnd.random() * .5)
    # trädgårdar och ökenväxter på öppen mark
    for m, p in P_:
        den = {GRAVEL: 1 / 95 if urban else 0, DESERT: 1 / 210, GRASS: 1 / 210, GREEN: 0, DIRT: 1 / 700}.get(m, 0)
        k = int(rnd.poisson(p.area * den)) if den else 0
        if not k: continue
        k = min(k, 2600); x0, z0, x1, z1 = p.bounds; K = min(20000, int(k * (x1 - x0) * (z1 - z0) / p.area) + 1); xs = x0 + rnd.random(K) * (x1 - x0); zs = z0 + rnd.random(K) * (z1 - z0)
        ok = shapely.contains_xy(p, xs, zs) & ~shapely.contains_xy(foot.buffer(1.1) if not foot.is_empty else Point(-9e9, 0).buffer(1), xs, zs); sl = dem.slope[np.clip(((zs - dem.z0) / 10).astype(int), 0, dem.nz - 1), np.clip(((xs - dem.x0) / 10).astype(int), 0, dem.nx - 1)]
        for x, z, s_ in zip(xs[ok], zs[ok], sl[ok]):
            q = rnd.random()
            if m == GRAVEL: t = T_SHRUB if q < .34 else T_AGAVE if q < .5 else T_PALM if q < .62 else T_MESQ if q < .76 else T_OLEA if q < .86 else T_PINE if q < .9 else T_DATE if q < .93 else T_CACT if q < .96 else T_ROCK
            elif m == GRASS: t = T_MESQ if q < .3 else T_PINE if q < .5 else T_PALM if q < .68 else T_OLEA if q < .9 else T_SHRUB
            elif m == DIRT: t = T_CREO if q < .7 else T_ROCK
            else: t = (T_ROCK if q < .3 + s_ * .6 else T_CREO if q < .9 else T_SHRUB if q < .955 else T_JOSH if H_(x, z) > 500 and q < .985 else T_CACT)
            tree(t, x, z, .6 + rnd.random() * .8)
    if pr: a = np.array(pr, np.int64); out.put('pp', a.astype(np.int32).ravel())
    if tr: out.put('tr', np.array(tr, np.int32).ravel())


def H_(x, z): return float(D.dem(x, z))
_nt = None
def near_nodes(p, r):
    global _nt
    if _nt is None:
        from scipy.spatial import cKDTree; _nt = cKDTree(D.n.pos)
    return np.array(_nt.query_ball_point(p, r))
_ci = None
def cluster_id(c):
    """Samma numrering som i nav.bin."""
    global _ci
    if _ci is None:
        n = D.n; used = sorted({k for e in n.edges if n.ways[e['w']]['cid'] <= 13 and not n.ways[e['w']]['tunnel'] and not e.get('hid') for k in (e['a'], e['b'])}); _ci = {}
        for k in used: _ci.setdefault(n.cl[k], len(_ci))
    return _ci.get(c, 0)
def facing(x, z):
    i = D.eT.nearest(Point(x, z)); L = D.eL[i]; q = L.interpolate(L.project(Point(x, z))); return math.atan2(q.x - x, q.y - z)


def run(a):
    try: return block(*a)
    except Exception as e:
        import traceback; return (*a, 'FEL ' + traceback.format_exc()[-420:])


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prep': prep()
    elif cmd == 'far': init(); far(D.dem)   # bara fjärrterrängen
    elif cmd in ('chunks', 'hotell'):   # hotell = bara blocken där hotellen står
        t = time.time(); init(); foot_heights(); cluster_id(0); near_nodes((0, 0), 1); print('init', round(time.time() - t), flush=True)
        ix = json.load(open(f'{OUT}/index.json'))
        if cmd == 'chunks' and len(sys.argv) == 6: x0, z0, x1, z1 = [round(float(v) * 1000 / CHUNK) for v in sys.argv[2:6]]
        else: x0, z0, x1, z1 = round(ix['x0'] / CHUNK), round(ix['z0'] / CHUNK), round(ix['x1'] / CHUNK), round(ix['z1'] / CHUNK)
        jobs = [(x, z) for x in range(x0, x1) for z in range(z0, z1)]
        if cmd == 'chunks' and len(sys.argv) == 3: jobs = [tuple(a) for a in json.load(open(sys.argv[2]))]   # lista med block [[x, z], ...]
        if cmd == 'hotell':
            hj = json.load(open(f'{OUT}/hotels.json')); hs = hj['hotels'] + [dict(id=l['id'], pod=l.get('all') or [[[l['x'], l['z']]]], tow=[]) for l in hj['landmarks'] if l.get('k')]; only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None; V = [v for h in hs if not only or h['id'] in only for q in h['pod'] + [t['p'] for t in h['tow']] for v in q]
            jobs = sorted({(math.floor(x / CHUNK), math.floor(z / CHUNK)) for x, z in V})
        jobs.sort(key=lambda a: math.hypot(a[0] + .5, a[1] + .5))
        import multiprocessing as mp; mp.set_start_method('fork'); k = 0; tot = 0; miss = []
        with mp.Pool(int(os.environ.get('NP', 3))) as p:
            for r in p.imap_unordered(run, jobs, chunksize=4):
                k += 1
                if isinstance(r[2], str):
                    miss.append((r[0], r[1]))
                    er = globals().setdefault('_er', set()); m = r[2][-160:]
                    if m not in er: er.add(m); print(r[0], r[1], r[2], flush=True)
                else: tot += r[2]
                if k % 200 == 0: print(k, '/', len(jobs), 'byggnader', tot, round(time.time() - t), 's', flush=True)
        ex = sorted(f[:-4] for f in os.listdir(f'{OUT}/c')); ix['chunks'] = ex; json.dump(ix, open(f'{OUT}/index.json', 'w'), separators=(',', ':')); print('klart', len(ex), 'block', round(time.time() - t), 's', *(['MISSLYCKADES:', len(miss), miss[:20]] if miss else []))
        if miss: sys.exit(1)
