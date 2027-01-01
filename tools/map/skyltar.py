"""De stora hotellskyltarna vid gatan (pyloner): hittar en ledig plats nära infarten, ställer skylten på tvären så att den läses när man kör längs gatan, och mäter markens höjd där.
  python tools/map/skyltar.py            # skriver pyl = [x, z, riktning, höjd över hotellets nolla, bredd] i public/world/hotels.json. Kör efter hotels.py, build.py och efterbygg.py.
Fritt från körbana, trottoar, vatten, hus, gångbroar, dörrar, landmärken och andra skyltar. Hotell som inte har någon sådan skylt i verkligheten står i INGEN.
"""
import json, math, os, pickle
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon
from config import *
from efterbygg import las, CACHE, OUT, S
INGEN = {'waldorf', 'crystals', 'fourseasons', 'cromwell', 'expo'}
# Platser som valts för hand, där skylten står i verkligheten: hotell -> x, z
FAST = {'luxor': (-47.4, 2141.1)}   # obelisken, mätt i kartan
PLATS = {'bellagio': (-47, 389), 'paris': (23, 375), 'caesars': (-35.5, -177)}
KOST = {0: 9e9, 1: 6, 2: 60, 3: 7, 4: 0, 5: 0, 6: 0, 7: 9e9, 8: 9e9, 11: 9e9, 13: 9e9, 14: 40, 16: 1}


def main():
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); D = json.load(open(f'{OUT}/hotels.json')); H = D['hotels']
    hus = STRtree([b[10] for b in bl]); own = [Polygon(p).buffer(0) for h in H for p in h['pod'] + [t['p'] for t in h['tow']]]; OT = STRtree(own)
    bro = [LineString(e['q']).buffer(n.ways[e['w']]['w'] / 2 + 1.5) for e in n.edges if n.ways[e['w']]['bridge']]; BT = STRtree(bro); cache = {}
    def mark(cx, cz):
        if (cx, cz) not in cache:
            p = f'{OUT}/c/{cx}_{cz}.bin'
            if not os.path.exists(p): cache[cx, cz] = None; return None
            h, d = las(p); A = lambda k, t: np.frombuffer(d, t, h['a'][k][2], h['a'][k][1]); pr, pc, pv = A('pr', '<u2'), A('pc', '<u2'), A('pv', '<i2').reshape(-1, 2) / S; P, M, ri, vi = [], [], 0, 0
            for i, m in enumerate(A('pm', 'u1')):
                rr = []
                for _ in range(pr[i]): rr.append(pv[vi:vi + pc[ri]] + [cx * CHUNK, cz * CHUNK]); vi += pc[ri]; ri += 1
                if len(rr[0]) > 2: P.append(Polygon(rr[0], [r for r in rr[1:] if len(r) > 2]).buffer(0)); M.append(int(m))
            pp = A('pp', '<i4').reshape(-1, 5) if h['a'].get('pp') else np.zeros((0, 5)); tr = A('tr', '<i4').reshape(-1, 5) if h['a'].get('tr') else np.zeros((0, 5)); q = np.vstack([pp[:, 1:3], tr[np.isin(tr[:, 0], (0, 1, 2, 3, 10))][:, 1:3]]) / S + [cx * CHUNK, cz * CHUNK]
            cache[cx, cz] = (STRtree(P), P, M, q)
        return cache[cx, cz]
    klara = list(FAST.values())
    for h in H:
        if h['id'] in INGEN or not (h.get('pyl') or h['id'] in PLATS): h['pyl'] = None; continue
        x0, z0, rot = h['pyl'][:3]; hand = h['id'] in PLATS
        if len(h['pyl']) > 3: rot -= math.pi / 2; x0, z0 = h['pyl'][5:7]   # körs om: börja från den ursprungliga platsen
        ux, uz = math.sin(rot), math.cos(rot); tx, tz = uz, -ux; bas = (x0, z0); rot0 = rot
        if hand: x0, z0 = PLATS[h['id']]
        if h['id'] in FAST: x, z = FAST[h['id']]; h['pyl'] = [x, z, round(rot0 + math.pi / 2, 3), round(float(dem(x, z)) - h['y'], 2), 1, *map(float, bas)]; continue
        best = None; dx, dz, nx, nz = h['door'][:4]; half = max(16, min(46, h['door'][4] * .95 + 6)) / 2 + 9
        for bredd in (1, .72):
            w, d = (13 if h['hp'] >= 11 else 10.4) * bredd, 3.4
            for a in np.arange(-16, 16.1, 2) if hand else np.arange(-130, 131, 4):
                for o in np.arange(-8, 8.1, 2) if hand else np.arange(-30, 11, 2):
                    x, z = x0 + tx * a + ux * o, z0 + tz * a + uz * o; k = math.hypot(a, o * 1.3) * (.5 if hand else .12)
                    if best and k >= best[0]: continue
                    F = Polygon([(x + ux * s * w / 2 + tx * t * d / 2, z + uz * s * w / 2 + tz * t * d / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); G = F.buffer(.7); c = mark(math.floor(x / CHUNK), math.floor(z / CHUNK))
                    if c is None: continue
                    X, Z = (x - dx) * nz - (z - dz) * nx, (x - dx) * nx + (z - dz) * nz
                    if abs(X) < half and -8 < Z < 27 or h.get('at') and not hand and math.hypot(x - h['at'][0], z - h['at'][1]) < 42: continue
                    yta = sum(KOST.get(c[2][i], 20) * min(1, c[1][i].intersection(G).area / 12) if KOST.get(c[2][i], 20) < 1e9 or c[1][i].intersection(G).area > .3 else 0 for i in c[0].query(G, predicate='intersects')); k += yta
                    if yta > 1e8 or best and k >= best[0]: continue
                    if len(hus.query(F.buffer(1.5), predicate='intersects')) or len(OT.query(F.buffer(1.5), predicate='intersects')) or len(BT.query(G, predicate='intersects')) or any(math.hypot(x - u, z - v) < 40 for u, v in klara): continue
                    q = c[3][np.hypot(c[3][:, 0] - x, c[3][:, 1] - z) < 12]; k += 5 * sum(G.contains(Point(*p)) for p in q)
                    if not best or k < best[0]: best = (k, x, z, bredd, F)
            if best and best[0] < 40: break
        if not best: print('ingen plats för', h['id']); h['pyl'] = None; continue
        k, x, z, bredd, F = best; klara.append((x, z)); y = [float(dem(*p)) for p in F.exterior.coords[:4]]
        h['pyl'] = [round(float(x), 1), round(float(z), 1), round(rot0 + math.pi / 2, 3), round(min(y) + .1 - h['y'], 2), bredd, *map(float, bas)]; print(f"{h['id']:14s} flyttad {math.hypot(x - bas[0], z - bas[1]):5.1f} m, kostnad {k:5.1f}, höjd {h['pyl'][3]:5.2f}, bredd {bredd}")
    json.dump(D, open(f'{OUT}/hotels.json', 'w'), separators=(',', ':'), ensure_ascii=False)


if __name__ == '__main__': main()
