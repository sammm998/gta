"""Snabb förhandsbild av bilar ur data/cache/car: python tools/assets/look_car.py ut.png namn ... (sned framifrån, sidan, sned bakifrån, rakt framifrån). SKALA=70 för långa och höga fordon."""
import sys, os, gzip, json, numpy as np; from PIL import Image; from numba import njit
T = dict(f4=np.float32, u1=np.uint8, u2=np.uint16, u4=np.uint32)
def read(n): b = gzip.open(f'data/cache/car/{n}.bin').read(); k = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + k]); return h, {q: np.frombuffer(b, T[t], c, 4 + k + o) for q, (t, o, c) in h['a'].items()}
COL = np.array([(.75, .28, .01), (.02, .025, .03), (.02, .02, .022), (.7, .7, .72), (0, 0, 0), (.9, .9, .85), (.6, .01, .01), (.8, .3, .02), (.03, .03, .03), (.35, .36, .38), (.06, .055, .05), (.7, .7, .6), (.03, .03, .035), (.015, .015, .016), (.8, .8, .8), (.2, .2, .7), (.6, .02, .01), (.16, .08, .05), (.05, .1, .15), (.8, .8, .8), (.01, .01, .01), (.2, .1, .04), (.8, .8, .8), (.8, .8, .6), (.7, .7, .7)])
GL = np.array([.9, 1., .15, 1., 0, .6, .6, .5, .05, .8, .1, .3, .9, .2, .6, .5, .4, .2, .6, .6, .02, .5, .3, .3, .3])
@njit(cache=True)
def draw(P, N, F, m, w, h, sc, ya, pt, cx, cy, COL, GL):
    cs, sn, cp, sp = np.cos(ya), np.sin(ya), np.cos(pt), np.sin(pt); n = len(P); X = P[:, 0] * cs - P[:, 2] * sn; Z0 = P[:, 0] * sn + P[:, 2] * cs; Y = P[:, 1] * cp - Z0 * sp; Z = Z0 * cp + P[:, 1] * sp; x = cx + X * sc; y = cy - Y * sc; z = np.full((h, w), -1e9); o = np.zeros((h, w, 3)) + .55
    for t in range(len(F)):
        a, b, c = F[t]; D = (x[b] - x[a]) * (y[c] - y[a]) - (x[c] - x[a]) * (y[b] - y[a])
        if D >= -1e-9: continue
        for j in range(max(0, int(min(y[a], y[b], y[c]))), min(h - 1, int(max(y[a], y[b], y[c])) + 1) + 1):
            for i in range(max(0, int(min(x[a], x[b], x[c]))), min(w - 1, int(max(x[a], x[b], x[c])) + 1) + 1):
                l1 = ((i - x[a]) * (y[c] - y[a]) - (x[c] - x[a]) * (j - y[a])) / D; l2 = ((x[b] - x[a]) * (j - y[a]) - (i - x[a]) * (y[b] - y[a])) / D; l0 = 1 - l1 - l2
                if l0 < 0 or l1 < 0 or l2 < 0: continue
                q = Z[a] * l0 + Z[b] * l1 + Z[c] * l2
                if q <= z[j, i]: continue
                z[j, i] = q; p = N[a] * l0 + N[b] * l1 + N[c] * l2; p = p / (np.sqrt((p * p).sum()) + 1e-9); nx = p[0] * cs - p[2] * sn; q0 = p[0] * sn + p[2] * cs; ny = p[1] * cp - q0 * sp; nz = q0 * cp + p[1] * sp; k = m[t]; up = p[1]; li = .42 + .38 * max(0., up) + .55 * max(0., nx * -.45 + ny * .6 + nz * .66)
                ry = 2 * nz * ny; rx = 2 * nz * nx; fr = .05 + .95 * (1 - max(0., nz)) ** 5; e = (1.1 if ry > .12 else .12 + max(0., ry) * 4) if ry > 0 else .10 + .1 * max(0., -ry); e += 1.6 * np.exp(-((ry - .62) ** 2) * 60) * np.exp(-rx * rx * 1.5)
                met = .8 if k == 3 or k == 9 else 0.
                for d in range(3): o[j, i, d] = min(1., max(0., COL[k, d] * li * (1 - met) + e * GL[k] * (fr * .9 + .03 + met * COL[k, d]))) ** (1 / 2.2)
    return o
def full(n):
    h, a = read(n); P, N, F, m = a['P'].reshape(-1, 3).astype(float), a['N'].reshape(-1, 3).astype(float), a['F'].reshape(-1, 3).astype(np.int64), a['m'].astype(np.int64); M = h['meta']; Ps, Ns, Fs, ms = [P], [N], [F], [m]; o = len(P)
    if M.get('wheel'):
        _, w = read(M['wheel']); wP, wN, wF, wm = w['P'].reshape(-1, 3).astype(float), w['N'].reshape(-1, 3).astype(float), w['F'].reshape(-1, 3).astype(np.int64), w['m'].astype(np.int64)
        for z in (M['axf'], M['axr']):
            for s in (1, -1): q = wP * [s, 1, s]; Ps.append(q + [s * M['track'] / 2, M['tyre'], z]); Ns.append(wN * [s, 1, s]); Fs.append(wF + o); ms.append(wm); o += len(wP)
    return np.concatenate(Ps), np.concatenate(Ns), np.concatenate(Fs), np.concatenate(ms)
if __name__ == '__main__':
    rows = []
    for n in sys.argv[2:]: a = full(n); W, H = 620, 300; q = float(os.environ.get('SKALA', 118)); rows.append(np.concatenate([draw(*a, W, H, q, y, p, W / 2, cy + (118 - q) * .5, COL, GL) for y, p, cy in ((-.62, .20, 200), (-np.pi / 2, .02, 210), (np.pi - .62, .24, 200), (0, .06, 205))], 1))
    Image.fromarray((np.concatenate(rows, 0) * 255).astype(np.uint8)).save(sys.argv[1])
