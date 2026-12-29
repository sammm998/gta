"""Bilar ur kurvor. Karossen är ett skal av tvärsnitt längs bilen; fönster, dörrar, lyktor, grill och hjulhus skärs ut med exakta kanter.
Koordinater: x = vänster, y = upp, z = framåt, marken y = 0. Kör: python tools/assets/car.py [namn ...] -> data/cache/car/*.bin"""
import sys, os, json, gzip, struct, numpy as np, shapely, shapely.geometry as sg; from scipy.interpolate import PchipInterpolator
MAT = dict(paint=0, glass=1, trim=2, chrome=3, gap=4, head=5, tail=6, amber=7, tyre=8, rim=9, inner=10, plate=11, paint2=12, grille=13, rev=14, bar=15, brake=16, seat=17, screen=18, badge=19, under=20, wood=21, text=22, topper=23, white=24)
class Mesh:
    """P läge, N normal, A = (v, båglängd, lokalt u, lokalt v, kantavstånd), F trianglar, m material, g grupp (0 kaross, 1 förardörr)"""
    def __init__(s, P, N, A, F, m, g=None): s.P, s.N, s.A, s.F, s.m = np.asarray(P, float), np.asarray(N, float), np.asarray(A, float), np.asarray(F, int), np.asarray(m, int); s.g = np.zeros(len(s.F), int) if g is None else np.asarray(g, int)
    def copy(s): return Mesh(s.P.copy(), s.N.copy(), s.A.copy(), s.F.copy(), s.m.copy(), s.g.copy())
    def sub(s, k): u, i = np.unique(s.F[k], return_inverse=True); return Mesh(s.P[u], s.N[u], s.A[u], i.reshape(-1, 3), s.m[k], s.g[k])
    def mirror(s): q = s.copy(); q.P[:, 0] *= -1; q.N[:, 0] *= -1; q.F = q.F[:, ::-1]; return q
    def mean(s, a): return a[s.F].mean(1)
def join(ms):
    ms = [m for m in ms if len(m.F)]; o = np.cumsum([0] + [len(m.P) for m in ms]); return Mesh(np.concatenate([m.P for m in ms]), np.concatenate([m.N for m in ms]), np.concatenate([m.A for m in ms]), np.concatenate([m.F + o[i] for i, m in enumerate(ms)]), np.concatenate([m.m for m in ms]), np.concatenate([m.g for m in ms]))
def split(M, d, sel=None, eps=.0012):
    """Skär nätet längs d = 0 i valda trianglar. Ger mask för trianglar på insidan (d < 0)."""
    d = np.where(np.abs(d) < eps, 0, d); f = d[M.F]; cut = (f.min(1) < 0) & (f.max(1) > 0); sel = np.ones(len(M.F), bool) if sel is None else sel; cut &= sel; keep = np.where(~cut)[0]
    nP, nN, nA, nd, F2, src, e = [], [], [], [], [], [], {}; base = len(M.P)
    def x(a, b):
        k = (a, b) if a < b else (b, a); i = e.get(k)
        if i is None: t = d[k[0]] / (d[k[0]] - d[k[1]]); i = e[k] = base + len(nP); nP.append(M.P[k[0]] * (1 - t) + M.P[k[1]] * t); n = M.N[k[0]] * (1 - t) + M.N[k[1]] * t; nN.append(n / (np.linalg.norm(n) + 1e-9)); nA.append(M.A[k[0]] * (1 - t) + M.A[k[1]] * t)
        return i
    for i in np.where(cut)[0]:
        t = [int(v) for v in M.F[i]]; s = [np.sign(d[v]) for v in t]
        if 0 in s: k = s.index(0); a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; p = x(b, c); F2 += [(a, b, p), (a, p, c)]; src += [i, i]
        else: k = next(j for j in range(3) if s[j] != s[(j + 1) % 3] and s[j] != s[(j + 2) % 3]); a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]; p, q = x(a, b), x(a, c); F2 += [(a, p, q), (p, b, c), (p, c, q)]; src += [i] * 3
    if nP: M.P = np.vstack([M.P, nP]); M.N = np.vstack([M.N, nN]); M.A = np.vstack([M.A, nA]); d = np.concatenate([d, np.zeros(len(nP))])
    if F2: idx = np.concatenate([keep, src]).astype(int); M.F = np.vstack([M.F[keep], F2]); M.m = M.m[idx]; M.g = M.g[idx]; sel = sel[idx]
    return (d[M.F].mean(1) < 0) & sel
