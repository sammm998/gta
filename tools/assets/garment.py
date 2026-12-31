"""Egna kläder som sys direkt på kroppen: linne, shorts, keps, klocka och skäggstubb. Skurna ur kroppens yta, utslätade som tyg och målade i kroppens UV-karta. Enhet: 1 = 10 cm."""
import numpy as np; from PIL import Image, ImageFilter
def norms(q, tri):
    n = np.zeros_like(q); c = np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]); [np.add.at(n, tri[:, k], c) for k in range(3)]; return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
# --- brus
_r = np.random.default_rng(7); _g = _r.random((64, 64, 64)).astype(np.float32)
def noise(p):
    """Mjukt brus 0..1 i rummet."""
    i = np.floor(p).astype(int); f = (p - i).astype(np.float32); f = f * f * (3 - 2 * f); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + _g[(i[..., 0] + a) % 64, (i[..., 1] + b) % 64, (i[..., 2] + c) % 64] * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return o
def fbm(p, n=4): return sum(noise(p * 2 ** k + 17.3 * k) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
class Cut:
    """En bit av kroppen där field > 0, med rak kant."""
    def __init__(s, P, W, VT, F, FT, field, sub=1, no=None):
        s.no = no; base = field; field = (lambda p, w: np.minimum(base(p), .35 - w[:, no].sum(1))) if no is not None else (lambda p, w: base(p))
        tri, tt = [], []
        for a, b in zip(F, FT):
            for i in range(1, len(a) - 1): tri.append((a[0], a[i], a[i + 1])); tt.append((b[0], b[i], b[i + 1]))
        tri, tt = np.array(tri), np.array(tt); N = norms(P, tri); f = field(P, W); k = (f[tri] > -1.2).any(1); tri, tt = tri[k], tt[k]
        u, inv = np.unique(tri, return_inverse=True); tri = inv.reshape(-1, 3); s.p, s.w, s.n = P[u], W[u], N[u]; u, inv = np.unique(tt, return_inverse=True); s.tt = inv.reshape(-1, 3); s.uv = VT[u]; s.tri = tri
        for _ in range(sub): s._sub()
        s.field = field; s.f = field(s.p, s.w); s._clip()
        if no is not None:  # lösa bitar på armarna hör inte till plagget
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; n = len(s.p); t = s.tri; g = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)); _, l = connected_components(g, False); k = l[t[:, 0]] == np.bincount(l[t[:, 0]]).argmax(); s.tri, s.tt = s.tri[k], s.tt[k]; big = np.zeros(n, bool); big[s.tri] = True; k = big[s.edge].all(1); s.edge, s.edgeu = s.edge[k], s.edgeu[k]; s.nb = s.nb[big[s.nb].all(1)]; s.rim = s.rim & big
        s.used = np.zeros(len(s.p), bool); s.used[s.tri] = True
    def _mid(s, tri, arrs):
        e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1); u, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.reshape(-1); n = len(arrs[0]); m = len(tri); a, b, c = inv[:m] + n, inv[m:2 * m] + n, inv[2 * m:] + n
        return np.concatenate([np.stack([tri[:, 0], a, c], 1), np.stack([a, tri[:, 1], b], 1), np.stack([c, b, tri[:, 2]], 1), np.stack([a, b, c], 1)]), [np.concatenate([x, (x[u[:, 0]] + x[u[:, 1]]) / 2]) for x in arrs], u
    def _sub(s):
        p0 = s.p; s.tri, (s.p, s.w, s.n), u = s._mid(s.tri, [s.p, s.w, s.n]); a, b = u[:, 0], u[:, 1]; na, nb = s.n[a], s.n[b]; pa, pb = p0[a], p0[b]  # rundar mittpunkten mot ytans krökning
        m = (pa + pb) / 2; m = m + .25 * (na * ((pa - m) * na).sum(1, keepdims=True) + nb * ((pb - m) * nb).sum(1, keepdims=True)); s.p[len(p0):] = m; s.n /= np.linalg.norm(s.n, axis=1, keepdims=True) + 1e-9; s.tt, (s.uv,), _ = s._mid(s.tt, [s.uv])
    def _clip(s):
        f = s.f; T, U = [], []; vp, vu = {}, {}; A = [list(x) for x in (s.p, s.w, s.n)]; uv = list(s.uv); F = list(f)
        def cut(i, j, a, b):
            k = (min(i, j), max(i, j)); t = f[i] / (f[i] - f[j])
            if k not in vp: vp[k] = len(A[0]); [x.append(x[i] * (1 - t) + x[j] * t) for x in A]; F.append(0.)
            q = (min(a, b), max(a, b))
            if q not in vu: vu[q] = len(uv); uv.append(uv[a] * (1 - t) + uv[b] * t)
            return vp[k], vu[q]
        for t, u in zip(s.tri.tolist(), s.tt.tolist()):
            g = [f[i] > 0 for i in t]
            if all(g): T.append(t); U.append(u); continue
            if not any(g): continue
            o = []
            for k in range(3):
                i, j = k, (k + 1) % 3
                if g[i]: o.append((t[i], u[i]))
                if g[i] != g[j]: o.append(cut(t[i], t[j], u[i], u[j]))
            for k in range(1, len(o) - 1): T.append([o[0][0], o[k][0], o[k + 1][0]]); U.append([o[0][1], o[k][1], o[k + 1][1]])
        T, U = np.array(T), np.array(U); u, inv = np.unique(T, return_inverse=True); s.tri = inv.reshape(-1, 3); s.p, s.w, s.n = [np.array(x)[u] for x in A]; s.f = np.array(F)[u]; u, inv = np.unique(U, return_inverse=True); s.tt = inv.reshape(-1, 3); s.uv = np.array(uv)[u]; s.base = s.p.copy()
        e = np.concatenate([s.tri[:, [0, 1]], s.tri[:, [1, 2]], s.tri[:, [2, 0]]]); eu = np.concatenate([s.tt[:, [0, 1]], s.tt[:, [1, 2]], s.tt[:, [2, 0]]]); key = e[:, 0] * 10 ** 6 + e[:, 1]; rev = e[:, 1] * 10 ** 6 + e[:, 0]; b = ~np.isin(key, rev); s.edge, s.edgeu = e[b], eu[b]; s.nb = np.unique(np.sort(e, 1), axis=0); s.rim = np.zeros(len(s.p), bool); s.rim[s.edge.reshape(-1)] = True
    def smooth(s, it, k=.5, keep=None, rim=True):
        """Tyget slätar ut sig, kanten bara längs sig själv."""
        E = s.nb; r = s.rim[E]; use = E[~(r[:, 0] | r[:, 1])]; mix = E[r[:, 0] ^ r[:, 1]]; a = np.where(s.rim[mix[:, 0]], mix[:, 1], mix[:, 0]); b = np.where(s.rim[mix[:, 0]], mix[:, 0], mix[:, 1]); I = np.concatenate([use[:, 0], use[:, 1], a] + ([s.edge[:, 0], s.edge[:, 1]] if rim else [])); J = np.concatenate([use[:, 1], use[:, 0], b] + ([s.edge[:, 1], s.edge[:, 0]] if rim else [])); d = np.bincount(I, minlength=len(s.p)).clip(1)[:, None]; has = np.bincount(I, minlength=len(s.p)) > 0
        for _ in range(it):
            m = np.stack([np.bincount(I, s.p[J, c], len(s.p)) for c in range(3)], 1) / d; q = s.p + (m - s.p) * k; s.p[has] = q[has]
            if keep is not None: g = ((s.p - s.base) * s.n).sum(1); s.p += s.n * np.maximum(keep - g, 0)[:, None]
    def rimdist(s):
        """Verkligt avstånd till närmaste kant, så att fållar och sömmar löper jämnt längs den."""
        from scipy.spatial import cKDTree; a, b = s.p[s.edge[:, 0]], s.p[s.edge[:, 1]]; q = np.concatenate([a + (b - a) * t for t in np.linspace(0, 1, 7)[:-1]]); d, _ = cKDTree(q).query(s.p); d[s.rim] = 0; return d
    def hem(s, th=.03, deep=.12):
        """Viker in kanten så att tyget får tjocklek."""
        n = norms(s.p, s.tri); r = np.unique(s.edge); m = {v: k for k, v in enumerate(r)}; c = {}; [c.setdefault(a, []).append(s.p[b]) for a, b in list(map(tuple, s.edge)) + [(b, a) for a, b in map(tuple, s.edge)]]
        inn = np.zeros((len(r), 3)); cnt = np.zeros(len(r))
        for a, b in s.nb:
            for x, y in ((a, b), (b, a)):
                if s.rim[x] and not s.rim[y]: inn[m[x]] += s.p[y] - s.p[x]; cnt[m[x]] += 1
        inn /= np.linalg.norm(inn, axis=1, keepdims=True) + 1e-9; q1 = s.p[r] - n[r] * th; q2 = q1 + inn * deep - n[r] * th * .3; L = len(s.p)
        # insidans kant får aldrig sticka ut genom tyget där det buktar
        from scipy.spatial import cKDTree; ok = np.where(~s.rim[:L] & s.used[:L])[0] if len(s.used) == L else np.where(~s.rim[:L])[0]
        for _ in range(3): j = ok[cKDTree(s.p[ok]).query(q2)[1]]; q2 -= n[j] * np.maximum(0, ((q2 - s.p[j]) * n[j]).sum(1) + th * 1.3)[:, None]
        s.p = np.concatenate([s.p, q1, q2]); s.w = np.concatenate([s.w, s.w[r], s.w[r]]); s.f = np.concatenate([s.f, s.f[r], s.f[r] + deep]); s.base = np.concatenate([s.base, s.base[r], s.base[r]]); s.n = np.concatenate([s.n, s.n[r], s.n[r]]); s.rim = np.zeros(len(s.p), bool); T, U = [], []
        for (a, b), (ua, ub) in zip(s.edge, s.edgeu):
            A, B = m[a] + L, m[b] + L; M = len(r); T += [(b, a, A), (b, A, B), (B, A, A + M), (B, A + M, B + M)]; U += [(ub, ua, ua), (ub, ua, ub), (ub, ua, ua), (ub, ua, ub)]
        s.tri = np.concatenate([s.tri, np.array(T)]); s.tt = np.concatenate([s.tt, np.array(U)])
    def join(s, p, tri, uv, w):
        """Lägger till en egen bit (skärm, urtavla) med egna UV."""
        n, m = len(s.p), len(s.uv); s.p = np.concatenate([s.p, p]); s.tri = np.concatenate([s.tri, tri + n]); s.uv = np.concatenate([s.uv, uv]); s.tt = np.concatenate([s.tt, tri + m]); s.w = np.concatenate([s.w, np.repeat(w[None], len(p), 0)]); s.f = np.concatenate([s.f, np.full(len(p), 9.)]); s.base = np.concatenate([s.base, p])
    def bake(s, z, *arrs):
        """Ritar värden per hörn till en bild i UV-rummet. Ger listor av bilder och en mask."""
        arrs = [a if a.ndim == 2 else a[:, None] for a in arrs]; A = np.concatenate(arrs, 1).astype(np.float32); o = np.zeros((z, z, A.shape[1]), np.float32); m = np.zeros((z, z), bool); u = s.uv * [z, -z] + [0, z] - .5
        for t, q in zip(s.tri, s.tt):
            a, b, c = u[q]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, z), min(y1, z); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9 or x1 <= x0 or y1 <= y0: continue
            Y, X = np.mgrid[y0:y1, x0:x1]; l1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; l2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; k = (l1 > -.02) & (l2 > -.02) & (l1 + l2 < 1.02)
            if k.any(): g = np.stack([1 - l1 - l2, l1, l2], -1)[k] @ A[t]; o[y0:y1, x0:x1][k] = g; m[y0:y1, x0:x1] |= k
        for _ in range(12):  # flyt ut kanterna så att mipmappar inte läcker svart
            if m.all(): break
            w = np.zeros((z, z), np.float32); q = np.zeros_like(o)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): r = np.roll(m, (dy, dx), (0, 1)); w += r; q += np.roll(o, (dy, dx), (0, 1)) * r[..., None]
            k = (~m) & (w > 0); o[k] = q[k] / w[k][:, None]; m |= k
        r, i = [], 0
        for a in arrs: r.append(o[..., i:i + a.shape[1]]); i += a.shape[1]
        return r, m
