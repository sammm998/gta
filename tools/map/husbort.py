"""Tar bort kartans hus där ett landmärke står, utan att bygga om kvarteret: python tools/map/husbort.py "x,z;x,z". Varje punkt ligger i huset som ska bort. Butiksdörrar i husen tas också bort (läggs i auto_bort.json).
Kör sedan NP=3 python fjarrhus.py i tools/map (husen på håll). Byggs kvarteret om med build.py försvinner husen av sig själva om de står i LM i hotels.py."""
import gzip, json, math, os, sys
import numpy as np
from shapely.geometry import Point, Polygon
from config import *
from efterbygg import las, skriv
OUT = f'{ROOT}/public/{STAD if STAD in ("nyc", "la") else "world"}'
S = 50; STOR = STAD in ("nyc", "la")


def main():
    bort = []
    for q in sys.argv[1].split(';'):
        x, z = map(float, q.split(',')); cx, cz = math.floor(x / CHUNK), math.floor(z / CHUNK); hittat = False
        for ax in (0, -1, 1):
            for az in (0, -1, 1):
                p = f'{OUT}/c/{cx + ax}_{cz + az}.bin'
                if hittat or not os.path.exists(p): continue
                h, d = las(p); d = bytearray(d)
                if 'bb' not in h['a']: continue
                (_, ob, nb), (_, ov, nv) = h['a']['bb'], h['a']['bv']; bb = np.frombuffer(bytes(d), '<i4', nb, ob).reshape(-1, 10); bv = np.frombuffer(bytes(d), '<i2', nv, ov).reshape(-1, 2); i = 0; kb, kv = [], []
                for r in bb.tolist():
                    m = sum(r[5:5 + r[4]]); g = Polygon(bv[i:i + r[5]] / S + [(cx + ax) * CHUNK, (cz + az) * CHUNK])
                    if not hittat and g.contains(Point(x, z)): hittat = True; bort.append(g); print(os.path.basename(p), 'tar bort hus', r[:5], round(g.area), 'm2')
                    else: kb.append(r); kv.append(bv[i:i + m])
                    i += m
                if hittat: kb = np.array(kb, '<i4').ravel(); kv = np.vstack(kv).astype('<i2').ravel(); d[ob:ob + kb.nbytes] = kb.tobytes(); d[ov:ov + kv.nbytes] = kv.tobytes(); h['a']['bb'] = ['i4', ob, int(kb.size)]; h['a']['bv'] = ['i2', ov, int(kv.size)]; skriv(p, h, bytes(d))
        if not hittat: print('inget hus vid', q)
    b = np.frombuffer(gzip.decompress(open(f'{OUT}/auto.bin', 'rb').read()), '<i4').reshape(-1, 9); k = np.array([not any(g.distance(Point(r[0] / 100, r[1] / 100)) < 1.5 for g in bort) for r in b]); J = json.load(open(f'{OUT}/auto.json'))
    if not k.all():
        B = f'{ROOT}/tools/map/auto_bort{"_" + STAD if STOR else ""}.json'; X = json.load(open(B)) if os.path.exists(B) else []; X += [[round(r[0] / 100), round(r[1] / 100)] for r in b[~k].tolist()]; json.dump(X, open(B, 'w')); J['n'] = int(k.sum())
        open(f'{OUT}/auto.bin', 'wb').write(gzip.compress(b[k].tobytes(), 9, mtime=0)); json.dump(J, open(f'{OUT}/auto.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    print('butiksdörrar bort:', int((~k).sum()))


if __name__ == '__main__': main()
