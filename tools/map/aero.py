"""Flygplatser, helikopterplattor och bryggor -> public/world/aero.json. Källor: Overture/OpenStreetMap."""
import json, os, numpy as np, pyarrow.parquet as pq, shapely
from collections import Counter
from config import RAW, OUT, ll2xz
def rows(f, cls):
    t = pq.read_table(f'{RAW}/{f}', columns=['class', 'source_tags', 'wkb']); c = t['class'].to_pylist(); tg = t['source_tags']; w = t['wkb']
    for i, k in enumerate(c):
        if k in cls: g = shapely.from_wkb(w[i].as_py()); yield k, dict(tg[i].as_py() or []), shapely.transform(g, lambda p: np.stack(ll2xz(p[:, 0], p[:, 1]), 1))
R = lambda a: [round(float(v), 1) for v in np.asarray(a).ravel()]
def width(t, d):
    try: return float(str(t.get('width', '')).split()[0])
    except (ValueError, IndexError): return d
def landgang(piers, fast):
    """Flytbryggor är löst liggande i vattnet: en ramp från kajen ner till varje grupp av bryggor. [x, z på land, x, z på bryggan]."""
    from shapely.strtree import STRtree; from shapely.geometry import LineString, Point; from shapely.ops import unary_union, nearest_points
    t = pq.read_table(f'{RAW}/ov_water.parquet'); W = []
    for su, cl, w in zip(t['subtype'].to_pylist(), t['class'].to_pylist(), t['wkb'].to_pylist()):
        if su in ('ocean', 'river', 'physical', 'water', 'stream', 'canal', 'lake', 'reservoir') and cl not in ('swimming_pool', 'fountain', 'wastewater'):
            g = shapely.from_wkb(w)
            if 'Polygon' in g.geom_type: g = shapely.transform(g, lambda p: np.stack(ll2xz(p[:, 0], p[:, 1]), 1)).buffer(0); W += [q for q in getattr(g, 'geoms', [g]) if q.area > 2000]
    TW = STRtree(W); D = [LineString(np.array(p['p']).reshape(-1, 2)).buffer(max(p['w'], 1.5) / 2, cap_style='flat') if p['w'] else None for p in piers]; D = [d for d in D if d is not None]; U = unary_union([d.buffer(.5) for d in D]); G = [g for g in getattr(U, 'geoms', [U]) if g.area > 30]; FA = STRtree(fast) if fast else None; ut = []
    for g in G:
        g = g.buffer(-.5); near = g.buffer(28); k = TW.query(near, predicate='intersects')
        if not len(k) or g.is_empty: continue
        V = unary_union([W[i].intersection(near) for i in k])
        if FA is not None and len(q := FA.query(near, predicate='intersects')): V = V.difference(unary_union([fast[i] for i in q]))
        land = near.difference(V)
        if land.is_empty or V.is_empty: continue
        kant = land.boundary.intersection(near.buffer(-.5)); inne = g.intersection(V.buffer(-.8))
        if kant.is_empty or inne.is_empty: continue
        L = inne.length / 2; antal = max(1, min(4, int(L / 220))); s = np.arange(0, kant.length, 2.5); P = [p for p in shapely.line_interpolate_point(kant if kant.geom_type == 'LineString' else shapely.line_merge(kant) if shapely.line_merge(kant).geom_type == 'LineString' else kant, s)] if kant.geom_type == 'LineString' else [p for h in getattr(kant, 'geoms', [kant]) if h.length > 1 for p in shapely.line_interpolate_point(h, np.arange(0, h.length, 2.5))]; mål = [p for h in getattr(inne, 'geoms', [inne]) if h.area > 1 for p in shapely.line_interpolate_point(h.exterior, np.arange(0, h.exterior.length, 2.))]
        if not P or not mål: continue
        A = shapely.get_coordinates(P); E = shapely.get_coordinates(mål); kand = []
        for i, a in enumerate(A):
            d = np.hypot(*(E - a).T); j = np.nonzero((d > 6) & (d < 24))[0]
            for q in j[np.argsort(abs(d[j] - 7.6))[:3]]: kand.append((abs(d[q] - 7.6), i, q))
        kand.sort(); tagna = []
        for c, i, q in kand[:400]:
            a, e = A[i], E[q]
            if any(np.hypot(*(a - b)) < 120 for b in tagna): continue
            l = np.hypot(*(e - a)); u = (e - a) / l
            if land.intersection(LineString([a + u * .6, e])).length > .4 or not land.buffer(.3).contains(Point(a - u * 1.2)): continue
            f = e + u * .5; ut.append([*R(a - u * .7), *R(f)]); tagna.append(a)
            if len(tagna) >= antal: break
    print('ramper', len(ut), 'till', len(G), 'grupper av bryggor'); return ut