def bump(h, k): return np.stack([.5 - np.gradient(h, axis=1) * k, .5 + np.gradient(h, axis=0) * k], -1).clip(0, 1)
def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def polar(q, c): return np.arctan2(q[:, 0] - c[0], q[:, 2] - c[2])
# ---------------------------------------------------------------- plaggen
def tank(P, W, VT, F, FT, J, z, no, col='ddd8cb'):
    """Löst linne med djupa ärmhål."""
    nk, sh, hip, sp = J['neck_01'], J['upperarm_l'], J['thigh_l'], J['spine_02']; top = sh[1] + .42; bot = hip[1] + .02
    def field(p):
        x = abs(p[:, 0]); y = p[:, 1]; fr = p[:, 2] > nk[2] - .15
        # axelbandet ligger mitt på axeln, mellan .74 och 1.14 dm från mitten
        out = np.where(y > sh[1] - 1.75, (1.14 + .86 * ss(sh[1] - .45, sh[1] - 1.75, y) ** 1.7) - x, 3.)  # ärmhål
        nx = x / .74; deep = np.where(fr, 1.35, .72); neck = np.where(x < .78, (np.sqrt(np.clip(1 - nx * nx, 0, 1)) * -deep) + sh[1] + .56, 9.) - y; neck = np.where(x < .74, neck, (x - .74) + .02); neck = np.where(y < sh[1] - 1.2, 3., neck)
        return np.minimum(np.minimum(out, neck), (y - bot - .10 * np.cos(np.arctan2(p[:, 0], p[:, 2]) * 2)) * 1.)
    c = Cut(P, W, VT, F, FT, field, 1, no); y = c.p[:, 1]; low = ss(sh[1] - 1.4, hip[1] + .5, y); byx = ss(hip[1] + 1.05, hip[1] + .70, y); c.p += c.n * (.045 + .12 * low + .10 * byx)[:, None]; c.smooth(40, .5, .04 + .05 * low + .13 * byx)  # byx: utanför byxlinningen
    # tyget hänger från bröst och skulderblad men dras in av kroppen i sidorna: annars blir överkroppen en låda
    ce = np.array([0, 0, sp[2]]); a = polar(c.p, ce); rr = np.hypot(c.p[:, 0], c.p[:, 2] - ce[2]); ch = (np.abs(y - (sh[1] - 1.55)) < .45) & c.used; bins = np.linspace(-np.pi, np.pi, 41); mid = (bins[1:] + bins[:-1]) / 2; pr = np.array([rr[ch & (np.abs((a - m + np.pi) % (2 * np.pi) - np.pi) < .14)].max(initial=0) for m in mid]); pr = np.where(pr == 0, pr[pr > 0].mean(), pr); pr = (np.roll(pr, 1) + pr * 2 + np.roll(pr, -1)) / 4; want = np.interp(a, mid, pr, period=2 * np.pi) * (.965 - .05 * ss(sh[1] - 1.6, sp[1] - .4, y)); k = np.where(y < sh[1] - 1.55, np.maximum(1, want / np.maximum(rr, .1)), 1); k = 1 + (k - 1) * (.16 + .34 * np.abs(np.cos(a)) ** 1.5) * (1 - .55 * ss(sp[1] - .3, hip[1] + .5, y)); c.p[:, 0] *= k; c.p[:, 2] = ce[2] + (c.p[:, 2] - ce[2]) * k; c.smooth(10, .5, .05)
    a = polar(c.p, [0, 0, sp[2]]); rad = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); fold = (fbm(np.stack([a * 2.6 + 9, y * .34, a * 0 + 3], 1), 3) - .5) * 2; diag = (fbm(np.stack([a * 1.5 + y * .55 + 20, y * .9 - a * .5, a * 0 + 8], 1), 3) - .5) * 2; veck = lambda n: 1 - np.abs(np.clip(n, -1, 1)) ** .7  # rundade ryggar, smala dalar
    side = .35 + .65 * np.abs(np.sin(a)); mid = np.exp(-((y - (hip[1] + 1.05)) / .62) ** 2)  # linnet knycklar sig i midjan, mest i sidorna
    knyck = veck((fbm(np.stack([a * 1.1 + 4, y * 2.3 + .7 * np.sin(a * 2 + 1) + a * .35, a * 0 + 12], 1), 2) - .5) * 5); drag = veck((fbm(np.stack([a * 2.2 - y * .8 + 31, y * .45 + 2, a * 0 + 17], 1), 2) - .5) * 5)
    c.p += rad * ((fold * .10 + diag * .07) * low + (knyck - .5) * .115 * mid * side + (drag - .5) * .055 * (1 - .6 * mid) * low + diag * .03 * (1 - low) * ss(0, .4, c.f))[:, None]
    c.smooth(2, .35, .035); c.w = relax(c, c.w, 6); h0 = ((c.p - c.base) * c.n).sum(1); hs = h0.copy(); hs = relax(c, hs[:, None], 14)[:, 0]; c.f = c.rimdist(); c.hem(.035, .3); h = np.concatenate([h0 - hs, np.zeros(len(c.p) - len(h0))]); (p, f, h, q), m = c.bake(z, c.base, c.f, h, c.p)
    f = f[..., 0]; h = h[..., 0]; a = np.arctan2(p[..., 0], p[..., 2] - sp[2]); rib = np.sin(a * 330) * .5 + .5; weave = fbm(p * 60, 2); rim = 1 - ss(.10, .115, f); st = np.exp(-((f - .135) / .012) ** 2) * (np.sin((p[..., 0] + p[..., 1] + p[..., 2]) * 110) > -.2); hemst = np.exp(-((p[..., 1] - bot - .24) / .012) ** 2)
    base = rgb(col); dirt = fbm(p * 1.3 + 40, 4); C = base * (.90 + .10 * rib[..., None] * .5 + .05) * (1 + np.clip(h[..., None] * 1.7, -.22, .10)) * (1 - .10 * ss(.52, .75, dirt)[..., None] * [.6, .8, 1.1]); C *= (1 - .07 * (rim + .8 * np.exp(-((f - .11) / .02) ** 2)) - .10 * st - .08 * hemst)[..., None]
    H = rib * .30 + weave * .35 + rim * 1.6 - st * .8 - hemst * 1.2 + h * 10; return c, np.concatenate([C, np.ones((z, z, 1))], -1).astype(np.float32).clip(0, 1), bump(H, .8), .93, m