def sdf(poly, X): p = shapely.points(np.asarray(X)); return np.where(shapely.contains(poly, p), -1, 1) * shapely.distance(shapely.boundary(poly), p)
def chaikin(p, n=2):
    p = np.asarray(p, float)
    for _ in range(n): p = np.vstack([p[:1], np.stack([p[:-1] * .75 + p[1:] * .25, p[:-1] * .25 + p[1:] * .75], 1).reshape(-1, p.shape[1]), p[-1:]]) if len(p) > 2 else p
    return p
def band(M, f, line, hw, sel, mat):
    """Smal springa längs en linje: skär på båda sidor och i ändarna."""
    for a, b in zip(line[:-1], line[1:]):
        L = np.linalg.norm(b - a); t = (b - a) / L; n = np.array([-t[1], t[0]]); U = lambda: f(M) - a
        rng = lambda v, lo, hi: (v[M.F].min(1) < hi) & (v[M.F].max(1) > lo)
        near = lambda: sel(M) & rng(U() @ n, -hw, hw) & rng(U() @ t, 0, L); e = 1e-4
        k = split(M, U() @ n - hw, near(), e); k = split(M, -(U() @ n) - hw, k, e); k = split(M, -(U() @ t) - hw * .8, k, e); k = split(M, U() @ t - L - hw * .8, k, e); M.m[k] = mat
def rnd(p, r): return p.buffer(-r).buffer(2 * r).buffer(-r) if r else p
def crv(k): k = sorted(k); z = np.array([a for a, _ in k], float); y = np.array([b for _, b in k], float); f = PchipInterpolator(z, y); return lambda q: f(np.clip(q, z[0], z[-1]))
# ---- små delar
def raw(P, N, F, mat, A=None, g=0): P = np.asarray(P, float); return Mesh(P, N, np.zeros((len(P), 5)) if A is None else A, F, np.full(len(F), MAT[mat] if isinstance(mat, str) else mat), np.full(len(F), g))
def rot(ax, a): c, s = np.cos(a), np.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
def place(M, at=(0, 0, 0), R=None):
    if R is not None: M.P = M.P @ R.T; M.N = M.N @ R.T
    M.P = M.P + np.asarray(at); return M
