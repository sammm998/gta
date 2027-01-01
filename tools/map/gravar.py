"""Begravningsplatser: rader av gravstenar, familjegravar längs vägarna och staket runt om. Allt räknas ur kartans ytor och vägar.
kg = rader (x0, z0, x1, z1, slag), km = mausoleer (x, z, riktning * 100, frö), ks = staket (x0, z0, x1, z1, slag + stolpar * 8). Spelet ställer ut stenarna (src/world/gravar.ts)."""
import hashlib, math, re
import numpy as np, shapely
from shapely import LineString, Polygon, affinity
from shapely.geometry import box; from shapely.ops import nearest_points
GRASS = 4
# slag: 0 gamla katolska och blandade (höga stenar, kors, obelisker), 1 minnesparker med plattor i gräset, 2 militära i vit marmor, 3 judiska, mycket täta, 4 kyrkogårdar från 1700-talet
JUD = re.compile(r'Mount (Zion|Hebron|Lebanon|Carmel|Judah|Neboh|Hope|Ararat|Richmond)|Washington Cem|Salem Fields|Machpelah|Union Field|Beth |Maimonides|Bayside|Acacia|Montefiore|Mokom|Baron Hirsch|Linden Hill|Shaaray|Shearith|Home of Peace|Agudas|Ahavas|Hungarian|Jewish|Hebrew|Tifereth|Knollwood|Sharon', re.I)
MIL = re.compile(r'National Cem|Veteran|Military', re.I); PLATT = re.compile(r'Forest Lawn|Hillside|Mount Sinai|Holy Cross|Inglewood Park|Westwood|Eden Memorial|Memory Garden|Rose Hills|Palm |Green Hills|Pacific View|Valhalla|San Fernando Mission|Roosevelt Mem|Eternal Valley|Oakwood|Green Valley', re.I)
RAD = {0: 2.9, 1: 2.7, 2: 3.05, 3: 2.45, 4: 2.5}; L_, B_ = 62., 46.   # avstånd mellan raderna; fältens mått (mellan dem en smal gång)


def _pol(g): return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon' and not p.is_empty]
def _lin(g): return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'LineString' and p.length > .1]
def _fro(x, z): return int(hashlib.md5(f'{x:.0f},{z:.0f}'.encode()).hexdigest()[:8], 16)


def slag(namn, cl, yta, la):
    if MIL.search(namn): return 2
    if la and PLATT.search(namn): return 1
    if JUD.search(namn): return 3
    return 4 if (cl == 'grave_yard' or 'Churchyard' in namn) and yta < 12000 else 0


def alla(D, la):
    """Alla begravningsplatser: [(yta, slag)]. Kartan har dem ofta dubbelt (hela platsen och dess delar): den minsta med namn bestämmer."""
    if getattr(D, 'grav', None) is None:
        L = sorted(((g.buffer(0), nm or '', cl) for _, cl, nm, g in D.lu if cl in ('cemetery', 'grave_yard') and g.geom_type.endswith('Polygon') and g.area > 60), key=lambda q: (not q[1], q[0].area)); D.grav = [(g, slag(nm, cl, g.area, la)) for g, nm, cl in L]
        for i, (g, _) in enumerate(D.grav):   # en del utan namn får samma slag som platsen den ligger i
            if not L[i][1]:
                for (h, s), q in zip(D.grav, L):
                    if q[1] and h.contains(g.representative_point()): D.grav[i] = (g, s); break
    return D.grav


