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
    for g in ap:
        c = g.centroid.coords[0]
        if not ok(c) or g.area < 900: continue
        q = np.asarray(g.minimum_rotated_rectangle.exterior.coords); e = q[1] - q[0]; f = q[2] - q[1]; e = e if np.hypot(*e) > np.hypot(*f) else f; an = np.arctan2(e[0], e[1]); u = np.array([np.sin(an), np.cos(an)]); n_ = np.array([u[1], -u[0]]); inn = g.buffer(-6.5); R0 = np.hypot(*(q[2] - q[0])) / 2; k = 0
        for i in np.arange(-R0, R0, 13.):
            for j in np.arange(-R0, R0, 26.):
                P = np.array(c) + u * i + n_ * j; pt = Point(P)
                if not inn.contains(pt) or TL.query(pt.buffer(12.5), predicate='intersects').size or TP.query(pt.buffer(16), predicate='intersects').size: continue
                lo, la = xz2ll(P[0], P[1]); r = 9 / 90000
                if T.query(shapely.box(lo - r, la - r, lo + r, la + r)).size: continue
                stands.append([*R(P), round(float(an + np.pi / 2 + (np.pi if (int(i) // 13) % 2 and False else 0)), 2)]); k += 1
    print('platser', len(stands), Counter('north' if s[1] < 0 else 'harry' if s[1] < 10000 else 'hend' if s[0] < 10000 else 'boulder' for s in stands))
    json.dump({'stands': stands, 'run': run, 'taxi': taxi, 'pads': pads, 'piers': piers}, open(f'{OUT}/aero.json', 'w'), separators=(',', ':'))
    print(dict(n)); print([(r['ref'], r['w'], r['p']) for r in run]); print(len(taxi), len(pads), len(piers), os.path.getsize(f'{OUT}/aero.json') / 1e3, 'kB')