def rbox(at, size, r, mat, n=3, R=None, g=0, taper=None, bow=0):
    """Avrundad låda. taper = (sx, sz) skala i toppen."""
    P, N, F, A = [], [], [], []; h = np.asarray(size, float) / 2; r = min(r, *h) * .999
    for ax in range(3):
        for s in (1, -1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; e = lambda H: np.concatenate([[-H], -H + r * (1 - np.cos(np.linspace(0, np.pi / 2, n + 1)[1:])), H - r * (1 - np.cos(np.linspace(np.pi / 2, 0, n + 1)[:-1])), [H]]); U, Vv = e(h[u]), e(h[v]); b = len(P)
            for a in U:
                for c in Vv: q = np.zeros(3); q[ax] = s * h[ax]; q[u] = a; q[v] = c; i = np.clip(q, -h + r, h - r); w = q - i; w /= np.linalg.norm(w) + 1e-9; P.append(i + w * r); N.append(w); A.append([0, 0, a, c, 0])
            k = len(Vv)
            for i in range(len(U) - 1):
                for j in range(k - 1): q = b + i * k + j; t = [(q, q + k, q + k + 1), (q, q + k + 1, q + 1)]; F += t if s > 0 else [x[::-1] for x in t]
    P = np.array(P); N = np.array(N)
    if taper: t = (P[:, 1] / size[1] + .5)[:, None]; P[:, [0, 2]] *= 1 + (np.array(taper) - 1) * t
    if bow: P[:, 2] += bow * (1 - (P[:, 0] / h[0]) ** 2)
    return place(raw(P, N, F, mat, np.array(A), g), at, R)
def lathe(p, seg, mat, at=(0, 0, 0), R=None, a0=0, a1=2 * np.pi, g=0):
    """Rotationskropp runt x-axeln. p = [(radie, x)]; ordningen avgör vilken sida som är ute."""
    p = np.asarray(p, float); t = np.linspace(a0, a1, seg + 1); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; P, N, A = [], [], []; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for i, (r, x) in enumerate(p):
        for w in t: P.append((x, r * np.cos(w), r * np.sin(w))); N.append((-d[i, 0], d[i, 1] * np.cos(w), d[i, 1] * np.sin(w))); A.append((0, 0, w * .35, L[i], r))
    k = seg + 1; F = [f for i in range(len(p) - 1) for j in range(seg) for f in ((i * k + j, i * k + j + 1, i * k + j + k + 1), (i * k + j, i * k + j + k + 1, i * k + j + k))]; M = raw(P, N, F, mat, np.array(A), g); fn = np.cross(M.P[M.F[:, 1]] - M.P[M.F[:, 0]], M.P[M.F[:, 2]] - M.P[M.F[:, 0]])
    if (fn * M.N[M.F].mean(1)).sum() < 0: M.F = M.F[:, ::-1]
    return place(M, at, R)
def tube(pts, r, mat, seg=8, g=0, closed=False):
    pts = np.asarray(pts, float); n = len(pts); P, N, F = [], [], []; up = np.array([0, 1., .01])
    for i in range(n):
        t = pts[(i + 1) % n if closed else min(i + 1, n - 1)] - pts[(i - 1) % n if closed else max(i - 1, 0)]; t /= np.linalg.norm(t) + 1e-9; u = np.cross(t, up if abs(t @ up) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(t, u); rr = r[i] if hasattr(r, '__len__') else r
        for a in np.linspace(0, 2 * np.pi, seg + 1): q = u * np.cos(a) + v * np.sin(a); P.append(pts[i] + q * rr); N.append(q)
    k = seg + 1
    for i in range(n if closed else n - 1):
        for j in range(seg): a, b = i * k + j, ((i + 1) % n) * k + j; F += [(a, a + 1, b + 1), (a, b + 1, b)]
    return raw(P, N, F, mat, None, g)
# ---- karossen
SEG = [3, 3, 5, 4, 7, 9]; COR = 5
def section(S, z, kx=1, ky=1):
    """Halvt tvärsnitt vid z: mitten av underredet -> tröskel -> midja -> skuldra -> fönsterkant -> takkant -> takmitt."""
    c = S['c']; q = lambda n: float(c[n](z)); W = [(0, q('ys')), (q('ws'), q('ys')), (q('wl'), q('yl')), (q('wm'), q('ym')), (q('wb'), q('yb')), (q('wr'), q('yr')), (0, q('yc'))]; W = np.array(W); rad = [S['r'][0], S['r'][1], S['r'][2], S['r'][3], q('r4')]; bul = S.get('bulge', [0, .006, .022, .012, .020, .0]); P, V = [], []; pts = [W[0]]
    st = []
    for i in range(1, 6): a, b, d = W[i - 1], W[i], W[i + 1]; la, lb = np.linalg.norm(a - b), np.linalg.norm(d - b); r = min(rad[i - 1], la * .46, lb * .46); st.append((b + (a - b) * r / (la + 1e-9), b, b + (d - b) * r / (lb + 1e-9)))
    for i in range(6):
        a = W[0] if i == 0 else st[i - 1][2]; b = W[6] if i == 5 else st[i][0]; n = SEG[i]; t = np.linspace(0, 1, n + 1); d = b - a; nn = np.array([d[1], -d[0]]); nn /= np.linalg.norm(nn) + 1e-9
        crown = bul[i] * 4 * t * (1 - t) if i < 5 else np.zeros(n + 1); L = a + d * t[:, None] + nn * crown[:, None]
        if i == 5: L[:, 1] = b[1] - (b[1] - a[1]) * (1 - t) ** 2 * 1.0
        for j in range(0 if i == 0 else 1, n + (1 if i == 5 else 0)): P.append(L[j]); V.append(i + .08 + .84 * j / n)
        if i < 5:
            A, B, C = st[i]
            for w in np.linspace(0, 1, COR): P.append(A * (1 - w) ** 2 + 2 * B * w * (1 - w) + C * w * w); V.append(i + 1 + (w - .5) * .16)
    return np.array(P), np.array(V)
def body(S):
    zf, zr = S['front'], S['rear']; df, dr = S['capf']['d'], S['capr']['d']; a, b = zr + dr, zf - df; zs = np.unique(np.round(np.concatenate([np.linspace(a, b, int((b - a) / S.get('step', .058)) + 1)] + [np.array(S.get('knots', []))]), 4)); zs = zs[(zs >= a) & (zs <= b)]; zs = zs[np.concatenate([[True], np.diff(zs) > .012])]; T = np.array([0, .16, .32, .48, .64, .8, .95, 1.08, 1.2, 1.3, 1.39, 1.47, 1.53, np.pi / 2]); rows = []
    def cap(o, z0, sg_):
        P, V = section(S, z0); r = []
        for t in T[1:]: c, s = max(np.cos(t), 0), np.sin(t); kx, ky = c ** (2 / o['px']), c ** (2 / o['py']); r.append((np.stack([P[:, 0] * kx, o['y'] + (P[:, 1] - o['y']) * ky, np.full(len(P), z0 + sg_ * o['d'] * s ** (2 / o.get('pz', 2.4)))], 1), V))
        return r
    for z in zs: P, V = section(S, z); rows.append((np.stack([P[:, 0], P[:, 1], np.full(len(P), z)], 1), V))
    rows = cap(S['capr'], a, -1)[::-1] + rows + cap(S['capf'], b, 1); G = np.array([r[0] for r in rows]); V = rows[0][1]; n, k = G.shape[:2]
    # formning: lutande nos och bakdel, båge i planvy, skärmbreddare
    for o, s, e in ((S['capf'], 1, zf), (S['capr'], -1, zr)):
        w = np.clip(1 - (e - G[..., 2]) * s / o.get('reach', .75), 0, 1); w = w * w * (3 - 2 * w); lean = crv(o['lean'])(G[..., 1]); G[..., 2] += s * w * (lean - o['bow'] * (np.abs(G[..., 0]) / (S['W'] / 2)) ** o.get('bp', 2.4))
    for wz, R in ((S['axf'], S['arch'][0]), (S['axr'], S['arch'][1])): r = np.hypot(G[..., 2] - wz, np.maximum(G[..., 1] - S['tyre'], 0)); w = np.clip(1 - (r - R) / .17, 0, 1); w = np.where(r < R, 1, w * w * (3 - 2 * w)); sd = (V > 1.5) & (V < 4.1); G[..., 0] += w * S['flare'] * sd * np.clip((S['yb0'] - G[..., 1]) / .12, 0, 1) * (G[..., 0] > .4)
    P = G.reshape(-1, 3); idx = np.arange(n * k).reshape(n, k); a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel(); F = np.vstack([np.stack([a, c, b], 1), np.stack([a, d, c], 1)]); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); ok = np.linalg.norm(fn, axis=1) > 1e-9; F, fn = F[ok], fn[ok]
    cen = P[F].mean(1) - [0, .6, 0]; cen[:, 2] *= .3
    if (fn * cen).sum() < 0: F = F[:, ::-1]; fn = -fn
    N = np.zeros_like(P); [np.add.at(N, F[:, i], fn) for i in range(3)]; on = np.abs(P[:, 0]) < 1e-6; N[on, 0] = 0; tip = np.zeros(n * k, bool); tip[idx[0]] = tip[idx[-1]] = True; N[idx[0]] = [0, 0, -1]; N[idx[-1]] = [0, 0, 1]; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, -1], axis=0), axis=1))]); i0 = np.argmin(np.abs(G[:, -1, 2])); s -= s[i0]; A = np.zeros((n * k, 5)); A[:, 0] = np.tile(V, n); A[:, 1] = np.repeat(s, k); M = Mesh(P, N, A, F, np.zeros(len(F))); M.m[(M.mean(A[:, 0]) < .95) & (M.N[M.F].mean(1)[:, 1] < -.72)] = MAT['under']; return M, G, V, s
