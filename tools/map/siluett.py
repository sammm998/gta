"""Stadens siluett: de höga husen långt bort, dit de riktiga kvarteren inte räcker. Läser husen ur de färdiga kvarteren så att färg och form är samma.
STAD=nyc python siluett.py [lägsta höjd]  ->  public/{stad}/far.bin.  Rad: blockets x och z, stil, färg, frö, höjd (dm), lägsta höjd (dm), takform, takhöjd (dm), antal hörn. Hörn: dm från blockets hörn."""
import sys, os, json, gzip, numpy as np, shapely; from shapely.geometry import Polygon
from config import *; from build_bin import Bin
def las(f):
    b = gzip.decompress(open(f, 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); T = dict(i4=np.int32, i2=np.int16); return {k: np.frombuffer(b, T[h['a'][k][0]], h['a'][k][2], 4 + n + h['a'][k][1]) for k in ('hb', 'hv') if k in h['a']}
if __name__ == '__main__':
    lim = float(sys.argv[1]) if len(sys.argv) > 1 else dict(nyc=24, la=15)[STAD]; R, V = [], []; alla = 0
    for f in sorted(os.listdir(f'{OUT}/c')):
        cx, cz = map(int, f[:-4].split('_')); a = las(f'{OUT}/c/{f}')
        if 'hb' not in a: continue
        hb = a['hb'].reshape(-1, 15); hv = a['hv'].reshape(-1, 2) / 50.; o = 0
        for r in hb:
            n = int(r[10:10 + r[9]].sum()); q = hv[o:o + r[10]]; o += n; h, mh = r[3] / 10, r[4] / 10; alla += 1
            if h < lim or h - mh < 3 or len(q) < 3: continue
            p = Polygon(q); p = p if p.is_valid else p.buffer(0)
            if p.is_empty or p.geom_type != 'Polygon' or p.area < (90 if h < 60 else 25) or p.area * (h - mh) < 4000 * (.4 if h > 90 else 1): continue
            s = p.simplify(1.2 if p.area < 1500 else 2); s = s if s.geom_type == 'Polygon' and s.is_valid and len(s.exterior.coords) > 3 else p; s = shapely.geometry.polygon.orient(s, 1.0)
            if len(s.exterior.coords) > 14: s = shapely.geometry.polygon.orient(s.simplify(3.5), 1.0)
            c = np.round(np.asarray(s.exterior.coords)[:-1] * 10).clip(-32000, 32000).astype(np.int16); R.append([cx, cz, r[0], r[1], r[2] & 255, r[3], r[4], r[5], r[6], len(c)]); V.append(c)
    # delar som börjar högt upp men vars stöd är för smalt för siluetten skulle sväva i luften: de dras ner till det som finns under dem
    P = [Polygon(v / 10. + [r[0] * 500., r[1] * 500.]).buffer(0) for r, v in zip(R, V)]; T = shapely.STRtree(P); sv = 0
    for i in sorted((i for i, r in enumerate(R) if r[6] > 15), key=lambda i: R[i][6]):
        r = R[i]; und = [R[k] for k in T.query(P[i], predicate='intersects') if k != i and R[k][6] < r[6] - 10 and P[k].intersection(P[i]).area > .15 * P[i].area]
        if any(o[5] >= r[6] - 20 for o in und): continue
        sv += 1; r = list(r); r[6] = int(max([min(o[5], r[6]) for o in und] or [0])); R[i] = r
    print('utan stöd', sv)
    b = Bin(); b.put('s', np.array(R, np.int16)); b.put('p', np.concatenate(V)); b.save(f'{OUT}/far.bin'); print(alla, 'hus,', len(R), 'i siluetten,', sum(map(len, V)), 'hörn', round(os.path.getsize(f'{OUT}/far.bin') / 1e6, 2), 'MB')
