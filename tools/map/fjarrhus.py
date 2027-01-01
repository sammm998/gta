"""Alla vanliga hus och träd långt bort, som enkla former. Syns från luften, från kullar och tak, där de riktiga kvarteren inte är laddade.
STAD=la NP=3 python fjarrhus.py  ->  public/{stad}/h/{X}_{Z}.bin (rutor om 4x4 kvarter = 2 km) och h.json.
Hus (störst först):  a = x, z (ruta 0..65535), y (dm + 500 m), riktning (varv/65536).  b = halva bredden, halva djupet, höjden, takets höjd (roten ur andel av 128, 128, 300, 25 m).  c = väggens färg, taktyp (1 = valmat, 2 = finns i far.bin).  d = takets färg, slump.
Träd (blandade):     t = x, z, y, slump.  u = höjd/40 m, kronans radie/16 m, färgton, palm."""
import sys, os, json, gzip, numpy as np, shapely; from multiprocessing import Pool
from config import *; from build_bin import Bin
N = 4; RUTA = 500 * N
T = dict(i4=np.int32, i2=np.int16, u1=np.uint8, u2=np.uint16, f4=np.float32, i1=np.int8, u4=np.uint32)
def las(f):
    b = gzip.decompress(open(f, 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); return h, {k: np.frombuffer(b, T[h['a'][k][0]], h['a'][k][2], 4 + n + h['a'][k][1]) for k in ('h', 'hb', 'hv', 'bb', 'bv', 'tr') if k in h['a']}
def rgb(h): return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
ST = json.load(open(f'{ROOT}/src/data/stilar.json')); KUL = [rgb(k) for k in ST['kulor']]; STIL = ST.get(STAD, [])
PLATT = [rgb(k) for k in dict(la='b9b6ae a8a49b d0cdc6 8f8c86 c4c0b6 d8d6d0 77746e', nyc='5d5a56 77736d 8f8c88 a9a6a0 4b4947 6a6763', vegas='cfcac0 bdb8ae d8d4cc c4bcae')[STAD].split()]
SNETT = [rgb(k) for k in dict(la='a8674a b5795a 96583f 7d756c 6a6560 8d8377 5f5a55 9a8f80 857b70', nyc='5a5652 6b645d 4f4c4a 7a6a5e 61544c', vegas='b08a6a a67e62 9d7a63 b59a80 8f7763 a88c74')[STAD].split()]
SAND = [rgb(k) for k in 'd9c3a5 cfb695 e0d0b8 c9ad8b d6c0a8 d3bd9f'.split()]; BUTIK = [rgb(k) for k in 'd8c8b0 cfcac0 d9d4c8 c6b294 b8b4aa'.split()]
# träd: höjd och kronans radie vid storlek 1, palm, hur stor del som tas med
TR = {0: (12, 1.9, 1, .6), 1: (11, 2.6, 1, .6), 2: (5.5, 3.2, 0, .3), 3: (8, 3.4, 0, .35), 10: (4.5, 2.4, 0, .2), 11: (12.3, 4.6, 0, .4), 12: (9.8, 4, 0, .4), 13: (13, 4.6, 0, .4), 14: (23, 2, 1, .7), 15: (9.2, 4.6, 0, .6), 16: (9, 4.8, 0, .6)}
if STAD == 'la': TR[13] = (10, 4.4, 0, .6)
SIL = dict(nyc=24, la=15).get(STAD, 1e9)
def block(cx, cz, X, Z):
    h, a = las(f'{OUT}/c/{cx}_{cz}.bin'); G = h['lo'] + a['h'].reshape(51, 51) * .02; ox, oz = (cx - X * N) * 500., (cz - Z * N) * 500.
    def mark(x, z): return G[np.clip((z / 10).round().astype(int), 0, 50), np.clip((x / 10).round().astype(int), 0, 50)]
    rows, polys = [], []; o = 0; r = np.random.default_rng((cx * 7919 + cz * 104729) & 0x7fffffff)
    if 'hb' in a:
        hv = a['hv'].reshape(-1, 2) * .02
        for q in a['hb'].reshape(-1, 15):
            n = int(q[10:10 + q[9]].sum()); p = hv[o:o + q[10]]; o += n
            if len(p) < 3: continue
            s = STIL[q[0]]; w = KUL[q[1]] if q[1] and s['mode'] != 2 else rgb(s['wall'])
            if s['mode'] == 2: w = [int(i * .45 + j * .55 + 18) for i, j in zip(w, rgb(s['glass']))]
            form = q[5] & 7; rows.append((q[3] / 10 - (q[6] / 20 if form == 4 and q[6] > 150 else 0), q[6] / 10 if form in (1, 2, 3) else 0, form, q[2] & 255, w)); polys.append(shapely.Polygon(p))
    elif 'bb' in a:
        bv = a['bv'].reshape(-1, 2) * .02
        for q in a['bb'].reshape(-1, 10):
            n = int(q[5:5 + q[4]].sum()); p = bv[o:o + q[5]]; o += n
            if len(p) < 3 or q[0] in (9, 11): continue
            f = q[3]; rows.append((q[1] / 10 + (1.6 if q[0] == 0 else 0), 1.6 if q[0] == 0 else 0, 2 if q[0] == 0 else 0, f, (SAND if q[0] < 2 else BUTIK)[f % (6 if q[0] < 2 else 5)])); polys.append(shapely.Polygon(p))
    A, B, C, D = [], [], [], []
    if polys:
        P = np.array(polys); ar = shapely.area(P); E = shapely.oriented_envelope(P); ok = (ar > 42) & (shapely.get_num_coordinates(E) == 5); H = np.array([x[0] for x in rows]); ok &= H > 2.6
        for i in np.flatnonzero(ok):
            e = np.asarray(E[i].exterior.coords)[:4]; u, v = e[1] - e[0], e[2] - e[1]; L, W = np.hypot(*u), np.hypot(*v)
            if L < W: u, v, L, W = v, u, W, L
            k = min(1., (ar[i] / max(L * W, 1e-6))) ** .5; L *= k; W *= k; m = e.mean(0); hh, th, form, fro, w = rows[i]
            if not (0 <= m[0] <= 500 and 0 <= m[1] <= 500): m = np.clip(m, 0, 499.9)
            y = mark(np.array([m[0]]), np.array([m[1]]))[0]; an = np.arctan2(u[1], u[0]) % (2 * np.pi); flat = th < .6
            A.append([(m[0] + ox) / RUTA * 65535, (m[1] + oz) / RUTA * 65535, (y + 500) * 10, an / (2 * np.pi) * 65535]); B.append([(min(L / 2, 127) / 128) ** .5 * 255, (min(W / 2, 127) / 128) ** .5 * 255, (min(hh, 299) / 300) ** .5 * 255, 0 if flat else (min(th, hh * .6, 25) / 25) ** .5 * 255])
            C.append([*w, (1 if form in (1, 3) else 0) + (2 if hh >= SIL and ar[i] * hh >= 4000 * (.4 if hh > 90 else 1) and ar[i] >= 90 else 0)]); D.append([*((PLATT if flat else SNETT)[fro * 7 % (len(PLATT) if flat else len(SNETT))]), fro])
    TA, TB = [], []
    if 'tr' in a and (h['urban'] or STAD != 'vegas'):
        t = a['tr'].reshape(-1, 5)
        for k, (hh, rr, palm, del_) in TR.items():
            q = t[t[:, 0] == k]; q = q[r.random(len(q)) < del_]
            if not len(q): continue
            x, z, s = q[:, 1] * .02, q[:, 2] * .02, q[:, 3] / 100 * r.uniform(.85, 1.15, len(q)); f = 1.3 if not palm else 1.1
            TA.append(np.stack([(x + ox) / RUTA * 65535, (z + oz) / RUTA * 65535, (mark(x, z) + 500) * 10, r.random(len(q)) * 65535], 1)); TB.append(np.stack([hh * s / 40 * 255, rr * s * f / 16 * 255, r.random(len(q)) * 255, np.full(len(q), palm * 255)], 1))
    return [np.array(v, float).reshape(-1, 4) for v in (A, B, C, D)], [np.concatenate(v) if v else np.zeros((0, 4)) for v in (TA, TB)]
def ruta(k):
    X, Z, L = k; R = [block(cx, cz, X, Z) for cx, cz in L]; A, B, C, D = (np.concatenate([r[0][i] for r in R]) for i in range(4)); TA, TB = (np.concatenate([r[1][i] for r in R]) for i in range(2)); q = Bin(); f = f'{OUT}/h/{X}_{Z}.bin'
    if len(A) + len(TA) < 20: return None
    s = np.argsort(-(B[:, 0] * B[:, 1]) ** 2 * B[:, 2] ** 2, kind='stable'); p = np.random.default_rng(5).permutation(len(TA)); i16 = lambda v: np.round(v).clip(0, 65535).astype(np.uint16).ravel(); i8 = lambda v: np.round(v).clip(0, 255).astype(np.uint8).ravel()
    q.put('a', i16(A[s])); q.put('b', i8(B[s])); q.put('c', i8(C[s])); q.put('d', i8(D[s])); q.put('t', i16(TA[p])); q.put('u', i8(TB[p])); q.save(f); return [X, Z, len(A), len(TA), os.path.getsize(f)]
if __name__ == '__main__':
    K = {}
    for f in os.listdir(f'{OUT}/c'): cx, cz = map(int, f[:-4].split('_')); K.setdefault((cx // N, cz // N), []).append((cx, cz))
    os.makedirs(f'{OUT}/h', exist_ok=True); [os.remove(f'{OUT}/h/{f}') for f in os.listdir(f'{OUT}/h')]
    with Pool(int(os.environ.get('NP', 3))) as P: R = [r for r in P.imap(ruta, [(x, z, sorted(L)) for (x, z), L in sorted(K.items())], 4) if r]
    R.sort(); json.dump(dict(n=N, r=[r[:4] for r in R]), open(f'{OUT}/h.json', 'w'), separators=(',', ':')); print(len(R), 'rutor,', sum(r[2] for r in R), 'hus,', sum(r[3] for r in R), 'träd,', round(sum(r[4] for r in R) / 1e6, 1), 'MB')