if __name__ == '__main__':
    run, taxi, pads, piers, n = [], [], [], [], Counter()
    for k, t, g in rows('ov_infrastructure.parquet', {'runway', 'taxiway', 'taxilane', 'helipad', 'pier'}):
        n[k, g.geom_type] += 1; line = g.geom_type == 'LineString'
        if k == 'runway' and line: p = np.asarray(g.coords); run.append({'p': R([p[0], p[-1]]), 'w': width(t, 30 if g.length < 2200 else 45), 'ref': t.get('ref', '')})
        elif k in ('taxiway', 'taxilane') and line: taxi.append({'p': R(g.simplify(.25).coords), 'k': int(k == 'taxilane'), 'ref': t.get('ref', '')})
        elif k == 'helipad':
            c = g.centroid; r = 7.0 if g.geom_type == 'Point' else max(3.5, min(13, np.sqrt(g.area) / 2)); a = 0.
            if g.geom_type == 'Polygon': q = np.asarray(g.minimum_rotated_rectangle.exterior.coords); d = q[1] - q[0]; a = float(np.arctan2(d[0], d[1]))
            pads.append([*R([c.x, c.y, r]), round(a, 3)])
        elif k == 'pier' and g.length > 3:
            if line: piers.append({'p': R(g.simplify(.15).coords), 'w': width(t, 2.4 if g.length > 40 else 1.5)})
            else:
                for q in getattr(g, 'geoms', [g]): piers.append({'p': R(q.simplify(.2).exterior.coords), 'w': 0})
    # uppställningsplatser för småplan: rader på plattorna, fria från hus, banor och taxilinjer
    from shapely.strtree import STRtree; from shapely.geometry import LineString, Point
    ap = [g for _, t, g in rows('ov_infrastructure.parquet', {'apron'}) if 'Polygon' in g.geom_type]; b = pq.read_table(f'{RAW}/ov_building.parquet', columns=['wkb'])['wkb'].to_pylist(); B = [shapely.from_wkb(w) for w in b]; T = STRtree(B)
    from config import xz2ll
    lines = [LineString(np.array(t['p']).reshape(-1, 2)) for t in taxi] + [LineString(np.array(r['p']).reshape(-1, 2)).buffer(r['w'] / 2 + 45) for r in run]; TL = STRtree(lines); PL = [Point(p[0], p[1]) for p in pads]; TP = STRtree(PL); stands = []
    ok = lambda c: (c[0] < 520 and -200 < c[0] and 2900 < c[1] < 4250) or c[1] < -9500 and c[0] < 0 or c[1] > 14000
    if os.environ.get('STAD', 'world') in ('nyc', 'la'): ok = lambda c: True   # alla flygfält med plattor, som Santa Monica och Teterboro
    # LaGuardia och LAX: inga småplan bland trafikflyget, bara en rad vid affärsflygets platta
    stor = dict(la=(-9400, 16200, -3400, 19100), nyc=(8200, -3500, 11400, -600)).get(os.environ.get('STAD', 'world')); liten = dict(la=(-4900, 17700, -3600, 18150)).get(os.environ.get('STAD', 'world')); i_ = lambda P, q: q is not None and q[0] < P[0] < q[2] and q[1] < P[1] < q[3]
    for g in ap:
        c = g.centroid.coords[0]
        if not ok(c) or g.area < 900: continue
        q = np.asarray(g.minimum_rotated_rectangle.exterior.coords); e = q[1] - q[0]; f = q[2] - q[1]; e = e if np.hypot(*e) > np.hypot(*f) else f; an = np.arctan2(e[0], e[1]); u = np.array([np.sin(an), np.cos(an)]); n_ = np.array([u[1], -u[0]]); inn = g.buffer(-6.5); R0 = np.hypot(*(q[2] - q[0])) / 2; k = 0
        for i in np.arange(-R0, R0, 13.):
            for j in np.arange(-R0, R0, 26.):
                P = np.array(c) + u * i + n_ * j; pt = Point(P)
                if i_(P, stor) and not i_(P, liten): continue
                if not inn.contains(pt) or TL.query(pt.buffer(12.5), predicate='intersects').size or TP.query(pt.buffer(16), predicate='intersects').size: continue
                lo, la = xz2ll(P[0], P[1]); r = 9 / 90000
                if T.query(shapely.box(lo - r, la - r, lo + r, la + r)).size: continue
                stands.append([*R(P), round(float(an + np.pi / 2 + (np.pi if (int(i) // 13) % 2 and False else 0)), 2)]); k += 1
    print('platser', len(stands), Counter('north' if s[1] < 0 else 'harry' if s[1] < 10000 else 'hend' if s[0] < 10000 else 'boulder' for s in stands))
    fast = [g.buffer(0) for _, t, g in rows('ov_infrastructure.parquet', {'pier'}) if g.geom_type.endswith('Polygon') and g.area > 250]; gang = landgang(piers, fast) if os.environ.get('STAD', 'world') in ('nyc', 'la') else []
    json.dump({'gang': gang, 'stands': stands, 'run': run, 'taxi': taxi, 'pads': pads, 'piers': piers}, open(f'{OUT}/aero.json', 'w'), separators=(',', ':'))
    print(dict(n)); print([(r['ref'], r['w'], r['p']) for r in run]); print(len(taxi), len(pads), len(piers), os.path.getsize(f'{OUT}/aero.json') / 1e3, 'kB')
