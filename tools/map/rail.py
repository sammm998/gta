"""Monorailens två spår med hållplatser, och väggar för målningar i Arts District -> public/world/rail.json."""
import json, pickle, math, numpy as np
from shapely.geometry import LineString, Point, box
from config import ROOT, OUT
from build import CACHE, btype, polys
dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); W = {r[0]: r for r in n.rail}; STN = {'4bdb516e': 'MGM GRAND', 'da9f8ab6': 'HORSESHOE / PARIS', 'daff8bbc': 'FLAMINGO / CAESARS', '02b836f9': "HARRAH'S / THE LINQ", '8782bb92': 'CONVENTION CENTER', '20870bb3': 'WESTGATE', '94fc6e39': 'SAHARA'}
def join(ids, first):
    o = [tuple(map(float, p)) for p in W[ids[0]][2]]; d = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])
    if d(o[0], first) > d(o[-1], first): o = o[::-1]
    for i in ids[1:]:
        q = [tuple(map(float, p)) for p in W[i][2]]
        if d(o[-1], q[-1]) < d(o[-1], q[0]): q = q[::-1]
        o += q[1:]
    return o
out = []
for ids in ([34008722, 395310671, 43875943, 915600063, 915600064, 134683366], [915600080, 713423990, 395310512, 915600062, 915600065]):
    L = LineString(join(ids, (678, 1492))); q = np.asarray(L.segmentize(12).coords); y = np.asarray(dem(q[:, 0], q[:, 1])) + 8.5; st = []
    for b in bl:
        if b[0][:8] in STN and b[10].distance(L) < 14: c = b[10].centroid; st.append([round(L.project(c), 1), STN[b[0][:8]]])
    st.sort(); out.append(dict(p=[round(float(v), 2) for v in np.c_[q[:, 0], y, q[:, 1]].ravel()], st=st)); print(round(L.length), st)
# målningar: långa blinda väggar mot gränder och gator i Arts District och Fremont East
A = box(1550, -5150, 2050, -4450).union(box(2880, -6150, 3330, -5760)); used = {i for u in json.load(open(f'{ROOT}/tools/map/hotels.json')) for i in u['ids']}; near = [b[10] for b in bl if b[10].distance(A) < 40]; mur = []
from shapely.strtree import STRtree
T = STRtree(near)
for b in bl:
    g = b[10]
    if b[0] in used or not A.contains(g.centroid) or g.area < 140: continue
    h = b[4] or 5.6; best = None
    for p in polys(g):
        c = np.asarray(p.simplify(.4).exterior.coords)
        if p.exterior.is_ccw: c = c[::-1]
        for a, e in zip(c[:-1], c[1:]):
            l = math.hypot(*(e - a))
            if l < 11: continue
            for s in (1, -1):
                nx, nz = s * (e[1] - a[1]) / l, -s * (e[0] - a[0]) / l; m = (a + e) / 2
                if g.contains(Point(m[0] + nx * .5, m[1] + nz * .5)): continue
                v = LineString([(m[0] + nx * 2.8, m[1] + nz * 2.8), (m[0] + nx * 9, m[1] + nz * 9)]).buffer(2)
                if any(near[i].intersects(v) for i in T.query(v)): continue
                if best is None or l > best[0]: best = (l, m, nx, nz)
    if best and len(mur) < 46: l, m, nx, nz = best; mur.append([round(float(m[0]), 2), round(float(m[1]), 2), round(nx, 4), round(nz, 4), round(l, 1), round(float(h), 1)])
print('målningar', len(mur)); json.dump(dict(lines=out, murals=mur), open(f'{OUT}/rail.json', 'w'), separators=(',', ':'), ensure_ascii=False)