def relax(c, v, it):
    E = c.nb; n = len(c.base); d = (np.bincount(E[:, 0], minlength=n) + np.bincount(E[:, 1], minlength=n)).clip(1)[:, None]
    for _ in range(it): s = np.stack([np.bincount(E[:, 0], v[E[:, 1], k], n) + np.bincount(E[:, 1], v[E[:, 0], k], n) for k in range(v.shape[1])], 1) / d; v = v * .4 + s * .6
    return v
CAMO = ['b3a27f', '8d8059', '5f5237', '3b3626']
def camo(p, cols=CAMO):
    q = p * [1.25, 1.7, 1.25]; w = np.stack([fbm(q * 1.4 + 5, 3), fbm(q * 1.4 + 31, 3), fbm(q * 1.4 + 57, 3)], -1) * 1.1; a = fbm(q * .95 + w + 3, 3); b = fbm(q * 1.15 + w * 1.2 + 71, 3); d = fbm(q * 1.7 + w + 113, 3); C = np.broadcast_to(rgb(cols[0]), p.shape).copy()
    for v, t, k in ((a, .515, 1), (b, .575, 2), (d, .635, 3)): m = ss(t - .006, t + .006, v)[..., None]; C = C * (1 - m) + rgb(cols[k]) * m
    return C