def build(S):
    c = S['c'] = {k: crv(v) if isinstance(v, (list, tuple)) else (lambda z, v=v: v + 0 * z) for k, v in S['curves'].items()}; S['yb0'] = float(c['yb'](0)); M, G, V, arc = body(S); col = lambda v: int(np.argmin(np.abs(V - v))); X = lambda: M.P; side = lambda: M.P[:, [2, 1]]; fv = lambda: M.mean(M.A[:, 0]); parts = []; yw = S['tyre']; Z = G[:, -1, 2]; sill = float(c['ys'](0)) + .10
    glass, trim = MAT['glass'], MAT['trim']
    # hjulhus
    for wz, R in ((S['axf'], S['arch'][0]), (S['axr'], S['arch'][1])):
        q = side(); d = np.where(q[:, 1] < yw, np.abs(q[:, 0] - wz) - R, np.hypot(q[:, 0] - wz, q[:, 1] - yw) - R); d = np.where(M.P[:, 0] < S['W'] / 2 - .34, .2, d); i = split(M, d, (fv() > .3) & (fv() < 4) & (np.abs(M.mean(M.P[:, 2]) - wz) < R + .2)); r = np.hypot(M.P[:, 2] - wz, M.P[:, 1] - yw); b = np.unique(M.F[~i & (np.abs(M.mean(M.P[:, 2]) - wz) < R + .3)]); b = b[(np.abs(d[b] if len(d) == len(M.P) else np.where(M.P[b, 1] < yw, np.abs(M.P[b, 2] - wz) - R, r[b] - R)) < .002) & (M.P[b, 0] > S['W'] / 2 - .3) & (M.P[b, 1] > yw - .25)]
        if len(b) < 6: continue
        t = np.arctan2(M.P[b, 1] - yw, M.P[b, 2] - wz); o = np.argsort(t); b = b[o]; t = t[o]; keep = np.concatenate([[True], np.diff(M.P[b, 2]) ** 2 + np.diff(M.P[b, 1]) ** 2 > 1e-5]); E = M.P[b[keep]]; M = M.sub(~i)
        rim = [E, E + [-.018, 0, 0], np.stack([np.full(len(E), S['W'] / 2 - .33), E[:, 1], E[:, 2]], 1)]; ctr = np.array([0, yw, wz]); nn = (ctr - E) * [0, 1, 1]; nn /= np.linalg.norm(nn, axis=1)[:, None]; kk = len(E)
        for j, mt in ((0, 'paint' if not S.get('clad') else 'trim'), (1, 'under')): F = [f for q_ in range(kk - 1) for f in ((q_, q_ + 1, q_ + kk + 1), (q_, q_ + kk + 1, q_ + kk))]; m_ = raw(np.vstack([rim[j], rim[j + 1]]), np.vstack([nn, nn]), F, mt); fn = np.cross(m_.P[m_.F[:, 1]] - m_.P[m_.F[:, 0]], m_.P[m_.F[:, 2]] - m_.P[m_.F[:, 0]]); m_.F = m_.F[:, ::-1] if (fn * m_.N[m_.F[:, 0]]).sum() < 0 else m_.F; parts.append(m_)
        d_ = [ctr + [S['W'] / 2 - .33, 0, 0]] + list(rim[2]); parts.append(raw(d_, [[1, 0, 0]] * len(d_), [(0, q_ + 2, q_ + 1) for q_ in range(kk - 1)] + [(0, q_ + 1, q_ + 2) for q_ in range(kk - 1)], 'under'))
    wins = {}
    def region(d, sel, ring, m_in, m_ring='trim', uv=None, out=0, m_out='chrome'):
        """Skär ut ett område med list runt om. Ger mask för insidan."""
        nonlocal M
        if out: k = split(M, d(M) - out, sel(M)) & (M.m == 0); M.m[k] = MAT[m_out]
        i = split(M, d(M), sel(M)); M.m[i] = 63; i = split(M, d(M) + ring, M.m == 63) if ring else M.m == 63; M.m[M.m == 63] = MAT[m_ring]; M.m[i] = MAT[m_in]
        if uv is not None: v = np.unique(M.F[i]); dd = d(M); q = uv(M); M.A[v, 2:4] = q[v]; M.A[v, 4] = -dd[v]
        return i
    # sidofönster
    w = S.get('win'); sidesel = lambda M: (M.mean(M.A[:, 0]) > 3.95) & (M.mean(M.A[:, 0]) < 5.02)
    if w:
        lo, hi = G[:, col(4.0)], G[:, col(4.86)]; k = (lo[:, 2] < w['z'][0]) & (lo[:, 2] > w['z'][1]) & (hi[:, 1] - lo[:, 1] > .05); pl = np.vstack([lo[k][:, [2, 1]] + [0, w.get('lo', .018)], (hi[k][:, [2, 1]] - [0, w.get('hi', .012)])[::-1]]); W0 = sg.Polygon(pl).buffer(0); W0 = max(W0.geoms, key=lambda g: g.area) if W0.geom_type != 'Polygon' else W0
        a, b = w['a'], w['c']; clip = sg.Polygon([(a[0], -1), (a[0], a[2]), (a[1], 3), (b[1], 3), (b[0], b[2]), (b[0], -1)]); W0 = rnd(W0.intersection(clip).buffer(-w.get('pad', .02)), w.get('r', .03)); region(lambda M: sdf(W0, M.P[:, [2, 1]]), sidesel, .011, 'glass', out=S.get('winchrome', 0)); wins['side'] = W0
        for zb, hw in w['b']: tilt = w.get('tilt', .0); k = split(M, np.abs(M.P[:, 2] - zb - (M.P[:, 1] - S['yb0']) * tilt) - hw, sidesel(M) & (M.m == glass)); M.m[k] = trim
    # vindruta, bakruta, taklucka: i takets utvecklade plan (x, båglängd)
    topsel = lambda M: M.mean(M.A[:, 0]) > 4.98; xr = G[:, col(5.0), 0]; za = lambda z, fr: arc[np.argmin(np.abs(Z - z))]
    for nm in ('ws', 'rw', 'roof'):
        o = S.get(nm)
        if not o: continue
        k = (Z <= o['z'][0] + 1e-6) & (Z >= o['z'][1] - 1e-6); s_, x_ = arc[k], xr[k] - o.get('pad', .045); x_ = np.minimum(x_, o.get('x', 9)); p = rnd(sg.Polygon(np.vstack([np.stack([x_, s_], 1), np.stack([-x_, s_], 1)[::-1]])).buffer(0), o.get('r', .06)); region(lambda M: sdf(p, np.stack([M.P[:, 0], M.A[:, 1]], 1)), topsel, o.get('ring', .03 if nm == 'ws' else .022), 'glass'); wins[nm] = p
        if nm == 'ws' and S.get('cowl', 1): q = sg.box(-x_[np.argmax(s_)] - .01, s_.max() - .02, x_[np.argmax(s_)] + .01, s_.max() + .07); k = split(M, sdf(q, np.stack([M.P[:, 0], M.A[:, 1]], 1)), topsel(M) & (M.m == 0)) & (M.m == 0); M.m[k] = trim
    # lyktor, grill, luftintag: projicerade framifrån/bakifrån
    for o in S['front_'] + S['rear_']:
        fr = o in S['front_']; zl = o.get('zl', (S['front'] - .62) if fr else (S['rear'] + .5)); p = rnd(sg.Polygon([(x, y) for x, y in o['p']] if o['p'][0][0] > 0 or o.get('half') else [(x, y) for x, y in o['p']]), o.get('r', .012)); p = p.union(shapely.affinity.scale(p, -1, 1, origin=(0, 0))) if o['p'][0][0] <= 0 else p
        def d(M, p=p, zl=zl, fr=fr, sl=o.get('sl', 0)): a = sdf(p, M.P[:, [0, 1]]); b = (zl + sl * (M.P[:, 1] - .6) - M.P[:, 2]) * (1 if fr else -1); return np.maximum(a, b)
        sel = lambda M, fr=fr, zl=zl: ((M.mean(M.P[:, 2]) > zl - .15) if fr else (M.mean(M.P[:, 2]) < zl + .15)) & (M.m == 0 if not o.get('over') else M.m >= 0); i = region(d, sel, o.get('ring', .006), o['m'], o.get('rm', 'gap'), lambda M: M.P[:, [0, 1]] - [o.get('cx', 0), o.get('cy', 0)])
        if o.get('sink'): v = np.unique(M.F[i]); dd = d(M); M.P[v, 2] -= (1 if fr else -1) * o['sink'] * np.clip(-dd[v] / .02, 0, 1)
    for o in S.get('side_', []): p = rnd(sg.Polygon(o['p']), o.get('r', .03)); region(lambda M: sdf(p, M.P[:, [2, 1]]), lambda M: (M.mean(M.A[:, 0]) > 1.02) & (M.mean(M.A[:, 0]) < 5.02) & (M.mean(M.P[:, 0]) > .3) & ((M.m == 0) | (M.m == MAT['paint2'])), o.get('ring', .012), o['m'], o.get('rm', 'trim'), lambda M: M.P[:, [2, 1]] - [o.get('cx', 0), o.get('cy', 0)])
    # delar i lacken: dörrar, huv, baklucka, stötfångare
    body_ = lambda M: (M.m == 0) | (M.m == trim) | (M.m == MAT['chrome']); doors = []
    for dz in S.get('doors', []):
        zf_, zb_ = dz['z']; p = [(zf_, S['yb0'] - .02), (zf_ - dz.get('k', .02), .5), (zf_ - dz.get('k', .02) - .06, sill)] + [(zb_ + dz.get('kb', 0), sill), (zb_ + dz.get('kb', 0), .5), (zb_, S['yb0'] - .02)]; p = sg.Polygon(p).buffer(0)
        if 'side' in wins: q = wins['side'].buffer(.034).intersection(sg.box(zb_, 0, zf_ + .4, 3)); p = p.union(q)
        for wz, R in ((S['axf'], S['arch'][0]), (S['axr'], S['arch'][1])): p = p.difference(sg.Point(wz, yw).buffer(R + .055))
        p = p.buffer(.004).buffer(-.004); p = max(p.geoms, key=lambda g: g.area) if p.geom_type != 'Polygon' else p; p = rnd(p, .02); doors.append(p)
    for i, p in enumerate(doors):
        sel = lambda M: (M.mean(M.A[:, 0]) > 1.02) & (M.mean(M.A[:, 0]) < 5.03) & (M.mean(M.P[:, 0]) > .3); d = lambda M: sdf(p, M.P[:, [2, 1]]); k = split(M, d(M) - .0028, sel(M) & body_(M), 2e-4); k = split(M, -d(M) - .0028, k, 2e-4); M.m[k] = MAT['gap']
        if i == 0: k = split(M, sdf(p, M.P[:, [2, 1]]), sel(M)); M.g[k] = 1
    for ln in S.get('lines', []):
        pr = ln.get('on', 'side'); f = {'side': lambda M: M.P[:, [2, 1]], 'top': lambda M: np.stack([M.P[:, 0], M.P[:, 2]], 1), 'end': lambda M: M.P[:, [0, 1]]}[pr]; sel = lambda M: (M.m == 0) & {'side': (M.mean(M.A[:, 0]) > 1.02) & (M.mean(M.A[:, 0]) < 4.6) & (M.mean(M.P[:, 0]) > .3), 'top': M.mean(M.A[:, 0]) > 4.0, 'end': np.abs(M.mean(M.P[:, 2]) - S[ln.get('at', 'rear')]) < .45}[pr]; band(M, f, chaikin(ln['p'], ln.get('n', 2)), .0028, sel, MAT['gap'])
    if S.get('clad'): k = split(M, M.P[:, 1] - S['clad'], (M.m == 0) & (M.mean(M.A[:, 0]) < 3.2)); M.m[k & (M.m == 0)] = trim
    if S.get('two'): t = S['two']; k = split(M, t['f'](M), M.m == 0); M.m[k & (M.m == 0)] = MAT['paint2']
    if S.get('bed'): M, q = bed(S, M, c); parts += q
    for f in S.get('cuts', []): split(M, f(M))
    if S.get('open'): k = S['open'](M); M = M.sub(~k)
    # insida: karossens baksida i kupén
    if S.get('cab'): z0, z1 = S['cab']; k = (M.m != glass) & (M.mean(M.P[:, 2]) < z0) & (M.mean(M.P[:, 2]) > z1) & (M.mean(M.A[:, 0]) > 1.6) & (M.m != MAT['under']); I = M.sub(k); I.P = I.P - I.N * S.get('wall', .045); I.N = -I.N; I.F = I.F[:, ::-1]; I.m[:] = MAT['inner']; hi_ = I.mean(I.P[:, 1]) > S['yb0'] + .05; I.m[hi_] = MAT['seat']; parts.append(I)
    # golv: bottenplattans insida (utan den såg man vägen genom bilen), med mattlist mot trösklarna
    if S.get('cab'): k = (M.m != glass) & (M.mean(M.P[:, 2]) < z0 + .25) & (M.mean(M.P[:, 2]) > z1) & (M.mean(M.A[:, 0]) <= 1.6); I = M.sub(k); I.P = I.P - I.N * S.get('wall', .045); I.N = -I.N; I.F = I.F[:, ::-1]; I.m[:] = MAT['inner']; parts.append(I)
    sx = lambda z, y: float(G[np.argmin(np.abs(G[:, 0, 2] - z)), :, 0][(V > 1) & (V < 4.95)][np.argmin(np.abs(G[np.argmin(np.abs(G[:, 0, 2] - z)), (V > 1) & (V < 4.95), 1] - y))]); S['sx'] = sx; S['doorpoly'] = doors
    half = [M] + parts + (S['half'](S, sx) if S.get('half') else []); full = join(half + [h.mirror() for h in half]); full.g[(full.mean(full.P[:, 0]) < 0)] = 0; one = S['one'](S, sx) if S.get('one') else []; return join([full] + one)
