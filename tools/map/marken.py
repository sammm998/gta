"""Stadens handbyggda landmärken: skriver marken_<stad>.json (hus som ska bort ur kartblocken) och public/<stad>/hotels.json (läge, höjd och mått till src/world/nyc.ts och la.ts).
   STAD=nyc python marken.py        Körs två gånger första gången: blocken måste byggas om (build.py chunks lista.json) när ett hus tas bort. Listan skrivs i data/cache/<stad>/marken_block.json."""
import json, math, os, pickle, sys
import duckdb, numpy as np, shapely
from config import *
from hotels import mark

# (id, namn, byggare i nyc.ts/la.ts, början av kartans id, ta bort huset ur kartan?)
HUS = dict(nyc=[
    ('liberty', 'Statue of Liberty', 'liberty', '901ab1bd', True), ('tkts', 'Red Steps', 'tkts', 'dcf1bfd8', True), ('washarch', 'Washington Square Arch', 'arch', '36a374fc', True),
    ('guggenheim', 'Guggenheim Museum', 'guggenheim', '82e3432f', True), ('oculus', 'Oculus', 'oculus', 'b63251e6', True), ('vessel', 'Vessel', 'vessel', '4865ce8b', True),
    ('chrysler', 'Chrysler Building', 'chrysler', 'fe60f143', False), ('empire', 'Empire State Building', 'empire', '0e8abfe5', False), ('grandcentral', 'Grand Central Terminal', 'grandcentral', '76fa88dd', False),
    ('stpatrick', "St. Patrick's Cathedral", 'stpatrick', 'd78b2d58', True),
    ('wtc', 'One World Trade Center', 'wtc', '619188bb', True), ('msg', 'Madison Square Garden', 'msg', '5beba8e9', True), ('fn', 'United Nations', 'fn', '99616dbe', True), ('yankee', 'Yankee Stadium', 'yankee', '83a19a4a', True), ('flatiron', 'Flatiron Building', 'flatiron', '427a3a3a', True)], la=[
    ('griffith', 'Griffith Observatory', 'griffith', '1c0a59c3', True), ('capitol', 'Capitol Tower', 'capitol', 'e8847ee8', True), ('chinese', 'Chinese Theatre', 'chinese', 'd0b30210', True), ('disney', 'Walt Disney Concert Hall', 'disney', '82281e34', True),
    ('theme', 'LAX Theme Building', 'theme', '4ce83a70', True), ('tower', 'LAX Control Tower', 'tower', '1252798d', True), ('tbit', 'Tom Bradley International Terminal', 'tbit', '0bf1e68f', True), ('msc', 'Midfield Satellite Concourse', 'msc', 'fd1d59d7', True), ('mscsyd', 'Midfield Satellite Concourse South', 'msc', '76d5516e', True), ('cityhall', 'Los Angeles City Hall', 'cityhall', '99869fd6', True), ('usbank', 'U.S. Bank Tower', 'usbank', 'cafec995', True), ('wilshire', 'Wilshire Grand Center', 'wilshire', '38e468b7', True),
    ('dodger', 'Dodger Stadium', 'dodger', 'fc25e543', True), ('coliseum', 'Memorial Coliseum', 'coliseum', '957e6c2c', True), ('sofi', 'SoFi Stadium', 'sofi', 'e8b61bf0', True),
    ('union', 'Union Station', 'union', '0b4cd310', True), ('forum', 'The Forum', 'forum', 'dbf739e2', True), ('eastern', 'Eastern Columbia Building', 'eastern', 'c9458fc6', True), ('downtown', 'Downtown Arena', 'downtown', '4f35699b', True), ('bluewhale', 'Pacific Design Center', 'bluewhale', 'd7f24fa3', True), ('munk', 'Big Ring Donuts', 'munk', '1eb66cd9', True)])
# platser utan hus: namn, byggare, punkter (x, z) på marken
# mark som ska vara jämn och fri från träd: hur långt innanför husets kontur den börjar, höjd (None = som den är)
FRI = dict(nyc=dict(yankee=(22, 7.1), rink=(0, None)), la=dict(dodger=(4, 153.2, (9109, 3063, 78)), coliseum=(26, 54.0), sofi=(30, 33.0), urban=(0, None, (10.6, 11)),
    bowl=(0, None, [(-39.6, -1227.5), (-46, -1242), (-42, -1262), (-28, -1259.5), (13, -1240), (9, -1213), (-3.4, -1212), (3.4, -1191.6), (11, -1166.5), (8, -1140.4), (-1.6, -1115.4), (-20, -1095.4), (-42, -1089.4), (-58, -1087), (-76, -1090), (-93, -1100), (-108, -1117), (-116.6, -1138), (-116.4, -1152), (-112.6, -1170), (-102.4, -1194), (-84.6, -1214), (-63, -1230.6), (-52, -1238)], ['f8a33734', 'f3ad8278'])))   # tredje talet: en rund plan (x, z, radie) i stället för husets kontur, för en plats utan hus: halva bredden och djupet, stenlagt, eller en hel kontur i betong och husen som ska bort