def shorts(P, W, VT, F, FT, J, z, no, cols=CAMO, length=.86):
    """Vida cargoshorts med benfickor och sliten kant."""
    hip, kn, sp = J['thigh_l'], J['calf_l'], J['spine_01']; bot = hip[1] + (kn[1] - hip[1]) * length; top = hip[1] + .72; ax = np.array([hip[0], hip[2]]); bx = np.array([kn[0], kn[2]])
    leg = lambda y: ax + (bx - ax) * np.clip((hip[1] - y) / (hip[1] - kn[1]), 0, 1)[..., None]
    field = lambda p: np.minimum(p[:, 1] - bot - .02 * np.sin(p[:, 0] * 31) * np.sin(p[:, 2] * 27), top - p[:, 1] + .10 * (p[:, 2] < 0))
    c = Cut(P, W, VT, F, FT, field, 1, no); y = c.p[:, 1]; sx = np.sign(c.p[:, 0]); L = leg(y); low = ss(hip[1] + .1, bot, y); r = np.stack([c.p[:, 0] * sx - L[:, 0], c.p[:, 2] - L[:, 1]], 1); rl = np.linalg.norm(r, axis=1, keepdims=True) + 1e-9; dirr = np.stack([r[:, 0] / rl[:, 0] * sx, 0 * y, r[:, 1] / rl[:, 0]], 1); inner = ss(.1, -.6, r[:, 0] / rl[:, 0])
    crotch = hip[1] - .62; leggy = ss(crotch + .5, crotch - .5, y)[:, None]; dv = c.n * (1 - leggy) + dirr * leggy; c.p += dv * (.045 + .235 * low * (1 - .62 * inner))[:, None]; c.smooth(30, .5, .05)
    a = np.arctan2(r[:, 1], r[:, 0]) + (sx > 0) * 3; fo = (fbm(np.stack([a * 1.3 + 5, y * .75 + 11, sx * 5 + 9], 1), 3) - .5) * 2; ho = (fbm(np.stack([a * .7 + 2, y * 1.9 + a * .4 + 30, sx * 3 + 2], 1), 3) - .5) * 2; c.p += dv * ((fo * .11 + ho * .12) * (.12 + .88 * low) * ss(.45, .9, top - y))[:, None]
    # benficka på utsidan
    py, ph, pw = hip[1] - 1.42, .62, .74; oz = c.p[:, 2] - L[:, 1]; out = (r[:, 0] / rl[:, 0]) > .1; du = np.abs(oz + .10) / pw * 1.0; dvv = np.abs(y - py) / ph; box = np.maximum(du, dvv); pk = ss(1.04, .94, box) * out; flap = ss(1.05, .97, np.maximum(du * .97, np.abs(y - (py + ph * .72)) / (ph * .34))) * out; c.p += dirr * ((pk * .05 + flap * .03)[:, None])
    c.smooth(2, .35, .04); m0 = .035; c.p[:, 0] = np.where((y < crotch + .15) & (np.abs(c.p[:, 0]) < m0), sx * m0, c.p[:, 0]); c.w = relax(c, c.w, 5); h0 = ((c.p - c.base) * dv).sum(1); hs = relax(c, h0[:, None], 14)[:, 0]; n0 = len(h0); c.f = c.rimdist(); c.hem(.035, .55); pad = lambda v: np.concatenate([v, np.zeros(len(c.p) - n0)]); (p, f, h, k, fl, uu), m = c.bake(z, c.base, c.f, pad(h0 - hs), pad(pk), pad(flap), np.stack([pad(du), pad(dvv), pad(out * 1.)], 1))
    y = p[..., 1]; f, h, k, fl = f[..., 0], h[..., 0], k[..., 0], fl[..., 0]; du, dvv, ou = uu[..., 0], uu[..., 1], uu[..., 2] > .5; C = camo(p, cols); tw = fbm(p * [90, 40, 90], 2); wear = fbm(p * 2.2 + 90, 4); a = np.arctan2(p[..., 0], p[..., 2]); L = leg(y); ang = np.arctan2(p[..., 2] - L[..., 1], np.abs(p[..., 0]) - L[..., 0])
    dash = lambda s: (np.sin(s * 95) > -.35); side = np.exp(-(((ang + .12) * .9) / .016) ** 2) * (y < hip[1] + .5); band = ss(top - .34, top - .33, y + .10 * (p[..., 2] < 0) * -1); st = (np.exp(-((y - top + .36) / .012) ** 2) + np.exp(-((bot + .22 - y) / .012) ** 2)) * dash(a * 2); fly = np.exp(-(((np.abs(p[..., 0] - .02)) - .30) / .013) ** 2) * (p[..., 2] > 0) * (y > hip[1] - .35) * (y < top - .34) * dash(y); mid = np.exp(-((p[..., 0]) / .014) ** 2) * (y > crotch - .2)
    pe = np.exp(-((np.maximum(du, dvv) - 1.0) / .022) ** 2) * ou; ps = np.exp(-((np.maximum(du, dvv) - .93) / .013) ** 2) * ou * dash(y + p[..., 2]); fe = np.exp(-((dvv * 0 + (y - (py + ph * .40))) / .018) ** 2) * (du < 1.02) * ou; btn = np.exp(-(((np.abs(p[..., 2] - L[..., 1] + .10) - .0) ** 2 + (y - (py + ph * .52)) ** 2) / .0032) ** 2) * ou
    loops = ((np.abs(((a * 2.55 + .3) % 1) - .5) < .055) & (y > top - .40)); fray = ss(.10, 0., f) * (y < hip[1]); D = side * .28 + st * .22 + fly * .2 + mid * .25 + pe * .35 + ps * .2 + fe * .38 + btn * .5
    C = C * (.86 + .22 * tw)[..., None] * (1 + np.clip(h * 1.5, -.30, .12))[..., None] * (1 - D * .8)[..., None]; C = C + (wear > .62)[..., None] * .02 + np.clip(ss(.30, .8, side + pe) * .05, 0, 1)[..., None]; g = (fray * ss(.35, .65, fbm(p * [55, 8, 55], 2)))[..., None]; C = C * (1 - g) + rgb('cbbf9f') * g; C *= (1 - .10 * loops)[..., None]
    H = tw * 1.6 + band * 2.2 + loops * 2.5 + k * 1.5 + fl * 2.5 - D * 3.2 + h * 9 + fray * tw * 3; return c, np.concatenate([C, np.ones((z, z, 1))], -1).astype(np.float32).clip(0, 1), bump(H, .75), .92, m