import shapely.affinity
def bed(S, M, c):
    b = S['bed']; z0, z1, w = b['z'][0], b['z'][1], b['w']; p = rnd(sg.box(-w, z1, w, z0), .03); k = split(M, sdf(p, np.stack([M.P[:, 0], M.P[:, 2]], 1)), M.mean(M.A[:, 0]) > 4.0); M = M.sub(~k); y = float(c['yc']((z0 + z1) / 2)) - .004; q = []; h = y - b['y']; mk = lambda *a: rbox(*a, .01, 'trim', 1)
    q += [mk((w + .01, b['y'] + h / 2, (z0 + z1) / 2), (.03, h, z0 - z1)), mk((w / 2, b['y'], (z0 + z1) / 2), (w, .04, z0 - z1)), mk((w / 2, b['y'] + h / 2, z0), (w, h, .03)), mk((w / 2, b['y'] + h / 2, z1), (w, h, .03))]; q += [rbox((x, b['y'] + .026, (z0 + z1) / 2), (.05, .016, z0 - z1 - .1), .006, 'trim', 1) for x in np.arange(.07, w - .05, .13)]; q += [rbox((w - .13, b['y'] + .12, S['axr']), (.24, .24, .8), .08, 'trim', 2)]; return M, q
def save(name, M, meta):
    os.makedirs('data/cache/car', exist_ok=True); arr = {'P': M.P.astype('<f4'), 'N': M.N.astype('<f4'), 'A': M.A.astype('<f4'), 'F': M.F.astype('<u4'), 'm': M.m.astype('u1'), 'g': M.g.astype('u1')}; h, bs, o = {}, [], 0
    for k, v in arr.items(): b = v.tobytes(); b += b'\0' * (-len(b) % 4); h[k] = [v.dtype.str[1:], o, v.size]; bs.append(b); o += len(b)
    j = json.dumps({'a': h, **meta}).encode(); j += b' ' * (-(len(j)) % 4); open(f'data/cache/car/{name}.bin', 'wb').write(gzip.compress(struct.pack('<I', len(j)) + j + b''.join(bs), 1)); print(name, len(M.P), 'hörn', len(M.F), 'trianglar')
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(__file__)); from car_list import CARS, WHEELS
    for n in sys.argv[1:] or [*WHEELS, *CARS]:
        if n in WHEELS: save(n, WHEELS[n](), {'wheel': 1}); continue
        S = CARS[n](); M = build(S); M = S['post'](S, M) if S.get('post') else M; save(n, M, {'meta': {k: S[k] for k in ('W', 'front', 'rear', 'axf', 'axr', 'tyre', 'track', 'wheel', 'mass', 'power', 'seats', 'hinge', 'label', 'kind', 'top', 'eye', 'price', 'axles', 'dual', 'acc') if k in S}})