TILL = dict(sofi=['05c438c5'])   # fler hus som hör till landmärket
PLATSER = dict(nyc=[('rink', 'The Rink at Rockefeller Center', 'rink', [(586, -78)])], la=[('hollywood', 'Hollywood Sign', 'hollywood', [(1527 + i * 13.1, -3600.5 - i * 1.35) for i in range(9)]), ('pier', 'Santa Monica Pier', 'pier', 'bana'), ('sjatte', 'Sixth Street Viaduct', 'sjatte', 'viadukt'), ('pylons', 'Airport Light Pylons', 'pylons', [(-5368, 17275)]), ('urban', 'Urban Light', 'urban', [(-1893, 4276)]), ('bowl', 'Hollywood Bowl', 'bowl', [(x, z) for z in range(-1240, -1070, 10) for x in range(-130, 31, 10)])])
# broar: namn, byggare, torn (x, z), tornens höjd, sidospannens längd, brons halva bredd
BROAR_ = dict(nyc=[
    ('brooklyn', 'Brooklyn Bridge', 'brooklyn', [(-747.5, 5985), (-1083.5, 5634)], 82.9, 284, 14.8), ('manhattan', 'Manhattan Bridge', 'manhattan', [(-505.5, 5462), (-332.5, 5873)], 102, 221, 21.6),
    ('williamsburg', 'Williamsburg Bridge', 'williamsburg', [(1354.5, 5024), (901.5, 4842.5)], 94, 182, 20.4), ('queensboro', 'Ed Koch Queensboro Bridge', 'queensboro', [(2226.5, -97.5), (2540.5, 81.5), (2706, 176.5), (2967.5, 325.5)], 106.7, 140, 14.6),
    ('gwb', 'George Washington Bridge', 'gwb', [(2256, -10534), (3290, -10268)], 184, 190, 18.4), ('rfk', 'Robert F. Kennedy Bridge', 'rfk', [(4860, -2588), (5071, -2224.5)], 96, 206, 17.2)], la=[])


def T(w): return shapely.transform(shapely.from_wkb(w), lambda a: np.stack(ll2xz(a[:, 0], a[:, 1]), 1))
def ring(p): return [[round(x, 2), round(z, 2)] for x, z in max(getattr(p, 'geoms', [p]), key=lambda q: q.area).simplify(.15).exterior.coords[:-1]]


