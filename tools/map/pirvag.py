"""Santa Monica-piren: rampen från Ocean Avenue går jämnt ner till däcket, och gångarna och vägen på piren ligger på däcket.
Kartan lägger varje gång på piren ett lager högre än piren själv, så de hängde som gångbroar sex meter upp i luften. Kör med STAD=la efter build.py (kvarteren -30_20 och -29_20) och efter walk.py. Kan köras flera gånger."""
import gzip, json
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from config import *
from efterbygg import las, skriv
OUT = f'{ROOT}/public/la'
S = 50; DACK = 6.46; A, E = np.array([-14447.0, 10034.7]), np.array([-14552.8, 10139.2]); LR = float(np.hypot(*(E - A))); U = (E - A) / LR
TY = {'u1': np.uint8, 'i1': np.int8, 'u2': np.uint16, 'i2': np.int16, 'u4': np.uint32, 'i4': np.int32, 'f4': np.float32}
PIR = Polygon([q for q in json.load(open(f'{OUT}/hotels.json'))['landmarks'] if q['id'] == 'pier'][0]['p']).buffer(.6)


def hojd(x, z):
    """Höjden på rampen eller däcket, None någon annanstans."""
    d = np.array([x, z]) - A; s, t = float(d @ U), abs(float(d[0] * U[1] - d[1] * U[0]))
    if t < 9 and -.5 <= s <= LR:   # 21 m vid Ocean Avenue, rakt ner
        k = min(1, max(0, s / LR)); return 21.0 + (DACK - 21.0) * float(k)
    return DACK if PIR.contains(Point(x, z)) else None


def arr(h, d, k): t, o, n = h['a'][k]; return np.frombuffer(d, TY[t], n, o).copy()
def lagg(h, d, k, a): t, o, n = h['a'][k]; a = np.asarray(a, TY[t]).ravel(); assert a.size <= n; d[o:o + a.nbytes] = a.tobytes(); h['a'][k] = [t, o, int(a.size)]


for c in ('-30_20', '-29_20'):
    p = f'{OUT}/c/{c}.bin'; h, d = las(p); d = bytearray(d); cx, cz = map(int, c.split('_')); lo = h['lo']; bort = 0
    for hk, vk, w, vt in (('db', 'dv', 4, 0), ('fb', 'fv', 3, 1)):
        if hk not in h['a']: continue
        b, v = arr(h, d, hk).reshape(-1, w), arr(h, d, vk).reshape(-1, 3); k = 0; B, V = [], []
        for r in b.tolist():
            q = v[k:k + r[2]].astype(float); k += r[2]; P = q[:, :2] / S + [cx * CHUNK, cz * CHUNK]; y = lo + q[:, 2] / S; g = LineString(P); Y = [hojd(*a) for a in P]; ramp = all(t is not None for t in Y) and max(Y) > DACK + .2 and g.length > 20
            if ramp: q[:, 2] = np.round((np.array(Y) - lo) * S); B.append(r); V.append(q); continue
            # på däcket: pirens egen form är golvet, och trapporna till luften försvinner
            if g.distance(PIR) < 34 and (g.within(PIR) or y.max() > 12.3 or abs(y[0] - y[-1]) < .3 and vt and r[0] == 2): bort += 1; continue
            B.append(r); V.append(q)
        lagg(h, d, hk, B); lagg(h, d, vk, np.round(np.vstack(V)) if V else np.zeros(0))
    # träd som växer rakt upp genom rampen
    t, o, m = h['a']['tr']; T = np.frombuffer(bytes(d), '<i4', m, o).reshape(-1, 5); X = T[:, 1:3] / S + [cx * CHUNK, cz * CHUNK] - A; l = X @ U; av = np.abs(X[:, 0] * U[1] - X[:, 1] * U[0]); k = (av < 9.5) & (l > -9) & (l < LR); kvar = T[~k].astype('<i4'); d[o:o + kvar.nbytes] = kvar.tobytes(); h['a']['tr'] = ['i4', o, int(kvar.size)]
    skriv(p, h, bytes(d)); print(c, 'broar och trappor bort:', bort, 'träd bort:', int(k.sum()))
p = f'{OUT}/nav.bin'; h, d = las(p); d = bytearray(d); e, off, P, py, nx, ny = (arr(h, d, k) for k in ('e', 'off', 'p', 'py', 'nx', 'ny')); e = e.reshape(-1, 6); P = P.reshape(-1, 2) / 10; nx = nx.reshape(-1, 2); n = 0
for i in np.where([h['names'][j] == 'Santa Monica Pier' for j in e[:, 4]] | np.isin(np.arange(len(e)), np.unique(np.searchsorted(off, np.where((P[:, 0] > -14900) & (P[:, 0] < -14477) & (P[:, 1] > 10098) & (P[:, 1] < 10462))[0], 'right') - 1)))[0]:
    g = P[off[i]:off[i + 1]]; Y = [hojd(*a) for a in g]
    if any(t is None for t in Y) or h['names'][e[i][4]] != 'Santa Monica Pier' and not (e[i][2] & 31) == 13: continue
    py[off[i]:off[i + 1]] = np.round(np.array(Y) * 20); ny[e[i][0]], ny[e[i][1]] = Y[0], Y[-1]; n += 1
lagg(h, d, 'py', py); lagg(h, d, 'ny', ny); skriv(p, h, bytes(d)); print('gator på piren:', n)
m = 0
for cx in (-15,):
    p = f'{OUT}/walk/{cx}_10.bin'; h, d = las(p); d = bytearray(d); q = arr(h, d, 'p').reshape(-1, 3)
    for v in q:
        x, z, y = v[0] / 20 + cx * 1000, v[1] / 20 + 10000, v[2] / 20; t = hojd(x, z); near = PIR.distance(Point(x, z)) < 34
        if t is not None and (y > 6 or t > DACK): v[2] = round(t * 20); m += 1
        elif near and y > 12.3: v[2] = round(6.3 * 20); m += 1
    lagg(h, d, 'p', q); skriv(p, h, bytes(d))
print('gångnätets punkter:', m)