def cap(P, W, VT, F, FT, J, hb, z, col=('c9c6bd', '25272b'), brim='4a4d52', rect=(.67, .02, .31, .14), tl=.20, dn=1.0):
    """Keps bak och fram: skärmen pekar bakåt, spännet sitter i pannan. rect = plats i UV-kartan för skärmen."""
    hd = P[W[:, hb] > .9]; hi = hd[:, 1].max(); c0 = np.array([0, 0, (hd[:, 2].min() + hd[:, 2].max()) / 2 - .12]); fz = hd[:, 2].max(); tilt = lambda p: hi - dn + (p[:, 2] - c0[2]) * tl
    def field(p):
        g = p[:, 1] - tilt(p); g = np.where(W_near(p) > .5, g, -2); arch = np.where(p[:, 2] > c0[2] + .35, np.sqrt((p[:, 0] / .36) ** 2 + ((p[:, 1] - tilt(p) - .16) / .34) ** 2) - 1, 2.); arch = np.where(p[:, 1] - tilt(p) < .16, 2., arch) * .3; return np.minimum(g, arch)
    from numpy import argmin
    def W_near(p): return np.where((np.abs(p[:, 0]) < 1.2) & (p[:, 1] > hi - 1.6), 1., 0.)
    c = Cut(P, W, VT, F, FT, field, 1); c.smooth(30, .5, None); y = c.p[:, 1] - tilt(c.p); n = norms(c.p, c.tri); back = ss(c0[2] + .3, c0[2] - .7, c.p[:, 2]); c.p += n * (.17 + .07 * ss(0, .5, y) + .08 * back * ss(0, .4, y) * ss(1.1, .5, y))[:, None]; c.p[:, 1] += .10 * ss(.3, .9, y); c.smooth(14, .5, None); c.w[:] = 0; c.w[:, hb] = 1
    rim = c.p[np.unique(c.edge)]; rim = rim[np.abs(rim[:, 1] - tilt(rim)) < .22]; th = np.arctan2(rim[:, 0], -(rim[:, 2] - c0[2])); o = np.argsort(th); th, rim = th[o], rim[o]; n0 = len(c.p); c.hem(.03, .25)
    # skärmen
    A, B = 33, 11; ta = np.linspace(-1.02, 1.02, A); R = np.stack([np.interp(ta, th, rim[:, k]) for k in range(3)], 1); R = (np.roll(R, 1, 0) + R * 2 + np.roll(R, -1, 0)) / 4 * 1.; R[0], R[-1] = [np.array([np.interp(t, th, rim[:, k]) for k in range(3)]) for t in (ta[0], ta[-1])]; pts, uv = [], []; x0, y0, w, h = rect
    for layer, s in ((0, 1), (1, -1)):
        for j in range(B):
            v = j / (B - 1); Ln = .74 * np.clip(np.cos(ta / 1.02 * 1.5), 0, 1) ** .42; q = R.copy(); q[:, 2] -= Ln * v * .97; q[:, 0] *= 1 + .02 * v; q[:, 1] += -.24 * Ln * v - .30 * (q[:, 0] / .75) ** 2 * v * .55 + .02 * s * (1 - .4 * v) - .02; q[0, 1] -= 0; pts.append(q); uv.append(np.stack([x0 + (ta / 2.04 + .5) * w, np.full(A, 1 - (y0 + (v * .48 + layer * .5) * h))], 1))
    pts, uv = np.concatenate(pts), np.concatenate(uv); T = []
    for l in (0, 1):
        for j in range(B - 1):
            for i in range(A - 1): a = l * A * B + j * A + i; q = [(a, a + 1, a + A), (a + 1, a + A + 1, a + A)]; T += [t[::-1] for t in q] if l else q
    for i in range(A - 1): a = (B - 1) * A + i; b = a + A * B; T += [(a, a + 1, b), (a + 1, b + 1, b)]
    T = np.array(T); nn = np.cross(pts[T[0, 1]] - pts[T[0, 0]], pts[T[0, 2]] - pts[T[0, 0]]); T = T if nn[1] > 0 else T[:, ::-1]; hw = np.zeros(c.w.shape[1]); hw[hb] = 1; c.join(pts, T, uv, hw); isb = np.concatenate([np.zeros(len(c.p) - len(pts)), np.ones(len(pts))])
    # knappen på toppen
    top = c.p[:n0][argmin(np.hypot(c.p[:n0, 0], c.p[:n0, 2] - c0[2]))]; K = 10; ang = np.arange(K) / K * 2 * np.pi; ring = lambda r, y: np.stack([top[0] + np.sin(ang) * r, np.full(K, top[1] + y), top[2] + np.cos(ang) * r], 1); bp = np.concatenate([ring(.075, -.02), ring(.06, .035), [[top[0], top[1] + .05, top[2]]]]); bt = []
    for i in range(K): j = (i + 1) % K; bt += [(i, j, K + i), (j, K + j, K + i), (K + i, K + j, 2 * K)]
    bu = np.tile([[x0 + w * .5, 1 - (y0 + h * .06)]], (len(bp), 1)); c.join(bp, np.array(bt), bu + np.random.default_rng(1).random(bu.shape) * .001, hw); isb = np.concatenate([isb, np.full(len(bp), 2.)])
    (p, f, b, u3), m = c.bake(z, c.base, c.f, isb, np.concatenate([c.uv[:0], np.zeros((0, 2))]) if False else np.zeros(len(c.p))); f, b = f[..., 0], b[..., 0]; a = np.arctan2(p[..., 0], -(p[..., 2] - c0[2])); y = p[..., 1] - (hi - dn + (p[..., 2] - c0[2]) * tl); six = np.abs(((a / (np.pi / 3) + .5) % 1) - .5); fab = np.abs(a) < np.pi / 3 * 1.0
    seam = np.exp(-((np.abs(((a / (np.pi / 3)) % 1) - .5) - .5) * np.hypot(p[..., 0], p[..., 2] - c0[2]) * 1.05 / .010) ** 2); hexx = np.sin(a * 168) * np.sin(y * 128); mesh = hexx > .10; tw = fbm(p * 80, 2); C = np.where(fab[..., None], rgb(col[0]) * (.88 + .2 * tw[..., None]), rgb(col[1]) * np.where(mesh, .45, 1.1)[..., None]); band = ss(.20, .19, y) * (f < .5); C = np.where((band > .5)[..., None], rgb(brim) * (.85 + .25 * tw[..., None]), C); C *= (1 - .3 * seam - .25 * np.exp(-((y - .20) / .012) ** 2))[..., None]
    X, Y = (np.arange(z) + .5) / z, (np.arange(z) + .5) / z; uu, vv = np.meshgrid((X - x0) / w, (Y - y0) / h); br = (uu > -.03) & (uu < 1.03) & (vv > -.03) & (vv < 1.03); v = (vv % .5) * 2.08; bu = np.clip(np.cos((uu - .5) * 3), 0, 1) ** .42; rows = np.exp(-(((v * 8) % 1 - .5) / .10) ** 2) * (np.sin(uu * 420) > -.4); cb = rgb(brim) * (.86 + .22 * noise(np.stack([uu * 300, vv * 160, uu * 0], -1))[..., None]) * (1 - .28 * rows[..., None]); C = np.where(br[..., None], cb, C); m |= br
    H = np.where(fab, tw * .45, np.where(mesh, -.9, .4)) - seam * 3 + band * 1.6; H = np.where(br, noise(np.stack([uu * 300, vv * 160, uu * 0], -1)) * .4 - rows * 2, H); return c, np.concatenate([C, np.ones((z, z, 1))], -1).astype(np.float32).clip(0, 1), bump(H, .8), .88, m, (lambda q: q[:, 1] - tilt(q))
