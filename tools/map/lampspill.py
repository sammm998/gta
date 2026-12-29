"""Gatlyktor som lyser in i kvarteret bredvid. Varje kvarter räknar ut sitt eget ljus; utan den här listan klipps ljuset av längs en rak linje vid kanten (mitt på the Strip vid x = 0).
  python tools/map/lampspill.py            # läser public/world/c/*.bin, skriver public/world/lamps.bin. Kör efter build.py och efterbygg.py.
Rad (int16): kvarter x, z, läge x, z i decimeter räknat från det kvarterets hörn, sort (0 trottoarlampa, 1 lykta på the Strip, 2 varm, 3 vit; +4 = hög dubbel stolpe; 8 trafikljus).
"""
import glob, gzip, json, math, os
import numpy as np
from config import *
OUT = f'{ROOT}/public/world'; S = 50


def main():
    ut, antal = [], 0
    for p in glob.glob(f'{OUT}/c/*.bin'):
        cx, cz = map(int, os.path.basename(p)[:-4].split('_')); b = gzip.decompress(open(p, 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n])
        if 'pp' not in h['a']: continue
        _, o, m = h['a']['pp']; pp = np.frombuffer(b, '<i4', m, 4 + n + o).reshape(-1, 5); strip = bool(h.get('strip'))
        for t, x, z, r, v in pp[pp[:, 0] <= 2].tolist():
            x, z, a = x / S, z / S, r / 65535 * math.tau; antal += 1
            if t == 2: x, z, k, R = x + math.sin(a + math.pi) * 2 - math.cos(a) * 3, z + math.cos(a + math.pi) * 2 + math.sin(a) * 3, 8, 38
            elif v == 1 and t == 0: k, R = 0, 24
            else: g = 3.4 if t == 1 else 2.3; x += math.sin(a) * g; z += math.cos(a) * g; k = (1 if strip else 2 if (cx * 7 + cz * 13) & 3 == 0 else 3) + (4 if t == 1 else 0); R = 50 if t == 1 else 44 if strip else 38
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    X, Z = x - dx * 500, z - dz * 500
                    if (dx or dz) and max(0, -X, X - 500) ** 2 + max(0, -Z, Z - 500) ** 2 < (R - 3) ** 2: ut.append((cx + dx, cz + dz, round(X * 10), round(Z * 10), k))
    q = np.array(sorted(ut), '<i2'); d = gzip.compress(q.T.tobytes(), 9, mtime=0); open(f'{OUT}/lamps.bin', 'wb').write(d); print(antal, 'lampor,', len(q), 'som lyser över en kant,', len(d) // 1024, 'kB')


main()
