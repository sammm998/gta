"""Gator, trottoarer, vatten, broar, träd och gatumöbler i New York och Los Angeles. Används av build.py när STAD inte är vegas."""
import json, math, os
import numpy as np, shapely
from collections import defaultdict
from shapely import STRtree, LineString, Point, Polygon, box, unary_union
from config import *
import stadshus
from stadshus import omrade, GAMMAL

NYC = STAD == 'nyc'
TROTT = 5.2 if NYC else 3.7
HAV = dict(nyc=-.6, la=-.4).get(STAD, 0)      # vattenytans höjd
LAND = 1.25                                    # lägsta marken på land
GRASS, GRAVEL, DESERT, PATH, DIRT, LOT = 4, 5, 6, 14, 16, 1
_H = None



def _bygg():
    """Modulen build, även när den körs som huvudprogram (en andra kopia skulle sakna kartan i minnet)."""
    import sys
    m = sys.modules.get('__main__')
    return m if hasattr(m, 'near_nodes') else sys.modules.get('build') or __import__('build')


def husrader(c, wkb_xz):
    """Hus och husdelar. Rad: id, namn, slag, klass, höjd, våningar, lägsta höjd, takform, har delar, källa, form, färg, material, moderhus (delar), takhöjd, (moderhusets höjd, yta), takfärg."""
    global _H
    if _H is not None: return _H
    B = c.execute(f"SELECT id,name,subtype,class,height,num_floors,min_height,roof_shape,has_parts,src,wkb,facade_color,facade_material,roof_height,roof_color,roof_direction FROM '{RAW}/ov_building.parquet'").fetchall()
    P = c.execute(f"SELECT id,building_id,height,num_floors,min_height,roof_shape,wkb,facade_color,facade_material,roof_height,roof_color,roof_direction FROM '{RAW}/ov_building_part.parquet'").fetchall()
    form = lambda t, d: f'{t}@{d:.0f}' if t == 'skillion' and d is not None else t   # sneda tak: åt vilket väderstreck de lutar
    M = {}; bl = []
    for b in B:
        g = wkb_xz(b[10])
        if NYC and b[3] == 'train_station' and g.area > 700 and (not b[4] and not b[5] or '–' in (b[1] or '')): continue   # tunnelbanans stationer och Grand Centrals spår ligger under gatan
        M[b[0]] = (b, g)
    dl = defaultdict(list)
    for p in P:
        if p[1] not in M: continue
        g = wkb_xz(p[6]); g = g if g.is_valid else g.buffer(0)
        if not g.is_empty and g.geom_type.endswith('Polygon'): dl[p[1]].append((p, g))
    ers = 0
    for k, (b, g) in M.items():
        g = g if g.is_valid else g.buffer(0); hel = False
        if k in dl:
            D = [(p, q) for p, q in dl[k] if (p[2] or p[3])]; yta = unary_union([q for _, q in D]).intersection(g).area / max(g.area, 1) if D else 0; top = max([p[2] or p[3] * 3.6 for p, _ in D] or [0]); hel = yta > .55 and top > .55 * (b[4] or 0)
            if hel:
                ers += 1; H = max(top, b[4] or 0)
                for p, q in D: bl.append((p[0], b[1], b[2], b[3], p[2] or p[3] * 3.6, p[3], p[4], form(p[5], p[11]), False, 'del', q, p[7] or b[11], p[8] or b[12], k, p[9], (H, g.area), p[10] or b[14]))
        bl.append((b[0], b[1], b[2], b[3], b[4], b[5], b[6], form(b[7], b[15]), hel, b[9], g, b[11], b[12], None, b[13], None, b[14]))
    stod(bl); print('hus', len(bl), 'ritas av sina delar', ers, flush=True); _H = bl; return bl


def stod(bl):
    """Husdelar som börjar högt upp: sänks ner till det som står under, eller får pelare (sista fältet = 1) om det är öppet under i verkligheten."""
    T = STRtree([b[10] for b in bl]); a_ = b_ = 0
    for i, b in enumerate(bl):
        mh = b[6] or 0
        if not b[13] or mh < 2.6 or b[10].area < 25: continue
        A = b[10].area; N = [bl[k] for k in T.query(b[10]) if k != i and not bl[k][8] and (bl[k][6] or 0) < mh - .4]; und = [(o[4] or 0, o[10].intersection(b[10])) for o in N if o[10].is_valid]; und = [(h, g) for h, g in und if g.area > .02 * A]
        fri = A - (unary_union([g for h, g in und if h >= mh - 1.6]).area if und else 0)
        if fri < .35 * A and fri < 400: continue
        ny = mh
        for h in sorted({h for h, _ in und if h < mh - 1.6}, reverse=True):
            if unary_union([g for q, g in und if q >= h]).area > .6 * A: ny = h; break
        else: ny = 0
        if ny == 0 and mh <= 16 or b[1] == 'Citigroup Center': b_ += 1; bl[i] = (*b, 1); continue
        if mh - ny > .5: a_ += 1; bl[i] = (*b[:6], ny if ny > 2 else None, *b[7:])
    print('sänkta delar', a_, 'på pelare', b_, flush=True)


# ------------------------------------------------------------------ bredder och broar
BROAR = {   # namn: (körbanans höjd mitt på, lutning på ramperna)
    'nyc': {'Brooklyn Bridge': (41, .045), 'Manhattan Bridge': (41, .045), 'Williamsburg Bridge': (41, .042), 'Ed Koch Queensboro Bridge': (40, .042), 'George Washington Bridge': (64, .03), 'Robert F. Kennedy Bridge': (43, .04), 'Kosciuszko Bridge': (29, .035), 'Pulaski Bridge': (13, .035)},
    'la': {'East 4th Street': (12, .04), 'East 1st Street': (12, .04)},
}.get(STAD, {})