def watch(P, W, VT, F, FT, J, z, rect=(.02, .86, .1, .1)):
    """Klocka på vänster handled."""
    e, h = J['lowerarm_l'], J['hand_l']; d = (h - e) / np.linalg.norm(h - e); c0 = h - d * .28; near = lambda p: np.linalg.norm(p - c0, axis=1) < .75; field = lambda p: np.where(near(p), .115 - np.abs((p - c0) @ d), -2.)
    c = Cut(P, W, VT, F, FT, field, 1); c.p += c.n * .045; c.smooth(8, .5, .03); ctr = c.p.mean(0); up = np.array([0, 1, .15]); up = up - d * (up @ d); up /= np.linalg.norm(up); w = c.w.mean(0); c.w[:] = w; s = np.cross(d, up); far = ((c.p - ctr) @ up).max(); c.hem(.03, .02); K = 28; x0, y0, rw, rh = rect; ang = np.arange(K) / K * 2 * np.pi; o = ctr + up * (far - .03)
    ring = lambda r, y: o + np.outer(np.cos(ang), d) * r + np.outer(np.sin(ang), s) * r + up * y; uv = lambda r: np.stack([x0 + rw * (.5 + np.sin(ang) * r), 1 - (y0 + rh * (.5 - np.cos(ang) * r))], 1); p = np.concatenate([ring(.20, 0), ring(.21, .05), ring(.19, .105), ring(.165, .095), [o + up * .095]]); u = np.concatenate([uv(.48), uv(.46), uv(.42), uv(.36), [[x0 + rw / 2, 1 - (y0 + rh / 2)]]]); T = []
    for r in range(3):
        for i in range(K): j = (i + 1) % K; a, b = r * K, (r + 1) * K; T += [(a + i, a + j, b + i), (a + j, b + j, b + i)]
    for i in range(K): T.append((3 * K + i, 3 * K + (i + 1) % K, 4 * K))
    T = np.array(T); nn = np.cross(p[T[-1, 1]] - p[T[-1, 0]], p[T[-1, 2]] - p[T[-1, 0]]); T = T if nn @ up > 0 else T[:, ::-1]; c.join(p, T, u, w); (q,), m = c.bake(z, c.base); C = np.broadcast_to(rgb('1b1a1a'), (z, z, 3)).copy() * (.8 + .4 * fbm(q * 40, 2))[..., None]
    X = (np.arange(z) + .5) / z; uu, vv = np.meshgrid((X - x0) / rw - .5, (X - y0) / rh - .5); r = np.hypot(uu, vv); an = np.arctan2(uu, -vv) / (2 * np.pi) % 1; b = r < .52; f = np.where((r > .36)[..., None], rgb('8d8f93'), rgb('10151c')); tick = (r > .28) & (r < .34) & (np.abs(((an * 12 + .5) % 1) - .5) < .06); hands = ((np.abs(np.abs(an - .17)) < .012) & (r < .2)) | ((np.abs(an - .84) < .008) & (r < .29)); f = np.where((tick | hands)[..., None], rgb('e9e6da'), f); C = np.where(b[..., None], f, C); m |= b; return c, np.concatenate([C, np.ones((z, z, 1))], -1).astype(np.float32).clip(0, 1), None, np.where(b, .22, .7), m