def ut(out, D, R, RM, rel, foot, P_, la):
    G = [(g, s) for g, s in alla(D, la) if g.intersects(R)]
    if not G: return
    n = D.n; X0, Z0, X1, Z1 = R.bounds; RB = box(X0 - 260, Z0 - 260, X1 + 260, Z1 + 260); hela = shapely.union_all([g for g, _ in G]).intersection(RB); inne = hela.buffer(-7); inre, yttre = [], []
    for i in D.eT.query(RB, predicate='intersects'):
        w = n.ways[n.edges[i]['w']]; L = D.eL[i]
        if w['tunnel'] or w['bridge'] or w['layer'] > 0: continue
        (inre if inne.intersects(L) and L.intersection(hela).length > .6 * L.length else yttre).append((L, w['w'] / 2))
    stig = [(D.fL[k], 1.1) for k in D.fT.query(hela, predicate='intersects') if n.foot[k][1].get('tunnel') in (None, 'no') and n.foot[k][1].get('bridge') in (None, 'no')]
    gard = hela.difference(shapely.union_all([L.buffer(b + 3.3) for L, b in yttre])) if yttre else hela   # kartans gräns går ofta mitt i gatan
    vag = shapely.union_all([L.buffer(b + .9) for L, b in inre + stig]); gras = shapely.union_all([p for m, p in P_ if m == GRASS]); hus = foot.intersection(hela.buffer(20)).buffer(1.6)
    kg, km, ks = [], [], []; tagen = Polygon()
    for g, s in G:
        fri = gard.intersection(g).difference(tagen).buffer(-1.0); tagen = tagen.union(g.buffer(.5))
        for p in _pol(fri.difference(vag)):
            if p.area < 30 or not p.intersects(R): continue
            c = p.centroid; f = _fro(c.x, c.y); q = np.asarray(p.minimum_rotated_rectangle.exterior.coords); a, b = q[1] - q[0], q[2] - q[1]; e = a if np.hypot(*a) >= np.hypot(*b) else b; v = math.atan2(e[1], e[0]) + (math.pi / 2 if f % 5 == 0 else 0)
            lok = affinity.rotate(p, -v, origin=(0, 0), use_radians=True); x0, y0, x1, y1 = lok.bounds
            if s != 4 and p.area > 9000:   # stora fält delas av smala gångar
                nx, ny = max(1, round((x1 - x0) / L_)), max(1, round((y1 - y0) / B_)); S = [LineString([(x0 + (x1 - x0) * i / nx, y0), (x0 + (x1 - x0) * i / nx, y1)]) for i in range(1, nx)] + [LineString([(x0, y0 + (y1 - y0) * i / ny), (x1, y0 + (y1 - y0) * i / ny)]) for i in range(1, ny)]
                if S: lok = lok.difference(shapely.union_all(S).buffer(1.3))
            # familjegravar: små hus i sten längs vägarna, med dörren mot vägen
            M = []
            if s in (0, 3) and p.area > 1500 and inre:
                V = shapely.union_all([L for L, _ in inre]); r = p.buffer(-4.2)
                for ring in [q.exterior for q in _pol(r)]:
                    t = 6. + f % 9; k = 0
                    while t < ring.length - 4:
                        u = ring.interpolate(t); h = _fro(u.x * 3, u.y * 3); t += (19 if s == 0 else 30) + h % 41; k += 1; d = V.distance(u)
                        if d > 11 or h % 7 > 3 or hus.intersects(u.buffer(3.4)) or any(math.hypot(u.x - m[0], u.y - m[1]) < 9 for m in M): continue
                        w = V.interpolate(V.project(u)) if V.geom_type == 'LineString' else nearest_points(V, u)[0]; M.append((u.x, u.y, math.atan2(w.x - u.x, w.y - u.y), h % 997))
            ut_ = shapely.union_all([shapely.Point(m[0], m[1]).buffer(3.7) for m in M]) if M else Polygon(); mask = gras.intersection(p).buffer(-.35).difference(hus).difference(ut_).intersection(R)
            if mask.is_empty: continue
            km += [(*rel([m[0], m[1]]), round(m[2] * 100), m[3]) for m in M if R.contains(shapely.Point(m[0], m[1]))]
            d = RAD[s]; co, si = math.cos(v), math.sin(v); rader = []
            for j in range(math.ceil(y0 / d), math.floor(y1 / d) + 1):
                for l in _lin(lok.intersection(LineString([(x0 - 1, j * d), (x1 + 1, j * d)]))): rader += [(j, m) for m in _lin(affinity.rotate(l, v, origin=(0, 0), use_radians=True).intersection(mask)) if m.length > 1]
            vand = f // 7 % 2
            for j, l in rader:
                A, B = l.coords[0], l.coords[-1]
                if (B[0] - A[0]) * co + (B[1] - A[1]) * si < 0: A, B = B, A
                if vand if s == 2 else (j + vand) % 2: A, B = B, A   # ryggarna mot varandra, parvis; de militära står alla åt samma håll
                kg.append((*rel(A), *rel(B), s))
    # staket: stenmur med järnräcke runt om, öppet där vägar och gångar går in
    kant = gard.buffer(-.55); korsar = shapely.union_all([L.buffer(b + 1.5) for L, b in inre + stig]) if inre or stig else Polygon(); stora = {id(g): s for g, s in G}
    for p in _pol(kant):
        if p.area < 900: continue
        s = next((s for g, s in G if g.distance(p.representative_point()) < 1), 0); ring = p.exterior.simplify(.25)
        for l in _lin(shapely.line_merge(ring.difference(korsar).difference(hus).intersection(R)) if True else ring):
            if l.length < 2: continue
            q = np.asarray(l.segmentize(12).coords)
            for i in range(len(q) - 1):
                if np.hypot(*(q[i + 1] - q[i])) < .3: continue
                ks.append((*rel(q[i]), *rel(q[i + 1]), s + 8 * int(i == 0) + 16 * int(i == len(q) - 2)))
    if kg: out.put('kg', np.array(kg, np.int16).ravel())
    if km: out.put('km', np.array(km, np.int32).ravel())
    if ks: out.put('ks', np.array(ks, np.int16).ravel())