def bredder(n, dem):
    """Körbanans bredd mäts mellan husen på båda sidor av gatan, och delas i körfält och parkering som i verkligheten."""
    import duckdb
    wkb_xz = _bygg().wkb_xz
    bl = husrader(duckdb.connect(), wkb_xz); G = [b[10] for b in bl if not (b[6] or 0) > 2.5 and b[3] not in ('roof', 'canopy', 'carport', 'shed', 'garage')]; T = STRtree(G)
    W_ = [w for w in n.ways if 4 <= w['cid'] <= 11 and not w['bridge'] and not w['tunnel']]
    P0, P1, own, sd, OR = [], [], [], [], []
    for i, w in enumerate(W_):
        q = w['xz']; d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; L = d[-1]
        if L < 6: continue
        for t in np.linspace(.1, .9, int(min(9, max(3, L / 22)))) * L:
            k = min(len(q) - 2, max(0, np.searchsorted(d, t) - 1)); e = q[k + 1] - q[k]; l = np.hypot(*e) or 1; e = e / l; p = q[k] + e * (t - d[k]); nn = np.array([-e[1], e[0]])
            for s in (1, -1): P0.append(p); P1.append(p + nn * s * 30); own.append(i); sd.append(s); OR.append(p)
    P0, P1, own, sd = np.array(P0), np.array(P1), np.array(own), np.array(sd); S = shapely.linestrings(np.stack([P0, P1], 1)); O = shapely.points(P0)
    dist = np.full(len(S), 99.)
    for a in range(0, len(S), 60000):
        si, ti = T.query(S[a:a + 60000], predicate='intersects'); si = si + a; I = shapely.intersection(S[si], np.array(G, object)[ti]); np.minimum.at(dist, si, shapely.distance(O[si], I))
    # en annan gata mellan mig och husen: då är det en delad gata, den sidan räknas inte
    RL = [LineString(w['xz']) for w in n.ways if w['cid'] <= 11 and not w['tunnel']]; RI = {id(w): i for i, w in enumerate([w for w in n.ways if w['cid'] <= 11 and not w['tunnel']])}; RT = STRtree(RL); far = np.full(len(S), 99.)
    for a in range(0, len(S), 60000):
        si, ti = RT.query(S[a:a + 60000], predicate='intersects'); si = si + a; ok = ti != np.array([RI[id(W_[own[k]])] for k in si]); si, ti = si[ok], ti[ok]; dd = shapely.distance(O[si], shapely.intersection(S[si], np.array(RL, object)[ti])); g = dd > 1.5; np.minimum.at(far, si[g], dd[g])
    by = defaultdict(lambda: ([], [], 0))
    for i, s, d, f in zip(own, sd, dist, far): by[i][0 if s > 0 else 1].append(99. if f < d else d)
    st = defaultdict(int)
    for i, w in enumerate(W_):
        a, b = by[i][0], by[i][1]; m = lambda q: float(np.percentile([x for x in q if x < 40], 30)) if sum(x < 40 for x in q) >= max(1, len(q) * .4) else None
        dl, dr = (m(a), m(b)) if a else (None, None); row = 2 * min(dl, dr) if dl and dr else None; ow = w['ow']; c = w['cid']; f, k = w['f'], w['b']
        if NYC:
            P_ = 2.45; LW = 3.15
            if row and row < 58: w_ = np.clip(row * .56, 6.4, 10.4) if row < 20.5 else np.clip(row * .55, 10.4, 14.5) if row < 27 else np.clip(row * .62, 14.5, 24.5) if ow or row < 38 else np.clip(row * .6, 18, 30)
            else: w_ = (f + k + w['ctr']) * LW + (P_ * 2 if ow or c >= 6 else P_ * 2) if c < 10 else 10.2
            if row: w_ = min(w_, row - 2 * 2.3)
            w_ = max(5.4, w_)
            if ow:
                park = 2 if w_ > 8.2 else 1 if w_ > 5.6 else 0; f = max(1, min(5, int((w_ - park * P_) / 3.0))); f = 1 if c >= 10 and w_ < 11.5 else f; lw = min(3.6, (w_ - park * P_) / f); rest = w_ - f * lw; sr = rest / 2 if park != 1 else rest - .2; sl = rest - sr
                w.update(f=f, b=0, ctr=0, lw=lw, sr=sr, sl=sl, w=w_)
            else:
                half = w_ / 2; park = P_ if half > 5.4 else .3; f = max(1, min(4, int((half - park) / 2.95))); f = 1 if c >= 10 else f; lw = min(3.6, (half - park) / f); w.update(f=f, b=f, ctr=0, lw=lw, sr=half - f * lw, sl=half - f * lw, w=w_)
        else:
            P_ = 2.4 if c >= 4 else .6
            if c >= 10: w_ = 10.9; f = k = 1
            else: w_ = (f + k + w['ctr']) * 3.3 + 2 * P_
            if row: w_ = max(6.2, min(w_, row - 2 * 2.4))
            tot = f + k + w['ctr']; lw = min(3.45, (w_ - (1.2 if tot > 2 else .6)) / tot); w.update(f=f, b=k, lw=lw, w=w_, sr=(w_ - tot * lw) / 2, sl=(w_ - tot * lw) / 2)
        w['park'] = min(w['sr'], w['sl']) > 1.9; w['row'] = row or 0; st[round(w['w'])] += 1
    print('bredder', dict(sorted(st.items())), flush=True)
    # höga broar: nya punkter var 60:e meter så att körbanan kan välva sig
    for w in n.ways:
        if w['bridge'] and w['cid'] <= 11 and any(w['nm'].startswith(k) for k in BROAR):
            q, p = w['xz'], w['p']; Q, P = [q[0]], [p[0]]
            for i in range(1, len(q)):
                m = max(1, math.ceil(math.hypot(*(q[i] - q[i - 1])) / 60))
                for k in range(1, m + 1): Q.append(q[i - 1] + (q[i] - q[i - 1]) * k / m); P.append(p[i - 1] + (p[i] - p[i - 1]) * k / m)
            w['xz'], w['p'] = np.array(Q), np.array(P); w['del'] = True
    n.bro = bro


def valv(t, H, g, y0, y1, s0, s1): return -3.5 * math.log(math.exp(-H / 3.5) + math.exp(-(y0 + g * (t - s0)) / 3.5) + math.exp(-(y1 + g * (s1 - t)) / 3.5))