def beard(sk, P, W, VT, F, FT, mouth, jaw, hb, z, col='3a2618', k=.8):
    """Kort skägg målat i huden: tätt på hakan och runt munnen, glesare upp mot örat."""
    mouth = np.array([mouth[0], mouth[1] - .42, mouth[2]])  # leden sitter i höjd med nästippen, läpparna 4 cm under
    lim = mouth[1] - 1.35; c = Cut(P, W, VT, F, FT, lambda p: np.where((p[:, 1] > lim) & (p[:, 2] > jaw[2] - 1.9) & (np.abs(p[:, 0]) < 1.1) & (p[:, 1] < mouth[1] + 1.35), .2, -.2), 1); (p,), m = c.bake(z, c.base); x = np.abs(p[..., 0]); y = p[..., 1] - mouth[1]; f = P[(np.abs(P[:, 1] - mouth[1]) < .15) & (W[:, hb] > .5)][:, 2].max(); d = f - p[..., 2]
    line = .02 + .50 * ss(.36, .78, x) + .55 * ss(.72, .98, d) * ss(.5, .62, x); n = fbm(p * 14, 3) * .16 - .08; fram = ss(1.16, 1.02, d); cheek = ss(.12, -.12, y - line + n) * fram
    neck = ss(-.70, -.46, y + n - .16 * ss(.2, .9, d)); lip = np.sqrt((x / .27) ** 2 + ((y - .005) / .085) ** 2); mo = ss(.95, 1.35, lip + n); tache = ss(.33, .20, y + n * .7 + .22 * x) * ss(.46, .34, x + n * .5) * (y > -.12) * (d < .6) * (1 - .35 * ss(.05, 0, x)); soul = 1 - .45 * np.exp(-((y + .17) / .05) ** 2) * ss(.08, .2, x) * (x < .36)
    M = np.clip(np.maximum(cheek, tache), 0, 1) * neck * mo * soul * m; topp = ss(.58, .70, y + n * .6) * ss(.86, 1.0, d + n * .4) * m; hair = fbm(p * [104, 30, 104] + 3, 2); dens = ss(.30, .70, hair + M * .22); a = (np.maximum(M * (.50 + .50 * dens) * k, topp * (.62 + .30 * dens)))[..., None]; return sk * (1 - a) + rgb(col) * (.65 + .7 * hair[..., None]) * a