def hojd(n, x, z, r=30):
    """Körbanans höjd: medel av de broar som passerar inom r meter."""
    v = []
    for e in n.edges:
        w = n.ways[e['w']]
        if not w['bridge'] or w['cid'] > 11: continue
        q = np.asarray(e['q'])[:, :2]
        if abs(q[0, 0] - x) > 900 or abs(q[0, 1] - z) > 900: continue
        a, b = q[:-1], q[1:]; d = b - a; t = np.clip(((np.array([x, z]) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1); P = a + d * t[:, None]; D = np.hypot(P[:, 0] - x, P[:, 1] - z); i = int(D.argmin())
        if D[i] < r: s = np.r_[0, np.cumsum(np.hypot(*d.T))]; f = (s[i] + t[i] * (s[i + 1] - s[i])) / s[-1]; v.append(n.y[e['a']] * (1 - f) + n.y[e['b']] * f)
    return max(v) if v else None


def main():
    c = duckdb.connect(); bort, lm, block = [], [], set()
    for id_, namn, k, pre, tabort in HUS[STAD]:
        i, h, w = c.execute(f"SELECT id,height,wkb FROM '{RAW}/ov_building.parquet' WHERE id LIKE '{pre}%'").fetchone(); g = T(w); r = ring(g); x, z = g.centroid.x, g.centroid.y
        D = [(a or 0, b or 0, ring(T(q)), (rs or '')) for a, b, q, rs in c.execute(f"SELECT height,min_height,wkb,roof_shape FROM '{RAW}/ov_building_part.parquet' WHERE building_id=?", [i]).fetchall()]
        a, _, b, _ = g.bounds; m = mark(math.floor(min(p[0] for p in r) / 10) * 10, math.floor(min(p[1] for p in r) / 10) * 10, math.ceil((max(p[0] for p in r) - min(p[0] for p in r)) / 10) + 2, math.ceil((max(p[1] for p in r) - min(p[1] for p in r)) / 10) + 2)
        G = [m['h'][j * m['nx'] + q] for j in range(m['nz']) for q in range(m['nx']) if g.buffer(12).contains(shapely.Point(m['x'] + q * 10, m['z'] + j * 10))]
        lm.append(dict(id=id_, name=namn, k=k, x=round(x, 2), z=round(z, 2), y=FRI[STAD].get(id_, (0, None))[1] or round(float(np.median(G)), 2), p=r, h=h or 0, delar=[dict(h=round(p, 1), m=round(q, 1), r=o, t=t) for p, q, o, t in sorted(D)] if k in ('chrysler', 'empire', 'stpatrick', 'liberty', 'cityhall', 'usbank') else []))
        if tabort:
            fr = FRI[STAD].get(id_); till = [q for p in TILL.get(id_, []) for q, in c.execute(f"SELECT id FROM '{RAW}/ov_building.parquet' WHERE id LIKE '{p}%'").fetchall()]
            bort.append(dict(id=id_, ids=[i, *till], **({'fri': r if len(fr) < 3 else [[round(fr[2][2] * math.cos(a / 24 * math.tau) + fr[2][0], 1), round(fr[2][2] * math.sin(a / 24 * math.tau) + fr[2][1], 1)] for a in range(24)], 'in': FRI[STAD][id_][0], 'y': FRI[STAD][id_][1]} if id_ in FRI[STAD] else {})))
            for X in (g.bounds[0], g.bounds[2]):
                for Z in (g.bounds[1], g.bounds[3]): block.add((math.floor(X / CHUNK), math.floor(Z / CHUNK)))
    for id_, namn, k, Q in PLATSER[STAD]:
        if Q == 'bana':   # bergochdalbanans räls ur kartan, länkad till en slinga
            L = [np.array(T(w).coords)[:, :2] for w, in c.execute(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class='roller_coaster'").fetchall()]; L = [q for q in L if q[0, 0] < -14000]; R = [L.pop(0)]
            while L: e = R[-1][-1]; i = min(range(len(L)), key=lambda j: min(np.hypot(*(L[j][0] - e)), np.hypot(*(L[j][-1] - e)))); q = L.pop(i); R.append(q if np.hypot(*(q[0] - e)) <= np.hypot(*(q[-1] - e)) else q[::-1])
            Q = [tuple(p) for q in R for p in q]; y = [0.] * len(Q)
            # hela piren: fast däck 6,4 m över vattnet, husen på den ritas av la.ts
            O = shapely.unary_union([g.buffer(.5) for g in (T(w) for w, in c.execute(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class='pier'").fetchall()) if g.geom_type.endswith('Polygon') and g.distance(shapely.Point(*Q[0])) < 120]); O = max(O.geoms, key=lambda g: g.area) if O.geom_type == 'MultiPolygon' else O; O = shapely.Polygon(O.exterior).simplify(.5); H_ = [(i, h, T(w)) for i, h, w in c.execute(f"SELECT id,height,wkb FROM '{RAW}/ov_building.parquet'").fetchall()]; H_ = [(i, h, g) for i, h, g in H_ if O.contains(g.centroid)]
            pir = dict(p=ring(O), delar=[dict(h=round(min(h or 5, 12), 1), r=ring(g.simplify(.4))) for i, h, g in H_ if g.geom_type == 'Polygon' and g.area > 180 and (h or 5) < 13]); bort.append(dict(id=id_, ids=[i for i, _, _ in H_], fri=pir['p'], y=6.24)); X = O.bounds
            for a in range(math.floor(X[0] / CHUNK), math.floor(X[2] / CHUNK) + 1):
                for b in range(math.floor(X[1] / CHUNK), math.floor(X[3] / CHUNK) + 1): block.add((a, b))
        elif Q == 'viadukt':   # körbanans mittlinje över Los Angeles River, var tionde meter, med höjd
            d = pickle.load(open(f'{ROOT}/data/cache/{STAD}/prep.pkl', 'rb')); n = [v for v in d if hasattr(v, 'edges')][0]; Q, y = [], []
            for e in sorted((e for e in n.edges if n.ways[e['w']]['bridge'] and n.ways[e['w']]['nm'] in ('Whittier Boulevard', 'East 6th Street') and e['L'] > 200 and 9900 < e['q'][0][0] < 10900), key=lambda e: -e['q'][0][0]):
                G = shapely.LineString(e['q']); m = round(G.length / 10)
                for i in range(1 if Q else 0, m + 1): p = G.interpolate(i / m, normalized=True); Q.append((p.x, p.y)); y.append(round(float(n.y[e['a']] + (n.y[e['b']] - n.y[e['a']]) * i / m), 2))
        else: m = [mark(math.floor(x / 10) * 10, math.floor(z / 10) * 10, 2, 2)['h'] for x, z in Q]; y = [round(sum(h) / 4, 2) for h in m]
        if id_ in FRI[STAD]:
            x, z = Q[0]; u = np.array([.476, -.879]) if STAD == 'nyc' else np.array([1, 0]); v = np.array([-u[1], u[0]]); E_ = FRI[STAD][id_][2:]; egen = bool(E_) and isinstance(E_[0], list); A_, B_ = E_[0] if E_ and not egen else (27, 18)
            K_ = [list(p) for p in E_[0]] if egen else [[round(float(a), 2) for a in np.array([x, z]) + u * s + v * t] for s, t in ((-A_, -B_), (A_, -B_), (A_, B_), (-A_, B_))]; ids = [i for i, in c.execute(f"SELECT id FROM '{RAW}/ov_building.parquet'").fetchall() if i[:8] in E_[1]] if egen else []
            bort.append(dict(id=id_, ids=ids, **({'golv': 2} if E_ else {}), fri=K_, y=FRI[STAD][id_][1])); block |= {(math.floor(a / CHUNK), math.floor(b / CHUNK)) for a, b in K_}
        x, z = np.mean([p[0] for p in Q]), np.mean([p[1] for p in Q]); lm.append(dict(id=id_, name=namn, k=k, x=round(float(x), 2), z=round(float(z), 2), y=round(float(np.median(y)), 2), pkt=[[round(float(a), 2), h, round(float(b), 2)] for (a, b), h in zip(Q, y)], **(pir if id_ == 'pier' else dict(p=None))))
    if BROAR_[STAD]:
        TORN = [(i, T(w)) for i, w in c.execute(f"SELECT id,wkb FROM '{RAW}/ov_building.parquet' WHERE class='bridge_structure'").fetchall()]
        d = pickle.load(open(f'{ROOT}/data/cache/{STAD}/prep.pkl', 'rb')); n = [v for v in (d if isinstance(d, (tuple, list)) else d.values()) if hasattr(v, 'edges')][0]
        for id_, namn, k, T_, h, sida, w in BROAR_[STAD]:
            A, B = np.array(T_[0], float), np.array(T_[-1], float); u = (B - A) / np.hypot(*(B - A)); L = float(np.hypot(*(B - A))); mid = (A + B) / 2; P = []
            for s in np.arange(-L / 2 - sida, L / 2 + sida + 1, (L + 2 * sida) / round((L + 2 * sida) / 24)): y = hojd(n, *(mid + u * s)); P.append((float(s), y))
            for t in T_:   # kartans egna "hus" för tornen ritas annars en gång till, med fönster
                for i, g in TORN:
                    if g.distance(shapely.Point(*t)) < 16: bort.append(dict(id=id_, ids=[i])); block |= {(math.floor(X / CHUNK), math.floor(Z / CHUNK)) for X in g.bounds[::2] for Z in g.bounds[1::2]}
            y0 = [p for p in P if p[1] is not None]; P = [[round(s, 1), round(float(np.interp(s, [p[0] for p in y0], [p[1] for p in y0])), 2)] for s, _ in P]
            lm.append(dict(id=id_, name=namn, k=k, x=round(float(mid[0]), 2), z=round(float(mid[1]), 2), y=0, p=None, h=h, br=dict(u=[round(float(v), 5) for v in u], T=[round(float((np.array(t) - mid) @ u), 1) for t in T_], sida=sida, w=w, P=P)))
            print(namn, 'spann', round(L), 'höjd vid tornen', [round(float(np.interp((np.array(t) - mid) @ u, [p[0] for p in P], [p[1] for p in P])), 1) for t in T_], 'mitt', round(float(np.interp(0, [p[0] for p in P], [p[1] for p in P])), 1))
    json.dump(bort, open(f'{ROOT}/tools/map/marken_{STAD}.json', 'w'), ensure_ascii=False); json.dump(dict(hotels=[], landmarks=lm), open(f'{OUT}/hotels.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    sp = f'{ROOT}/src/data/spann.json'; q = json.load(open(sp)) if os.path.exists(sp) else {}; q[STAD] = [[o['x'], o['z'], *o['br']['u'], round((o['br']['T'][-1] - o['br']['T'][0]) / 2 + o['br']['sida'])] for o in lm if 'br' in o]; json.dump(q, open(sp, 'w'), separators=(',', ':'))   # här hänger körbanan i kablar: inga pelare under (chunkBuild.ts)
    json.dump(sorted(block), open(f'{ROOT}/data/cache/{STAD}/marken_block.json', 'w')); print(len(lm), 'landmärken,', len(block), 'block att bygga om,', os.path.getsize(f'{OUT}/hotels.json') // 1024, 'kB'); print([(q['id'], q['y']) for q in lm])


if __name__ == '__main__': main()