def dika(n, dem):
    """Motorvägar i dike: höjdkartan är utsmetad och diket för grunt, så gatorna som går över lyftes till puckelbroar. Här grävs diket så djupt att gatan kan gå plant."""
    from shapely import STRtree, LineString
    W = n.ways; lines = [LineString(e['q']) for e in n.edges]; ner = [i for i, e in enumerate(n.edges) if W[e['w']]['cid'] <= 3 and not W[e['w']]['tunnel'] and not W[e['w']]['bridge'] and W[e['w']]['layer'] <= 0]
    T = STRtree([lines[i] for i in ner]); C = np.zeros_like(dem.g); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); N_ = 0; K = []
    bro_ = lambda i: (W[n.edges[i]['w']]['bridge'] or W[n.edges[i]['w']]['layer'] > 0) and not W[n.edges[i]['w']]['tunnel'] and 4 <= W[n.edges[i]['w']]['cid'] <= 13
    def langd(i):
        """Hela brons längd: en kort bro ligger i gatans höjd, en lång är en viadukt som ska upp i luften."""
        sedd = {i}; ko = [i]; L = 0.
        while ko and L < 400:
            q = ko.pop(); L += n.edges[q]['L']
            for k in (n.edges[q]['a'], n.edges[q]['b']):
                for o, _ in n.adj[k]:
                    if o not in sedd and bro_(o): sedd.add(o); ko.append(o)
        return L
    for i, e in enumerate(n.edges):
        if not bro_(i): continue
        for j in T.query(lines[i], predicate='intersects'):
            f = n.edges[ner[j]]; v = W[f['w']]
            if {e['a'], e['b']} & {f['a'], f['b']}: continue
            p = np.array(lines[i].intersection(lines[ner[j]]).centroid.coords[0]); d = lines[i].project(Point(*p)); a, b = (np.array(lines[i].interpolate(min(max(d + o, 0), lines[i].length)).coords[0]) for o in (-3, 3)); u = (b - a) / (np.hypot(*(b - a)) or 1)
            H = min(max(float(dem(*(p + u * sg * (v['w'] / 2 + o)))) for o in (10, 18, 26, 36, 46)) for sg in (-1, 1)); drop = H - float(dem(*p)); djup = 5.5 - drop
            if drop < -1.5 or drop < 1.0 and langd(i) > 130: continue
            djup = min(djup, 6.5, float(dem(*p)) - HAV - .6)
            if djup < .25: continue
            K.append((p, v['w'] / 2, djup, ner[j], i, H)); N_ += 1
    for p, hw, djup, j, _, _ in K:
        R = 160; i0, i1 = (int((p[0] + o - dem.x0) // dem.STEP) for o in (-R, R)); k0, k1 = (int((p[1] + o - dem.z0) // dem.STEP) for o in (-R, R)); i0, k0 = max(i0, 0), max(k0, 0); i1, k1 = min(i1, dem.nx - 1), min(k1, dem.nz - 1)
        if i1 <= i0 or k1 <= k0: continue
        X, Z = np.meshgrid(dem.x0 + np.arange(i0, i1 + 1) * dem.STEP, dem.z0 + np.arange(k0, k1 + 1) * dem.STEP); u = LineString(n.edges[j]['q']); near = shapely.union_all([lines[ner[q]] for q in T.query(Point(*p).buffer(R), predicate='intersects')] + [u])
        t = shapely.distance(near, shapely.points(X, Z)); r = np.hypot(X - p[0], Z - p[1]); np.maximum(C[k0:k1 + 1, i0:i1 + 1], djup * (1 - ss(22, R - 10, r)) * (1 - ss(hw + 1, hw + 13, t)), out=C[k0:k1 + 1, i0:i1 + 1])
    y0 = dem(n.pos[:, 0], n.pos[:, 1]).astype(float); dem.g -= C.astype(np.float32); n.y = dem(n.pos[:, 0], n.pos[:, 1]).astype(float)
    # stadens gator behåller sin höjd: broarna över diket, gatorna längs kanten och korsningarna där påfarterna börjar
    n.niva = {}
    for k in np.nonzero(y0 - n.y > .12)[0]:
        if any(W[n.edges[o]['w']]['cid'] >= 4 and not W[n.edges[o]['w']]['tunnel'] for o, _ in n.adj[k]): n.niva[int(k)] = float(y0[k])
    for p, hw, djup, j, i, H in K:
        for k in (n.edges[i]['a'], n.edges[i]['b']):
            if np.hypot(*(n.pos[k] - p)) < hw + 14 and H > n.niva.get(k, n.y[k]) + .1: n.niva[k] = H
    print('diken', N_, 'grävda, djupast', round(float(C.max()), 1), flush=True)


def brohojd(n, x, z):
    """Körbanans höjd på en av de stora broarna vid (x, z), None om punkten inte ligger på någon."""
    for h in n.hogbro.values():
        dx, dz = x - h['c'][0], z - h['c'][1]; s, t = dx * h['u'][0] + dz * h['u'][1], dz * h['u'][0] - dx * h['u'][1]
        if h['s0'] < s < h['s1'] and abs(t) < 24: return valv(s, h['H'], h['g'], h['y0'], h['y1'], h['s0'], h['s1'])
    return None


def bro(n):
    """Sätter höjden på de stora broarna: ramper upp från land, jämn böj högst mitt över vattnet."""
    n.hogbro = {}
    for nm, (H, g) in BROAR.items():
        E = [e for e in n.edges if n.ways[e['w']]['bridge'] and n.ways[e['w']]['cid'] <= 11 and n.ways[e['w']]['nm'].startswith(nm)]
        if not E: print('bro saknas:', nm); continue
        K = sorted({k for e in E for k in (e['a'], e['b'])}); P = n.pos[K]; c = P.mean(0); u = np.linalg.svd(P - c)[2][0]; s = (P - c) @ u; s0, s1 = s.min(), s.max(); a = np.argsort(s); y0 = float(np.median(n.y[np.array(K)[a[:2]]])); y1 = float(np.median(n.y[np.array(K)[a[-2:]]]))
        f = lambda t: valv(t, H, g, y0, y1, s0, s1)
        for k, t in zip(K, s): n.y[k] = max(n.y[k], f(t))
        n.hogbro[nm] = dict(g=g, c=c.tolist(), u=u.tolist(), s0=float(s0), s1=float(s1), y0=y0, y1=y1, H=H, topp=float(max(n.y[K]))); print('bro', nm, round(s1 - s0), 'm, högst', round(max(n.y[K]), 1), flush=True)


def _rita(dem, g, v, A):
    """Fyller ytan g i dem:s 10 m-nät med värdet v."""
    for p in ([g] if g.geom_type == 'Polygon' else getattr(g, 'geoms', [])):
        if p.geom_type != 'Polygon': continue
        x0, z0, x1, z1 = p.bounds; i0, i1 = max(0, int((x0 - dem.x0) / 10)), min(dem.nx - 1, int((x1 - dem.x0) / 10) + 1); j0, j1 = max(0, int((z0 - dem.z0) / 10)), min(dem.nz - 1, int((z1 - dem.z0) / 10) + 1)
        if i1 <= i0 or j1 <= j0: continue
        shapely.prepare(p); X, Z = np.meshgrid(dem.x0 + np.arange(i0, i1 + 1) * 10., dem.z0 + np.arange(j0, j1 + 1) * 10.); A[j0:j1 + 1, i0:i1 + 1][shapely.contains_xy(p, X, Z)] = v


def vatten(dem, wa, ld):
    """Havet och floderna ligger på samma höjd överallt. Marken intill hålls minst LAND meter hög, så att kajen står rakt upp ur vattnet."""
    A = np.zeros(dem.g.shape, np.uint8)
    for s, cl, nm, g in wa:
        if g.geom_type.endswith('Polygon') and s in ('ocean', 'river', 'physical', 'water', 'stream', 'canal') and cl not in ('swimming_pool', 'fountain') and g.area > 4000:
            c = g.representative_point()
            if float(dem(c.x, c.y)) < 3.4: _rita(dem, g, 1, A)
    dem.vat = A.astype(bool); print('vatten', round(dem.vat.mean() * 100, 1), '% av kartan', flush=True)
    dem.g = np.where(dem.vat, LAND, np.maximum(dem.g, LAND)).astype(np.float32); dem.g[dem.vat & (dem.g < LAND + .01)] = LAND


def dack(n, dem):
    """Gångvägar som går ut över vattnet utan att kartan har någon pir där: de får ett fast däck. Annars går folk på havsbottnen."""
    import duckdb; from scipy.ndimage import binary_erosion
    W2 = lambda w: shapely.transform(shapely.from_wkb(w), lambda a: np.stack(ll2xz(a[:, 0], a[:, 1]), 1)); P = [W2(w) for w, in duckdb.connect().execute(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class='pier'").fetchall()]
    T = STRtree([g.buffer(1 if g.geom_type.endswith('Polygon') else 4) for g in P]); V = binary_erosion(dem.vat); o = []
    for t in n.foot:
        if t[1].get('bridge') not in (None, 'no', '') or len(t[3]) < 2: continue
        L = LineString(t[3]); s = np.arange(0, L.length + 3.9, 4.); q = shapely.get_coordinates(shapely.line_interpolate_point(L, np.minimum(s, L.length))); j = ((q[:, 0] - dem.x0) / 10).astype(int); i = ((q[:, 1] - dem.z0) / 10).astype(int); ok = (i >= 0) & (j >= 0) & (i < V.shape[0]) & (j < V.shape[1]); ok[ok] = V[i[ok], j[ok]]
        if ok.any(): ok[ok] = [not len(T.query(Point(p), predicate='intersects')) for p in q[ok]]
        if ok.sum() > 1: k = s[ok]; o.append(shapely.ops.substring(L, max(0, k.min() - 14), min(L.length, k.max() + 14)).buffer(2.6))
    U = unary_union(o) if o else Polygon(); n.dack = [g for g in getattr(U, 'geoms', [U]) if not g.is_empty]; print('däck över vatten', len(n.dack), 'st', round(U.area), 'm2', flush=True)


# ------------------------------------------------------------------ mark
D = None
def init(d):
    global D
    D = d; import duckdb
    # stränder och pirer ur kartan: pirerna blir fast mark i vattnet, stranden sand
    W2 = lambda w: shapely.transform(shapely.from_wkb(w), lambda a: np.stack(ll2xz(a[:, 0], a[:, 1]), 1)); C_ = duckdb.connect()
    D.sand = [g.buffer(0) for g in (W2(w) for w, in C_.execute(f"SELECT wkb FROM '{RAW}/ov_land.parquet' WHERE class IN ('beach', 'sand', 'dune')").fetchall()) if g.geom_type.endswith('Polygon')]
    D.pir = [g.buffer(0) for g in (W2(w) for w, in C_.execute(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class IN ('pier', 'heliport')").fetchall()) if g.geom_type.endswith('Polygon') and g.area > 250] + list(getattr(D.n, 'dack', []))
    cluster_id = _bygg().cluster_id
    p = f'{RAW}/lotter.parquet'; D.lott = None
    if os.path.exists(p):
        from scipy.spatial import cKDTree
        R_ = duckdb.connect().execute(f"SELECT lon, lat, ar, kl, yta FROM '{p}'").fetchall(); xy = np.array([ll2xz(r[0], r[1]) for r in R_]); T = cKDTree(xy)
        def lott(x, z, b):
            g = b[10]; d, k = T.query((x, z), k=6)
            for dd, i in zip(d, k):
                if dd < 6 or dd < 60 and g.contains(Point(xy[i])): return R_[i][2] or 0, R_[i][3] or ''
            return (R_[k[0]][2] or 0, R_[k[0]][3] or '') if d[0] < 14 else (0, '')
        D.lott = lott
    D.bost = [(x[1], x[-1]) for x in D.lu if x[1] == 'residential' and x[-1].geom_type.endswith('Polygon')]


BETONG = [(-1310, -800)]   # kajer som är gjutna ända ut fast kartan säger park: Pier 86 vid Intrepid


def mark(R, X0, Z0, foot, bg):
    """Marken som blir över: gårdar av betong mitt i stan, trädgårdar i villakvarteren, torrt gräs och buskar i bergen."""
    om = omrade(X0 + 250, Z0 + 250); L = []
    if foot.is_empty: return [(GRASS if NYC else DESERT, R)]
    if NYC:
        if om in ('fidi', 'tribeca', 'soho', 'flatiron', 'chelsea', 'garment', 'hudson', 'midtown', 'dtbk', 'lic'): return [(PATH, R)]
        # butikshus och marken under högbanan: gjuten betong ända fram, ingen gräsmatta
        bu = [b[10].buffer(9) for b in bg if b[10].area > 60 and not b[8] and b[10].is_valid and butik(b[10].centroid, b[10])]; import hogbana
        if hogbana.H and 'TT' in hogbana.H: bu += [hogbana.H['TL'][i].intersection(R.buffer(20)).buffer(11) for i in hogbana.H['TT'].query(R.buffer(12), predicate='intersects')]
        if bu: L.append((PATH, unary_union(bu).intersection(R)))
        L.append((GRASS, foot.buffer(16).intersection(R))); L.append((PATH, foot.buffer(34).intersection(R))); L.append((DIRT if om in ('nj', 'bronx', 'wburg') else GRASS, R)); return L
    hus = [b[10] for b in bg if not butik(b[10].centroid, b[10]) and (b[3] in ('house', 'detached', 'residential', 'bungalow', 'apartments') or not b[3] and b[10].area < 420)]; hem = unary_union([g for g in hus if g.is_valid]) if hus else Polygon()
    brant = unary_union([shapely.box(X0 + i * 25 - .01, Z0 + j * 25 - .01, X0 + i * 25 + 25.01, Z0 + j * 25 + 25.01) for i in range(20) for j in range(20) if stadshus.brant(D.dem, X0 + i * 25 + 12, Z0 + j * 25 + 12) > .12]) if om in ('', 'silver', 'weho', 'hollywood', 'samo', 'hills') else Polygon()   # bergssidor: liten gräsmatta vid huset, annars buskar och träd
    if not brant.is_empty: L.append((GRASS, hem.buffer(3.5).intersection(R))) if not hem.is_empty else None; L.append((DESERT, brant.intersection(R)))
    if not hem.is_empty: L.append((GRASS, hem.buffer(13 if om != 'hills' else 7).intersection(R)))
    if om == 'hills': L.append((DESERT, R)); return L
    L.append((PATH, foot.buffer(20).intersection(R))); L.append((GRAVEL if om in ('vernon', 'arts', 'lax') else GRASS, R)); return L


AVENY = (4, 6, 8)
def butik(c, p=None):
    """Har huset butik i gatuplan? Ja längs avenyer och i de täta delarna av stan. p = husets form: stora hus har sin mitt långt från gatan."""
    om = omrade(c.x, c.y); n = D.n
    if p is not None and p.area > 900 and NYC:
        av = any(n.ways[n.edges[i]['w']]['cid'] in AVENY and not D.elev[i] and D.eL[i].distance(p) < n.ways[n.edges[i]['w']]['w'] / 2 + 13 for i in D.eT.query(p.buffer(26)))
        if av and om in ('soho', 'tribeca', 'midtown', 'garment', 'flatiron', 'fidi', 'hells', 'chelsea', 'gramercy', 'ues', 'uws', 'village', 'les', 'harlem', 'dtbk'): return True
    cl = sorted(((D.eL[i].distance(c), n.ways[n.edges[i]['w']]['cid']) for i in D.eT.query(c.buffer(55)) if n.ways[n.edges[i]['w']]['cid'] <= 11 and not D.elev[i]), key=lambda q: q[0])[:4]
    if not cl: return False
    av = any(q[1] in AVENY and q[0] < cl[0][0] + 14 for q in cl); h = hash((round(c.x), round(c.y))) % 100
    if NYC: return av and h < 88 or om in ('soho', 'tribeca', 'midtown', 'garment', 'flatiron', 'fidi') and h < 74 or om in ('les', 'village', 'chelsea', 'hells') and h < 46
    return av and h < 80 or om in ('historic', 'hollywood') and h < 60


# ------------------------------------------------------------------ gatumöbler, träd, parkerade bilar
EXTRATRAD = json.load(open(f'{ROOT}/tools/map/extratrad.json')).get(STAD, []) if os.path.exists(f'{ROOT}/tools/map/extratrad.json') else []
def props(out, cx, cz, R, RM, rel, U, LU, W_, med, foot, inf, strip, dt, urban, rnd, ei, P_):
    B_ = _bygg()
    rng, facing, near_nodes, cluster_id, P_LAMP, P_LAMP2, P_SIGNAL, P_STOP, P_HYDRANT, P_BIN, P_BENCH, P_BUS, P_POLE, P_TOWER, P_UTIL, P_SPEED, P_BOLLARD, P_NEWS, P_PARKED, P_ATM, T_PALM, T_DATE, T_MESQ, T_PINE, T_SHRUB, T_AGAVE, T_CREO, T_ROCK, T_OLEA, WATER, POOL, RUNWAY, BALLAST = (getattr(B_, k) for k in ['rng', 'facing', 'near_nodes', 'cluster_id', 'P_LAMP', 'P_LAMP2', 'P_SIGNAL', 'P_STOP', 'P_HYDRANT', 'P_BIN', 'P_BENCH', 'P_BUS', 'P_POLE', 'P_TOWER', 'P_UTIL', 'P_SPEED', 'P_BOLLARD', 'P_NEWS', 'P_PARKED', 'P_ATM', 'T_PALM', 'T_DATE', 'T_MESQ', 'T_PINE', 'T_SHRUB', 'T_AGAVE', 'T_CREO', 'T_ROCK', 'T_OLEA', 'WATER', 'POOL', 'RUNWAY', 'BALLAST'])
    P_SOPOR, P_VAGN, P_BREV, P_CYKEL, P_GRIND, P_BORD = 22, 23, 24, 25, 26, 27; T_PLAT, T_LOCUST, T_EK, T_HOG, T_JAC, T_FIK = 11, 12, 13, 14, 15, 16
    n, dem = D.n, D.dem; pr, tr = [], []; X0, Z0 = cx * CHUNK, cz * CHUNK; om = omrade(X0 + 250, Z0 + 250)
    inR = lambda x, z: X0 <= x < X0 + CHUNK and Z0 <= z < Z0 + CHUNK
    import hogbana
    over = unary_union([D.eL[i].buffer(n.ways[n.edges[i]['w']]['w'] / 2 + .9) for i in D.eT.query(R.buffer(30)) if D.elev[i] and not n.ways[n.edges[i]['w']]['tunnel']] + hogbana.skugga(R) or [Polygon()]); shapely.prepare(over)   # inga träd under broar och högbanor
    solid = unary_union([U, LU, foot.buffer(.7)]); shapely.prepare(solid); shapely.prepare(foot); shapely.prepare(U)
    vat = unary_union([p for m, p in P_ if m in (WATER, POOL, RUNWAY, BALLAST, 24, 25)] or [Polygon()]).buffer(.6); shapely.prepare(vat)
    def add(t, x, z, a, v=0):
        if inR(x, z) and not vat.contains(Point(x, z)): pr.append([t, *rel((x, z)), int(round((a % (2 * math.pi)) / (2 * math.pi) * 65535)), int(v)])
    T_ = set()
    def tree(t, x, z, s=1.0):
        k = (round(x / 3.2), round(z / 3.2))
        if inR(x, z) and k not in T_ and not over.contains(Point(x, z)) and not vat.contains(Point(x, z)) and not any(l.contains(Point(x, z)) for l, _ in D.tomt): T_.add(k); tr.append([t, *rel((x, z)), int(round(s * 100)), int(rnd.integers(65536))])
    TS = dict(T_PLAT=T_PLAT, T_LOCUST=T_LOCUST, T_EK=T_EK, T_HOG=T_HOG, T_JAC=T_JAC, T_FIK=T_FIK)
    for t, x, z, s in EXTRATRAD:   # planteringar som kartan saknar (tools/map/extratrad.json, skrivs av trad_runt.py)
        if inR(x, z): tr.append([TS[t] if t in TS else getattr(B_, t), *rel((x, z)), int(round(s * 100)), int(rnd.integers(65536))])
    for l in D.ttrad:   # trädgårdarna vid husen som är till salu
        for t, x, z, s in l:
            if inR(x, z): tr.append([TS[t] if t in TS else getattr(B_, t), *rel((x, z)), int(round(s * 100)), int(rnd.integers(65536))])
    lamps, hyd = [], []
    for g in inf:
        if g[-1].geom_type != 'Point': continue
        x, z = g[-1].x, g[-1].y
        if not inR(x, z): continue
        if g[1] == 'subway_station': continue
        t = {'street_lamp': P_LAMP, 'fire_hydrant': P_HYDRANT, 'waste_basket': P_BIN, 'bench': P_BENCH, 'bus_stop': P_BUS, 'power_tower': P_TOWER, 'power_pole': P_POLE, 'utility_pole': P_POLE, 'bollard': P_BOLLARD, 'transformer': P_UTIL, 'post_box': P_BREV, 'bicycle_parking': P_CYKEL, 'bicycle_rental': P_CYKEL}.get(g[1])
        if t is None or U.contains(g[-1]) or foot.contains(g[-1]): continue
        add(t, x, z, facing(x, z)); (lamps if t == P_LAMP else hyd if t == P_HYDRANT else []).append((x, z))
    # nedgångar till tunnelbanan: trappor på trottoaren vid hörnen närmast stationen
    if NYC:
        ups = [D.rL[k] for k in D.rT.query(R.buffer(60)) if n.rail[k][1].get('railway') in ('subway', 'rail') and n.rail[k][1].get('bridge') not in (None, 'no')]
        for g in inf:
            if g[1] != 'subway_station' or g[-1].geom_type != 'Point' or any(l.distance(g[-1]) < 35 for l in ups): continue
            ned = []; near = sorted((D.eL[i].distance(g[-1]), i) for i in D.eT.query(g[-1].buffer(110)) if 4 <= n.ways[n.edges[i]['w']]['cid'] <= 11 and not D.elev[i] and not n.ways[n.edges[i]['w']]['tunnel'])
            for dd, i in near:
                e = n.edges[i]; L = D.eL[i]; hw = n.ways[e['w']]['w'] / 2
                for en in (0, 1):
                    if e['L'] < 34 or len(ned) >= 4: continue
                    d = e['t'][en] + 11; p = L.interpolate(d if en == 0 else e['L'] - d); q = L.interpolate(min(e['L'], (d if en == 0 else e['L'] - d) + 1)); tx, tz = q.x - p.x, q.y - p.y; l = math.hypot(tx, tz)
                    if l < .1: continue
                    tx /= l; tz /= l
                    for side in (1, -1):
                        x, z = p.x - tz * side * (hw + 1.75), p.y + tx * side * (hw + 1.75)
                        if len(ned) < 4 and all(math.hypot(x - a, z - b) > 14 for a, b in ned) and not solid.intersects(LineString([(x - tx * 2.4, z - tz * 2.4), (x + tx * 2.4, z + tz * 2.4)]).buffer(1.2)):
                            ned.append((x, z)); sg = -1 if en == 0 else 1; add(P_GRIND, x, z, math.atan2(tx * sg, tz * sg)); lamps.append((x, z)); hyd.append((x, z))
    kart = [(D.ld[k][-1].x, D.ld[k][-1].y, D.ld[k]) for k in D.ldT.query(R, predicate='intersects') if D.ld[k][-1].geom_type == 'Point' and D.ld[k][1] in ('tree', 'shrub')]
    for x, z, l in kart:
        if solid.contains(Point(x, z)): continue
        tg = {q['key']: q['value'] for q in l[2] or []}; lt = tg.get('leaf_type'); gen = (tg.get('genus') or tg.get('species') or '').lower()
        if l[1] == 'shrub': t = T_SHRUB
        elif lt == 'palm' or 'washingtonia' in gen or 'phoenix' in gen or 'syagrus' in gen: t = T_HOG if 'washingtonia' in gen else T_PALM if not NYC else T_PLAT
        elif lt == 'needleleaved': t = T_PINE
        else: t = (T_PLAT if 'platanus' in gen else T_LOCUST if 'gleditsia' in gen else T_EK if 'quercus' in gen else [T_PLAT, T_LOCUST, T_EK, T_PLAT, T_EK][int(rnd.integers(5))]) if NYC else ([T_FIK, T_JAC, T_EK, T_HOG if om != 'hills' else T_EK, T_OLEA][int(rnd.integers(5))])
        tree(t, x, z, .75 + rnd.random() * .5)
    city = om in ('fidi', 'tribeca', 'soho', 'flatiron', 'garment', 'hudson', 'midtown', 'dtbk') if NYC else om in ('bunker', 'historic', 'southpark', 'hollywood', 'century')
    for i in ei:
        e = n.edges[i]; w = n.ways[e['w']]; c = w['cid']; L = D.eL[i]
        if w['tunnel'] or e.get('hid') or c > 14: continue
        el = D.elev[i]; hw = w['w'] / 2; r = rng('e', e['a'], e['b'], w['id']); t0, t1 = e['t']; way = rng('w', w['nm'] or w['id'])
        def at(d, off):
            p = L.interpolate(d); q = L.interpolate(min(e['L'], d + .5)); o = L.interpolate(max(0, d - .5)); tx, tz = q.x - o.x, q.y - o.y; l = math.hypot(tx, tz) or 1; tx /= l; tz /= l
            return p.x - tz * off, p.y + tx * off, math.atan2(tx, tz), tx, tz
        fritt = lambda x, z: not solid.contains(Point(x, z))
        # gatlyktor
        sp = ({0: 55, 1: 45, 2: 50, 4: 30, 5: 34, 6: 30, 8: 32, 10: 36, 11: 38} if NYC else {0: 62, 1: 48, 2: 55, 4: 40, 5: 40, 6: 42, 8: 46, 10: 52, 11: 56}).get(c)
        if sp and not (el and c > 3):
            d = t0 + 4 + r.random() * sp * .3; k = 0
            while d < e['L'] - t1 - 3:
                bo = not w['ow'] and c <= 6 or NYC and hw > 7
                for side in ((1, -1) if bo else (1 if k % 2 == 0 else -1,)):
                    x, z, a, tx, tz = at(d, side * (hw + (.7 if c > 1 else 1.8)))
                    if (el or all(abs(x - q[0]) + abs(z - q[1]) > 15 for q in lamps) and fritt(x, z)) and not foot.contains(Point(x, z)): add(P_LAMP2 if c in (0, 1, 2) else P_LAMP, x, z, math.atan2(side * tz, -side * tx)); lamps.append((x, z))
                d += sp; k += 1
        if el: continue
        # trafikljus och stoppskyltar
        for en in (0, 1):
            ct = e['ctl'][en]
            if not ct or not (en == 1 or not w['ow']): continue
            d = e['t'][en]; s = e['L'] - d if en == 1 else d; sgn = 1 if en == 1 else -1; x, z, a, tx, tz = at(s, sgn * (hw + .9))
            if ct == 1 and c <= 11:
                k = e['b'] if en == 1 else e['a']; nn = near_nodes(n.pos[k], 60); nn = nn[n.cl[nn] == n.cl[k]]; dx, dz = tx * sgn, tz * sgn; far_ = max(((n.pos[q] - n.pos[k]) @ [dx, dz]) for q in nn) + d
                add(P_SIGNAL, n.pos[k][0] + dx * (far_ + .5) - dz * (hw + 1.0), n.pos[k][1] + dz * (far_ + .5) + dx * (hw + 1.0), math.atan2(dx, dz), min(255, round(hw * 8)) | n.phase.get((i, en), 0) << 8 | (cluster_id(n.cl[k]) & 0x3FFFF) << 9)
            elif ct == 2 and c <= 13: add(P_STOP, x, z, math.atan2(tx * sgn, tz * sgn))
            # hörnet: papperskorg, tidningslådor, brevlåda, korvvagn
            if c <= 11 and (city or c in AVENY):
                for q, off in ((4.5, 1.1), (6.2, 1.1), (9.5, 1.5)):
                    if r.random() < (.62 if city else .3):
                        x, z, a, tx, tz = at(min(max(s - sgn * q, 0), e['L']), sgn * (hw + off))
                        if fritt(x, z): add(P_BIN if q < 5 else (P_NEWS if r.random() < .5 else P_BREV) if q < 7 else (P_VAGN if city and r.random() < .5 else P_CYKEL), x, z, math.atan2(sgn * tz, -sgn * tx))
        if c > 11: 
            if c == 14 and e['L'] > 9:
                for d in np.arange(4 + r.random() * 2.7, e['L'] - 4, 2.75):
                    for side in (1, -1):
                        if r.random() > .5: continue
                        x, z, a, tx, tz = at(d, side * (hw + 2.65))
                        if inR(x, z) and LU.contains(Point(x, z).buffer(.8)) and not foot.contains(Point(x, z)): add(P_PARKED, x, z, math.atan2(-tz * side, tx * side) + (math.pi if r.random() < .3 else 0), int(r.integers(65536)))
            continue
        if c < 4: continue
        # brandposter
        for d in np.arange(t0 + 9 + r.random() * 40, e['L'] - t1 - 9, 78 if NYC else 105):
            side = 1 if r.random() < .5 else -1; x, z, a, tx, tz = at(d, side * (hw + .6))
            if fritt(x, z) and all(abs(x - q[0]) + abs(z - q[1]) > 40 for q in hyd): add(P_HYDRANT, x, z, math.atan2(side * tz, -side * tx)); hyd.append((x, z))
        # träd i trottoaren
        if NYC: art = [T_PLAT, T_LOCUST, T_EK][int(way.integers(3))]; gles = .30 if c in AVENY else {'garment': .15, 'midtown': .4, 'fidi': .25, 'soho': .3, 'les': .5}.get(om, .72); steg = 8.6; off = 1.15
        else: q = way.random(); art = T_HOG if q < .36 else T_JAC if q < .5 else T_FIK if q < .76 else T_EK if q < .9 else T_DATE; gles = .75 if c >= 10 else .5; steg = 13.5 if art == T_HOG else 11; off = .95
        for d in np.arange(t0 + 5 + r.random() * 4, e['L'] - t1 - 4, steg):
            for side in (1, -1):
                x, z, a, tx, tz = at(d, side * (hw + off)); u = r.random()
                if u > gles or not fritt(x, z): continue
                hx, hz = x - tz * side * 2.4, z + tx * side * 2.4
                if NYC and foot.contains(Point(hx, hz)) and r.random() < .7: continue   # för smalt: kronan skulle gå in i huset
                if all(abs(x - q[0]) + abs(z - q[1]) > 3.4 for q in lamps[-40:]): tree(art if r.random() < .86 else [T_PLAT, T_LOCUST, T_EK][int(r.integers(3))] if NYC else art, x, z, (.62 + r.random() * .42) if NYC else (.85 + r.random() * .3))
        # elstolpar längs LA:s bostadsgator
        if not NYC and c >= 10 and way.random() < .42 and om not in ('hills', 'beverly', 'bunker'):
            sd = 1 if way.random() < .5 else -1
            for d in np.arange(t0 + 8, e['L'] - t1 - 5, 38):
                x, z, a, tx, tz = at(d, sd * (hw + .8))
                if fritt(x, z): add(P_POLE, x, z, a + math.pi / 2)
        # parkerade bilar längs kanten
        if w.get('park'):
            fyl = (.74 if c >= 10 else .55) if NYC else (.42 if c >= 10 else .16)
            for side in (1, -1):
                d = t0 + 6.5 + r.random() * 2
                while d < e['L'] - t1 - 6:
                    if r.random() < fyl:
                        x, z, a, tx, tz = at(d, side * (hw - 1.12))
                        if all(abs(x - q[0]) + abs(z - q[1]) > 4.6 for q in hyd): add(P_PARKED, x, z, math.atan2(tx * side, tz * side) if not w['ow'] else math.atan2(tx, tz), int(r.integers(65536)))
                    d += 5.5 + r.random() * .7
        # sopsäckar på trottoaren (New York har inga sopkärl på gården)
        if NYC and c >= 6:
            for d in np.arange(t0 + 12 + r.random() * 30, e['L'] - t1 - 8, 46):
                side = 1 if r.random() < .5 else -1; x, z, a, tx, tz = at(d, side * (hw + 1.0))
                if fritt(x, z) and r.random() < .55: add(P_SOPOR, x, z, math.atan2(side * tz, -side * tx), int(r.integers(4)))
    # refuger med träd
    for p in ([med] if med.geom_type == 'Polygon' else getattr(med, 'geoms', [])):
        if p.is_empty or p.area < 60: continue
        L = p.minimum_rotated_rectangle; co = np.asarray(L.exterior.coords); e0, e1 = co[1] - co[0], co[2] - co[1]; ax = e0 if np.hypot(*e0) > np.hypot(*e1) else e1; ln = np.hypot(*ax); ax = ax / ln; c = p.centroid
        for d in np.arange(-ln / 2 + 5, ln / 2 - 4, 11):
            q = Point(c.x + ax[0] * d, c.y + ax[1] * d)
            if p.buffer(-.9).contains(q): tree(T_LOCUST if NYC else T_HOG if rnd.random() < .6 else T_SHRUB, q.x, q.y, .7 + rnd.random() * .4); tree(T_SHRUB, q.x + ax[0] * 4, q.y + ax[1] * 4, .6 + rnd.random() * .4)
    # parker, trädgårdar och bergssidor
    villa = foot.buffer(32) if not NYC and not foot.is_empty else Polygon(); shapely.prepare(villa)
    near = foot.buffer(2.6) if not foot.is_empty else Polygon(); shapely.prepare(near); foot32 = foot.buffer(3.2)
    for m, p in P_:
        den = {GRASS: 1 / 105 if NYC else 1 / 120, DESERT: 1 / 46, 7: 0, GRAVEL: 1 / 260, DIRT: 1 / 420}.get(m, 0)
        if m == GRASS and p.area > 9000: den = 1 / 170 if NYC else 1 / 260
        k = int(rnd.poisson(p.area * den)) if den else 0
        if not k: continue
        k = min(k, 2600); x0, z0, x1, z1 = p.bounds; K = min(20000, int(k * (x1 - x0) * (z1 - z0) / p.area) + 1); xs = x0 + rnd.random(K) * (x1 - x0); zs = z0 + rnd.random(K) * (z1 - z0); shapely.prepare(p)
        for x, z in zip(xs, zs):
            if not shapely.contains_xy(p, x, z) or shapely.contains_xy(near, x, z): continue
            q = rnd.random()
            if NYC: t = [T_PLAT, T_EK, T_LOCUST][int(q * 9) % 3] if q < .62 else T_SHRUB if q < .93 else T_PINE
            elif m == DESERT and shapely.contains_xy(villa, x, z): t = T_SHRUB if q < .3 else T_CREO if q < .38 else T_OLEA if q < .56 else T_EK if q < .76 else T_FIK if q < .84 else T_PINE if q < .92 else T_HOG if q < .96 else T_JAC   # mellan villorna på kullarna: tätt med träd
            elif m == DESERT: t = T_CREO if q < .46 else T_OLEA if q < .8 else T_EK if q < .9 else T_SHRUB if q < .97 else T_PINE
            elif m == GRASS and om == 'hills' and p.area > 3000: t = T_EK if q < .3 else T_OLEA if q < .48 else T_JAC if q < .6 else T_FIK if q < .7 else T_SHRUB if q < .94 else T_AGAVE   # parker uppe på kullarna (Gettys trädgård): inga höga palmer
            elif m == GRASS: t = T_SHRUB if q < .42 else T_FIK if q < .56 else T_EK if q < .64 else T_JAC if q < .7 else T_PALM if q < .8 else T_OLEA if q < .94 else T_AGAVE
            else: t = T_SHRUB if q < .5 else T_AGAVE if q < .7 else T_ROCK
            tree(t, x, z, .55 + rnd.random() * .65)
    # kafébord och stolar på torgen, i små grupper
    if NYC:
        for m, p in P_:
            if m != B_.PLAZA or p.area < 220 or omrade(p.centroid.x, p.centroid.y) not in ('midtown', 'garment', 'flatiron', 'hudson', 'fidi', 'dtbk', 'chelsea', 'gramercy', 'hells'): continue
            fri = p.buffer(-2.2).difference(foot32); a = fri.area
            if a < 60: continue
            r = np.random.default_rng([int(abs(p.centroid.x)), int(abs(p.centroid.y)), 5]); x0, z0, x1, z1 = fri.bounds; satt = []; mal = min(46, int(a / (34 if math.hypot(p.centroid.x, p.centroid.y) < 320 else 85))); shapely.prepare(fri)
            for _ in range(60):
                if len(satt) >= mal: break
                cx_, cz_ = x0 + r.random() * (x1 - x0), z0 + r.random() * (z1 - z0)
                if not shapely.contains_xy(fri, cx_, cz_): continue
                for _ in range(int(r.integers(3, 8))):
                    x, z = cx_ + r.normal() * 3.6, cz_ + r.normal() * 3.6
                    if shapely.contains_xy(fri, x, z) and all(math.hypot(x - q, z - w) > 2.5 for q, w in satt) and all(math.hypot(x - X0 - q[1] / 50, z - Z0 - q[2] / 50) > 1.9 for q in pr if q[0] not in (P_LAMP2,)): satt.append((x, z)); add(P_BORD + int(r.random() < .3), x, z, r.random() * 6.28)
        if math.hypot(X0 + 250, Z0 + 250) < 700:   # Times Square: inga träd mitt på torget
            A, E = np.array([-112., 205.]), np.array([101., -256.]); u = (E - A) / np.hypot(*(E - A)); lång = np.hypot(*(E - A))
            mitt = lambda q: (lambda dx, dz: -10 < dx * u[0] + dz * u[1] < lång + 10 and abs(u[0] * dz - u[1] * dx) < 42)(X0 + q[1] / 50 - A[0], Z0 + q[2] / 50 - A[1]); tr[:] = [q for q in tr if not mitt(q)]
    if not getattr(D, 'fri', Polygon()).is_empty and D.fri.intersects(R):   # på planen, isen och förplatserna står inga träd eller lyktor
        f = D.fri; ok = lambda p: not f.contains(Point(X0 + p[1] / 50, Z0 + p[2] / 50)); pr[:] = [p for p in pr if ok(p)]; tr[:] = [p for p in tr if ok(p)]
    if pr: out.put('pp', np.array(pr, np.int64).astype(np.int32).ravel())
    if tr: out.put('tr', np.array(tr, np.int32).ravel())