def strands(P, W, hb, under, seed=3, n=(46, 40, 30), top=.12, long=(.42, .82)):
    """Halvlångt hår som sticker fram under kepsen: korta testar som följer nacken och viker ut i topparna."""
    R = np.random.default_rng(seed); hd = (W[:, hb] > .4) | (P[:, 1] > P[W[:, hb] > .9][:, 1].min() - .6); H = P[hd]; hc = P[W[:, hb] > .9]; mz = (hc[:, 2].min() + hc[:, 2].max()) / 2; g = under(H); from scipy.spatial import cKDTree; tr = cKDTree(H); ctr = lambda y: np.stack([0 * y, y, 0 * y + mz - .02], -1)
    ps, uv, T, wt = [], [], [], []; hw = np.zeros(W.shape[1]); hw[hb] = 1
    for layer, cnt in enumerate(n):
        for i in range(cnt):
            a = (i + .5) / cnt * 2 - 1 + R.normal(0, .02); a = np.sign(a) * abs(a) ** .9 * 1.98; sidey = abs(a) / 1.98; d = np.array([np.sin(a), 0, -np.cos(a)]); k = (g > top - .16) & (g < top + .10); q = H[k]; v = q - ctr(q[:, 1]); v[:, 1] = 0; v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-9; root = q[np.argmax(v @ d - np.abs(under(q) - top) * .15)] + d * (.03 + .03 * layer)
            L = R.uniform(*long) * (1 - .42 * sidey ** 2) * (1 - .12 * layer); wd = R.uniform(.09, .15); sway = R.normal(0, .22); flick = R.uniform(.0, .55) ** 1.0; pts = [root]; dr = np.array([0, -1., 0]) + d * .05
            for j in range(5):
                t = (j + 1) / 5; dr = dr + d * flick * t * .55 + np.array([np.cos(a), 0, np.sin(a)]) * sway * .16; dr /= np.linalg.norm(dr); q = pts[-1] + dr * L / 5; e, ix = tr.query(q); o = H[ix] - ctr(H[ix][1]); o[1] = 0; rb = np.hypot(o[0], o[2]); v = q - ctr(q[1]); v[1] = 0; rq = np.hypot(v[0], v[2]); need = rb + .035 + .035 * layer; q = q + v / max(rq, .01) * max(0, need - rq); pts.append(q)
            pts = np.array(pts); sd = np.array([np.cos(a), 0, np.sin(a)]); tw = R.normal(0, .25); sd = sd * np.cos(tw) + d * np.sin(tw); b = len(ps) and sum(map(len, ps)); wj = wd * np.array([1, 1.05, 1, .9, .72, .45]); m = pts + d * .012; col = R.integers(0, 8); u0, u1 = col / 8 + .004, (col + 1) / 8 - .004
            ps.append(np.stack([pts - sd * wj[:, None], m, pts + sd * wj[:, None]], 1).reshape(-1, 3)); vv = 1 - np.linspace(.02, .98, 6); uv.append(np.stack([np.stack([np.full(6, u), vv], 1) for u in (u0, (u0 + u1) / 2, u1)], 1).reshape(-1, 2)); wt.append(np.repeat(hw[None], 18, 0))
            for j in range(5):
                for c in (0, 1): x = b + j * 3 + c; T += [(x, x + 1, x + 3), (x + 1, x + 4, x + 3)]
    p, T = np.concatenate(ps), np.array(T); nn = np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]); f = p[T].mean(1) - ctr(p[T].mean(1)[:, 1]); T = np.where(((nn * f).sum(1) < 0)[:, None], T[:, ::-1], T); return p, T, np.concatenate(uv), np.concatenate(wt)
def lock(z, col):
    """Åtta hårtestar bredvid varandra med genomskinliga luckor mot spetsen."""
    R = np.random.default_rng(5); o = np.zeros((z, z, 4), np.float32); h = np.zeros((z, z), np.float32); X = (np.arange(z) + .5) / z; Y = np.linspace(0, 1, z); w = 1 / 8
    for k in range(8):
        for i in range(70):
            x0 = R.uniform(.06, .94); e = R.uniform(.62, 1.0); bend = R.normal(0, .10); th = R.uniform(.006, .017) * (1.25 - .4 * (i > 40)); br = R.uniform(.55, 1.25) * (.75 + .5 * i / 70); xs = (k + np.clip(x0 + (x0 * 0 + .5 - x0) * .55 * Y ** 2 + bend * Y ** 1.5, .02, .98)) * w; wd = th * w * np.clip((e - Y) / .35, 0, 1) ** .6; d = np.abs(X[None] - xs[:, None]); m = d < wd[:, None]; m &= (Y < e)[:, None]; o[..., :3] = np.where(m[..., None], rgb(col) * br * (1.05 - .25 * (1 - Y))[:, None, None] * (1 - .5 * (d / np.maximum(wd[:, None], 1e-6)) ** 2)[..., None].clip(.4, 1), o[..., :3]); h = np.where(m, br, h); o[..., 3] = np.maximum(o[..., 3], m)
    bg = o[..., 3] < .5; o[bg, :3] = rgb(col) * .55; o[: int(z * .3), :, 3] = np.maximum(o[: int(z * .3), :, 3], (np.minimum((X * 8) % 1, 1 - (X * 8) % 1) > .10)[None]); return o, bump(h, 1.2)
