"""Marmorstatyer i klassisk stil: ansikte, armar, händer och fötter från våra egna figurer (data/cache/human), kläder och hår skulpterade med avståndsfunktioner.
Kör: python tools/assets/staty.py [dam|kejsare|krus]  ->  public/models/staty_{namn}.glb (noderna L0, L1, L2)."""
import sys, gzip, json, numpy as np; from scipy.spatial import cKDTree; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from sculpt import S, R, V, lin, export
T = dict(f4=np.float32, u1=np.uint8, u4=np.uint32, i1=np.int8)
def figur(n):
    b = gzip.open(f'data/cache/human/{n}.bin').read(); k = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + k]); a = {q: np.frombuffer(b, T[t], c, 4 + k + o) for q, (t, o, c) in h['a'].items()}; return a, h
def pose(n, vrid):
    """Vrider benen (rotationer i världens axlar) och ger punkter, normaler, del och trianglar."""
    a, h = figur(n); P = a['P'].reshape(-1, 3).astype(float); N = a['N'].reshape(-1, 3).astype(float); J = a['J'].reshape(-1, 4); W = a['W'].reshape(-1, 4) / 255.; B = a['B'].reshape(-1, 3).astype(float); M = []
    for i, (b, p) in enumerate(zip(h['bones'], h['parent'])):
        r, t = M[p] if p >= 0 else (np.eye(3), np.zeros(3)); q = vrid.get(b, np.eye(3)); r2 = r @ q; M.append((r2, r @ B[i] + t - r2 @ B[i]))
    Rm = np.stack([m[0] for m in M]); Tm = np.stack([m[1] for m in M]); A = (Rm[J] * W[..., None, None]).sum(1); t = (Tm[J] * W[..., None]).sum(1); led = {b: Rm[i] @ B[i] + Tm[i] for i, b in enumerate(h['bones'])}
    P = np.einsum('nij,nj->ni', A, P) + t; N = np.einsum('nij,nj->ni', A, N); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6); I = a['I'].reshape(-1, 3); return P, N, a['R'], I, led
from scipy.ndimage import gaussian_filter
def in_mesh(s, P, N, I, max_d=.05):
    """Lägger in en yta i rutnätet: avstånd till närmaste punkt, tecken efter normalen."""
    A, B, C = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; ar = np.linalg.norm(np.cross(B - A, C - A), axis=1); r = np.random.default_rng(1); k = r.choice(len(I), 420000, p=ar / ar.sum()); u, v = r.random((2, len(k))); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
    Q = A[k] * (1 - u - v)[:, None] + B[k] * u[:, None] + C[k] * v[:, None]; n = N[I[k, 0]] * (1 - u - v)[:, None] + N[I[k, 1]] * u[:, None] + N[I[k, 2]] * v[:, None]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    t = cKDTree(Q); lo, hi = Q.min(0) - .04, Q.max(0) + .04; g = s.p.reshape(-1, 3); inne = np.all((g > lo) & (g < hi), 1); ix = np.nonzero(inne)[0]; d, j = t.query(g[ix], k=6, distance_upper_bound=max_d, workers=4); f = np.full(len(g), 9., np.float32); ok = np.isfinite(d[:, 0])
    q = g[ix[ok]]; jj = np.minimum(j[ok], len(Q) - 1); w = np.where(np.isfinite(d[ok]), 1 / (d[ok] + 1e-3), 0); nn = (n[jj] * w[..., None]).sum(1); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-6); pp = (Q[jj] * w[..., None]).sum(1) / w.sum(1)[:, None]
    v = q - pp; pr = (v * nn).sum(1); L = np.linalg.norm(v, axis=1); sd = np.where((pr < 0) & (-pr > .45 * L), pr, np.where(pr < 0, L, np.maximum(pr, .3 * L))); f[ix[ok]] = sd; return f.reshape(s.n)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def veck(t, spets=.55):
    """Tygveck: rundade ryggar och smala, djupa rännor. Svarar 0 (botten) till 1 (rygg)."""
    return np.abs(np.sin(t)) ** spets
def tyg(s, x, y, z, rx, rz, topp, bott, antal, djup, fro=0., cx=0., cz=0.):
    """Ett plagg runt kroppen: ellips vars halvaxlar är funktioner av höjden, med veck som djupnar nedåt."""
    a = np.arctan2((x - cx) / rx, (z - cz) / rz); t = np.clip((topp - y) / (topp - bott), 0, 1); am = djup * (.25 + .75 * t); w = a * antal / 2 + .9 * np.sin(a * 3 + fro) + .5 * np.sin(y * 4 + fro + a * 2) * (1 - t); q = np.hypot((x - cx) / rx, (z - cz) / rz); r = np.sqrt(rx * rz)
    f = veck(w) * .62 + veck(w * 1.93 + 1.3 + .6 * np.sin(a * 5 + fro)) * .38; return np.maximum((q - 1) * r - am * (f - .55), np.maximum(y - topp, bott - y)) * .72
def harlock(x, y, z, k=1.): return .006 * np.sin(np.arctan2(x, y - 1.6) * 26 * k + np.sin(z * 60) * 1.2) + .004 * np.sin(z * 150 + np.sin(x * 70) * 1.5)
def grund(P, R0): return P[R0 != 3][:, 1].min()
def huvud(s, P, m, led, g, dam):
    """Hår (skulpterat), band eller lagerkrans. Måtten följer huvudet i figuren."""
    H = P[m]; k = H[(H[:, 1] > led['head'][1] + .02) & (np.hypot(H[:, 0] - led['head'][0], H[:, 2] - led['head'][2]) < .125) & (H[:, 1] < led['head'][1] + .235)]; c = (k.min(0) + k.max(0)) / 2; h = k.max(0) - k.min(0); x, y, z = [s.p[..., i] - c[i] for i in range(3)]; top = k[:, 1].max() - c[1]
    panna = top * .50; bak = z < .02; yta = s.ell(c + [0, .012, -.012], [h[0] / 2 + .012, h[1] / 2 + .012, h[2] / 2 + .008]); v = np.arctan2(x, z + .02)
    if dam:
        lock = .008 * veck(np.arctan2(y - panna * .2, np.abs(x) + .02) * 9 + z * 40, .7) + .003 * np.sin(z * 170 + y * 90); bort = np.maximum(z - .015 - .55 * (y - panna * .75), -(y + top * .62)); s.add(np.maximum(yta - lock, bort), g, .008)
        for q in (-1, 1): s.add(s.cap(c + [q * .012, top * .74, h[2] * .40], c + [q * h[0] * .53, top * .12, h[2] * .10], .017, .021) - .005 * np.sin(y * 210 + q * x * 190), g, .008)
        b = c + V([0, top * .10, -h[2] / 2 - .02]); s.add(s.ell(b, [.052, .046, .046]) - .006 * veck(np.arctan2(y - top * .1, x) * 3 + (z + .1) * 60), g, .012); s.add(np.maximum(np.abs(y - top * .62 - .25 * z) - .007, yta - .016), g, .003)
        for q in (-1, 1): s.add(s.cap(b + V([q * .02, -.03, .01]), [q * .035, led['neck_01'][1] + .01, led['neck_01'][2] - .045], .013, .008) - .003 * np.sin(y * 190), g, .008)
    else:
        lock = .013 * np.maximum(np.sin(v * 15 + np.sin(y * 70) * 1.3) * np.sin(y * 95 + np.sin(v * 9) * 1.4), -.3); bort = np.maximum(z - .03 - .75 * (y - panna * .62), -(y + top * .42)); s.add(np.maximum(yta - lock - .002, bort), g, .008)
        for i in range(26):  # lagerkrans
            for q in (-1, 1):
                u = i / 25 * 2.55; a = V([q * np.sin(u) * (h[0] / 2 + .018), 0, np.cos(u) * (h[2] / 2 + .012)]); y0 = top * (.60 - .10 * (1 - np.cos(u))); d = V([q * np.cos(u), .35 * (-1) ** i, -np.sin(u)]); d /= np.linalg.norm(d); o = c + a + V([0, y0, -.008]); s.add(s.cap(o, o - d * .034, .0075, .003), g, .003)
    return c, h
def utsida(P, I, c):
    """Bara trianglarna ytterst på huvudet (munhåla, näsborrar och ögonhålor tas bort): längst ut i varje riktning från mitten."""
    m = P[I].mean(1) - c; r = np.linalg.norm(m, axis=1); d = m / r[:, None]; t = cKDTree(d); j = t.query_ball_point(d, .045, workers=4); return I[np.array([r[i] > np.sort(r[q])[int(len(q) * .75)] - .007 for i, q in enumerate(j)])]
def huvuddel(P, N, Rg, I, led, g, dam):
    """Huvud och hals i ett eget, finare rutnät."""
    k = P[(Rg == 0) & (P[:, 1] > led['head'][1]) & (np.hypot(P[:, 0] - led['head'][0], P[:, 2] - led['head'][2]) < .125) & (P[:, 1] < led['head'][1] + .235)]; lo, hi = k.min(0), k.max(0); s = S([lo[0] - .05, led['neck_01'][1] + .005, lo[2] - .09], hi + .055, .003); y = s.p[..., 1]
    nar = (np.hypot(P[:, 0] - led['head'][0], P[:, 2] - led['head'][2]) < .17) & (P[:, 1] > led['neck_01'][1] - .03) & (Rg == 0); J = I[nar[I].all(1)]; c = V([led['head'][0], (lo[1] + hi[1]) / 2 + .02, (lo[2] + hi[2]) / 2]); up = P[J].mean(1)[:, 1] > lo[1] - .03; J = np.concatenate([J[~up], utsida(P, J[up], c)])
    skinn(s, P, N, Rg, J, led, g, .006, True); huvud(s, P, Rg == 0, led, g, dam); s.f = np.maximum(gaussian_filter(s.f, .55), led['neck_01'][1] + .02 - y); return s
def skinn(s, P, N, Rg, I, led, g, k=.012, ansikte=False):
    ar = np.isin(Rg, (0, 5)); s.add(in_mesh(s, P, N, I[ar[I].all(1)]), g, k)
    if not ansikte: return ar
    e = P[Rg == 5]; m = e[:, 0] > e[:, 0].mean()
    for q in (e[m], e[~m]): c = q.mean(0); s.add(s.ell(c - [0, 0, .0075], [.0165, .0135, .0135]), g, .003)
    o = e.mean(0); h = P[(Rg == 0) & (np.hypot(P[:, 0] - o[0], P[:, 2] - o[2]) < .05) & (P[:, 1] < o[1] - .055) & (P[:, 1] > o[1] - .085)]; r = V([led['head'][0] - o[0], 0, led['head'][2] - o[2]]); r /= np.linalg.norm(r); m = o + r * .0085 + V([0, -.067, 0]); s.add(s.ell(m, [.024, .010, .0155]), g, .003)  # sluter munnen
    return ar
def armar(sida, over, under, hand=None):
    e = 'r' if sida < 0 else 'l'; q = {f'upperarm_{e}': over, f'lowerarm_{e}': under}
    if hand is not None: q[f'hand_{e}'] = hand
    return q
def bas(s, g, r=.30): x, y, z = [s.p[..., i] for i in range(3)]; s.add(np.maximum(np.maximum(np.hypot(x, z) - r, y - .045), -y), g, .004)
def fotter(s, led, g, y=.045):
    for e in 'lr':
        a, b = led[f'foot_{e}'], led[f'ball_{e}']; d = (b - a) * [1, 0, 1]; d /= np.linalg.norm(d); o = V([-d[2], 0, d[0]]); s.add(s.cap([a[0], y + .045, a[2] - .02], [b[0], y + .022, b[2]], .036, .024), g, .02)
        for i, (t, L) in enumerate(((-.030, .052), (-.012, .058), (.004, .053), (.019, .046), (.033, .036))): c = V([b[0], y + .012, b[2]]) + o * t; s.add(s.cap(c, c + d * L, .0125 if i % 4 == 0 else .0095, .008), g, .006)
def vad(s, x, y, z, hl, bott, g, br=.075, dj=.05):
    """Tyg som hänger ner från underarmen: ett band i slingor (zick-zack) med spetsiga, olika långa flikar."""
    f = np.full(s.n, 9., np.float32); n = 6
    for i in range(n):
        u = (i + .5) / n; x0 = hl[0] + (u - .5) * br * 1.5; z0 = hl[2] - .02 + dj * (.9 if i % 2 else -.7); b = bott + .13 * abs(u - .45) * 2 + (.05 if i % 2 else 0); ut = 1 + .35 * np.clip((hl[1] - y) / (hl[1] - bott), 0, 1); q = np.hypot((x - hl[0] - (x0 - hl[0]) * ut) / .021, (z - z0 - .012 * np.sin(y * 9 + i)) / (.034 + .004 * i)) - 1; f = np.minimum(f, np.maximum(np.maximum(q * .024, b - y), y - hl[1] - .012))
    s.add(f, g, .012)
def dam(krus=False):
    lo = pose('w5', {})[4]; sg = 1 if lo['upperarm_l'][0] > 0 else -1; Q = lambda x=0, y=0, z=0: R('y', y) @ R('x', x) @ R('z', z)
    v = {'head': Q(.10, -.28 * sg, .05 * sg), 'neck_01': Q(.02, -.1 * sg), 'thigh_l': Q(-.38, .10 * sg), 'calf_l': Q(.55), 'spine_01': Q(0, 0, .04 * sg), 'spine_02': Q(0, 0, -.05 * sg)}
    if krus: v.update({'upperarm_r': Q(-.35, 0, -1.55 * sg), 'lowerarm_r': Q(-.9, .3 * sg, -1.0 * sg), 'upperarm_l': Q(-.1, 0, -.42 * sg), 'lowerarm_l': Q(-1.25, .1 * sg, 0)})
    else: v.update({'upperarm_r': Q(-.55, 0, .20 * sg), 'lowerarm_r': Q(-1.0, .7 * sg, .1 * sg), 'upperarm_l': Q(.12, 0, -.50 * sg), 'lowerarm_l': Q(-1.05, -.35 * sg, 0)})
    P, N, Rg, I, led = pose('w5', v); dy = .045 - min(P[Rg == 3][:, 1].min(), 0) - .02; P = P + [0, dy, 0]; led = {k: q + [0, dy, 0] for k, q in led.items()}; g = lin('e9e4da')
    s = S([-.62, -.01, -.42], [.62, 2.12 if krus else 1.92, .62],  .008); x, y, z = [s.p[..., i] for i in range(3)]; bas(s, g); fotter(s, led, g)
    ph, kn, an = led['thigh_l'], led['calf_l'], led['foot_l']; ph2, kn2 = led['thigh_r'], led['calf_r']; pv = (ph + ph2) / 2; ch = led['spine_03']; na = led['neck_01']; ben = np.minimum(s.cap(ph + [0, 0, .01], kn, .088, .066), s.cap(kn, an + [0, .05, 0], .066, .05)); spant = ss(.09, .0, ben)
    # kjortel ner till fötterna, spänd över det böjda knät
    t = np.clip((pv[1] - y) / pv[1], 0, 1); rx = .170 + .02 * np.sin(np.pi * t) + .085 * t ** 2.2; rz = .118 + .05 * t + .06 * t ** 3; kj = tyg(s, x, y, z, rx, rz, pv[1] + .10, .055 + .008 * np.sin(np.arctan2(x, z) * 9), 13, .040 * 1., 1.7, cx=pv[0] * (1 - t) + .0 * t, cz=pv[2] + .02 * t); s.add(kj + .0 * spant, g, .02)
    s.add(ben - .010 * veck(y * 26 + x * 30, .8) * (1 - ss(.0, .5, np.abs(y - kn[1]))), g, .035)
    # liv: axlar till höft med veck som samlas vid axlarna
    ny = na[1]; bal = (np.abs(P[:, 0]) < .150) & (P[:, 1] > pv[1] - .02) & (P[:, 1] < ny + .03) & np.isin(Rg, (0, 1, 7)); kropp = in_mesh(s, P, N, I[bal[I].all(1)], .06); liv = np.minimum(s.ell([ch[0], ch[1] + .03, ch[2] + .012], [.148, .19, .104]), s.ell([pv[0], pv[1] + .06, pv[2] + .005], [.158, .16, .118])); mid = s.cap([pv[0], pv[1] + .10, pv[2]], [ch[0], ch[1], ch[2]], .112, .118); h = np.clip(.5 + .5 * (mid - liv) / .06, 0, 1); liv = mid * (1 - h) + liv * h - .06 * h * (1 - h); liv = np.minimum(liv, np.maximum(kropp, np.abs(x) - .165))
    axel = np.minimum(np.hypot(x - .115, y - ny + .015), np.hypot(x + .115, y - ny + .015)); vk = np.arctan2(np.abs(x) - .105, ny + .06 - y); f = np.where(np.abs(x) > .045, veck(vk * 17 + .5 * np.sin(y * 24), .6), 0) * ss(.0, .06, axel) + veck(np.hypot(x * 1.15, y - ny - .16) * 62, .6) * ss(.10, .03, np.abs(x)) * (z > 0); s.add(np.maximum(liv - .016 - .017 * f, np.maximum(y - ny - .005, np.where(z > 0, (y - (ny - .060 + 5 * x * x)) * .7, y - ny + .03))), g, .005)
    for q in (-1, 1): s.add(s.ell([led['upperarm_l'][0] * .78 * q * np.sign(led['upperarm_l'][0]), led['upperarm_l'][1] + .050, led['upperarm_l'][2] + .012], [.020, .016, .020]), g, .008)
    # överfall som slutar vid höften, bälte
    a = np.arctan2(x, z); ko = pv[1] - .06 + .022 * np.sin(a * 7 + 1) - .035 * np.abs(np.sin(a * 1.5)); b0 = pv[1] + .165; ut = .176 + .03 * np.clip((b0 - y) / .22, 0, 1); s.add(tyg(s, x, y, z, ut, ut * .74, b0 + .03, -9, 17, .020, .4, cx=pv[0], cz=pv[2]) if False else np.maximum(tyg(s, x, y, z, ut, ut * .76, b0 + .03, pv[1] - .16, 17, .026, .4, cx=pv[0], cz=pv[2] + .004), ko - y), g, .012); s.add(np.maximum(np.abs(np.hypot((x - pv[0]) / 1.36, (z - pv[2]) / 1.0) - .116) - .012, np.abs(y - b0 - .012) - .012), g, .006)
    # mantel: rulle snett över höften, upp över vänster axel, och ett stycke som hänger över armen
    hl = led['lowerarm_l'] * .35 + led['hand_l'] * .65; L = [V([-.19 * sg, pv[1] + .02, pv[2] + .02]), V([-.07 * sg, pv[1] - .06, pv[2] + .155]), V([.09 * sg, pv[1] - .01, pv[2] + .165]), hl + [0, .02, 0]]; L2 = [V([-.19 * sg, pv[1] + .02, pv[2] + .02]), V([-.10 * sg, pv[1] + .03, pv[2] - .15]), V([.10 * sg, pv[1] + .14, pv[2] - .15]), hl + [0, .02, -.03]]
    vr = .012 * veck((x * .8 + y * 1.2 + z) * 34 + 2 * np.sin(x * 9), .6)
    for K in (L, L2):
        for A, B in zip(K, K[1:]): s.add(s.cap(A, B, .036, .040) - vr, g, .035)
    vad(s, x, y, z, hl + V([0, .015, 0]), .34, g)
    # tyg över framsidan av höften (manteln faller i bågar från höften)
    bg = np.hypot((x - .20 * sg) * 1.25, (y - pv[1] - .16) * .8); mt = np.maximum(np.maximum(tyg(s, x, y, z, rx + .018, rz + .018, pv[1] + .02, .30 + .22 * ss(-.2, .2, x * sg), 7, .012, 2., cx=pv[0] * (1 - t), cz=pv[2] + .02 * t) - .013 * veck(bg * 44 + 1.1 * np.sin(x * 13 + z * 9), .55), -9 + y), y - pv[1] - .02); s.add(mt, g, .012)
    HD = huvuddel(P, N, Rg, I, led, g, True); hu = (np.hypot(P[:, 0] - led['head'][0], P[:, 2] - led['head'][2]) < .17) & (P[:, 1] > led['neck_01'][1] + .06); skinn(s, P, N, Rg, I[~hu[I].any(1)], led, g, .006); klipp = np.where(np.hypot(x - led['head'][0], z - led['head'][2]) < .14, y - led['neck_01'][1] - .028, -9)
    if krus: hd = (led['hand_r'] + led['middle_01_r']) / 2; c = V([hd[0] * .80, hd[1] + .10, hd[2] - .02]); q = np.hypot(x - c[0], z - c[2]); yy = y - c[1]; prof = np.interp(yy, [-.16, -.13, -.05, .04, .10, .135, .16, .18], [.040, .055, .098, .108, .078, .048, .050, .066]); s.add(np.maximum(np.maximum(q - prof, np.abs(yy - .005) - .17), -(np.maximum(q - prof + .012, .165 - yy))) * .6, g, .006)
    s.f = gaussian_filter(np.maximum(s.f, klipp), .7); return [(s, .62), (HD, .38)], (.42, .0)
def krus(): return dam(True)
def kejsare():
    lo = pose('cole_bar', {})[4]; sg = 1 if lo['upperarm_l'][0] > 0 else -1; Q = lambda x=0, y=0, z=0: R('y', y) @ R('x', x) @ R('z', z)
    v = {'head': Q(-.04, -.30 * sg, 0), 'thigh_l': Q(-.26, .10 * sg), 'calf_l': Q(.40), 'upperarm_r': Q(-1.15, .15 * sg, .35 * sg), 'lowerarm_r': Q(-.75, 0, 0), 'hand_r': Q(.1), 'index_01_r': Q(-.1), 'middle_01_r': Q(.35), 'ring_01_r': Q(.6), 'pinky_01_r': Q(.7), 'upperarm_l': Q(.02, 0, -.55 * sg), 'lowerarm_l': Q(-1.35, -.45 * sg, 0)}
    P, N, Rg, I, led = pose('cole_bar', v); dy = .045 - min(P[Rg == 3][:, 1].min(), 0) - .02; P = P + [0, dy, 0]; led = {k: q + [0, dy, 0] for k, q in led.items()}; g = lin('e9e4da')
    s = S([-.66, -.01, -.42], [.66, 2.10, .78],  .0085); x, y, z = [s.p[..., i] for i in range(3)]; bas(s, g, .33); fotter(s, led, g)
    ph, kn, an = led['thigh_l'], led['calf_l'], led['foot_l']; ph2 = led['thigh_r']; pv = (ph + ph2) / 2; ch = led['spine_03']; na = led['neck_01']; ny = na[1]; ben = np.minimum(s.cap(ph + [0, 0, .01], kn, .095, .072), s.cap(kn, an + [0, .06, 0], .072, .054))
    for e in 'lr': s.add(s.cap(led[f'calf_{e}'], led[f'foot_{e}'] + [0, .03, 0], .055, .040), g, .02)
    t = np.clip((pv[1] - y) / pv[1], 0, 1); rx = .185 + .05 * t; rz = .135 + .055 * t; s.add(tyg(s, x, y, z, rx, rz, pv[1] + .1, .14 + .012 * np.sin(np.arctan2(x, z) * 7), 11, .034, .6, cx=pv[0], cz=pv[2] + .015 * t), g, .02); s.add(ben - .008 * veck(y * 22 + x * 26, .8), g, .035)
    liv = np.minimum(s.ell([ch[0], ch[1] + .05, ch[2] + .012], [.196, .20, .128]), s.cap([pv[0], pv[1] + .02, pv[2]], [ch[0], ch[1], ch[2]], .142, .150)); s.add(np.maximum(liv - .012 - .010 * veck(np.hypot(x * .9, y - ny - .13) * 40, .7) * (z > 0) - .008 * veck(x * 60, .7) * (z <= 0), np.maximum(y - ny - .015, -(x * sg) - .02 - (y - pv[1] - .1) * .1)), g, .012)
    for e, q in (('l', sg),): a0 = led[f'upperarm_{e}']; b0 = led[f'lowerarm_{e}']; s.add(s.cap(a0, a0 * .42 + b0 * .58, .072, .078) - .010 * veck((x * q + y - z) * 40, .6), g, .03)
    # togan: från vänster axel ner över framsidan, runt höger höft och tillbaka över vänster underarm
    c = V([.17 * sg, ny + .02]); bg = np.hypot((x - c[0]) * 1.35, (y - c[1]) * .78); bag = .015 * veck(bg * 36 + 1.0 * np.sin(x * 12 + z * 8), .55); rxt, rzt = rx + .030, rz + .030; a = np.arctan2(x, z)
    kant = .32 + .20 * ss(-.05 * sg, -.25 * sg, x * 1.) if sg > 0 else .32 + .20 * ss(.05, .25, x); sk = np.maximum(np.maximum((np.hypot((x - pv[0]) / rxt, (z - pv[2]) / rzt) - 1) * np.sqrt(rxt * rzt) - bag, kant - y), y - pv[1] - .12) * .75; s.add(sk, g, .015)
    vr = .013 * veck((x * sg * .9 - y * 1.1 + z * .5) * 36, .6); hl = led['lowerarm_l'] * .5 + led['hand_l'] * .5; ax = V([.135 * sg, ny + .005, na[2] + .02])
    for K, r in (([V([-.215 * sg, pv[1] + .02, pv[2]]), V([-.10 * sg, pv[1] + .02, pv[2] + .185]), V([.06 * sg, pv[1] + .16, pv[2] + .185]), hl + [0, .015, 0]], .046), ([ax, V([.10 * sg, ch[1] + .03, ch[2] + .135]), V([.02 * sg, pv[1] + .12, pv[2] + .175]), V([-.12 * sg, pv[1] - .02, pv[2] + .17])], .046), ([ax, V([.12 * sg, ch[1], ch[2] - .12]), V([-.06 * sg, pv[1] + .16, pv[2] - .16]), V([-.215 * sg, pv[1] + .02, pv[2]])], .05)):
        for A, B in zip(K, K[1:]): s.add(s.cap(A, B, r, r) - vr, g, .045)
    s.add(np.maximum(liv - .030 - bag, np.maximum(-(x * sg) + .03 + (ny - y) * -.55, y - ny - .02)), g, .015)
    vad(s, x, y, z, hl + V([0, .015, 0]), .30, g, .095, .06)
    HD = huvuddel(P, N, Rg, I, led, g, False); hu = (np.hypot(P[:, 0] - led['head'][0], P[:, 2] - led['head'][2]) < .17) & (P[:, 1] > led['neck_01'][1] + .06); skinn(s, P, N, Rg, I[~hu[I].any(1)], led, g, .006); klipp = np.where(np.hypot(x - led['head'][0], z - led['head'][2]) < .11, y - led['neck_01'][1] - .028, -9); s.f = gaussian_filter(np.maximum(s.f, klipp), .7); return [(s, .62), (HD, .38)], (.42, .0)
def farao():
    """Egyptisk staty: vänster ben fram, armarna längs sidorna, randig huvudduk, lösskägg och veckat höftskynke."""
    lo = pose('cole_bar', {})[4]; sg = 1 if lo['upperarm_l'][0] > 0 else -1; Q = lambda x=0, y=0, z=0: R('y', y) @ R('x', x) @ R('z', z); v = {'thigh_l': Q(-.24), 'calf_l': Q(.06), 'thigh_r': Q(.10)}
    for e, q in (('l', -sg), ('r', sg)):
        a = lo[f'lowerarm_{e}'] - lo[f'upperarm_{e}']; b = lo[f'hand_{e}'] - lo[f'lowerarm_{e}']; t = V([-q * .10, -1, 0.02]); t /= np.linalg.norm(t); r1 = mot(a, t); v[f'upperarm_{e}'] = r1; v[f'lowerarm_{e}'] = r1.T @ mot(r1 @ b, V([-q * .02, -1, .05]) / np.linalg.norm([.02, 1, .05]) ) @ r1; [v.__setitem__(f'{f}_{k}_{e}', Q(0, 0, q * 1.1) if f != 'thumb' else np.eye(3)) for f in ('index', 'middle', 'ring', 'pinky') for k in ('01', '02')]
    P, N, Rg, I, led = pose('cole_bar', v); dy = .10; P = P + [0, dy, 0]; led = {k: q + [0, dy, 0] for k, q in led.items()}; g = lin('e9e4da'); s = S([-.52, -.01, -.42], [.52, 2.16, .62], .0085); x, y, z = [s.p[..., i] for i in range(3)]
    s.add(s.box([0, .05, .06], [.30, .05, .42], .008), g, .004); s.add(s.box([0, .86, -.20], [.13, .82, .055], .01), g, .02); ph = (led['thigh_l'] + led['thigh_r']) / 2; ny = led['neck_01'][1]
    for e in 'lr':
        h, k, f, b = led[f'thigh_{e}'], led[f'calf_{e}'], led[f'foot_{e}'], led[f'ball_{e}']; s.add(s.cap(h, k + [0, .02, 0], .088, .060), g, .02); s.add(s.cap(k, [f[0], .17, f[2]], .058, .040), g, .02); s.add(s.ell((k * .62 + f * .38) - [0, 0, .022], [.050, .11, .050]), g, .02); s.add(s.cap([f[0], .148, f[2] - .02], [f[0], .128, f[2] + .14], .040, .028), g, .02)
        for i in range(5): t = (i - 2) * .016; s.add(s.cap([f[0] + t, .116, f[2] + .14], [f[0] + t, .114, f[2] + .185 - abs(i - 1.5) * .006], .010, .008), g, .005)
    a = np.arctan2(x, z - ph[2]); t = np.clip((ph[1] + .09 - y) / .44, 0, 1); q = np.hypot((x - ph[0]) / (.182 + .03 * t), (z - ph[2] - .02 * t) / (.125 + .085 * t)); s.add(np.maximum((q - 1) * .15 - .006 * veck(a * 26, .7), np.maximum(y - ph[1] - .09, ph[1] - .35 - y)) * .8, g, .006); s.add(np.maximum(s.box([0, ph[1] - .13, ph[2] + .175], [.060, .20, .02], .008, R('x', -.10)) - .003 * veck(y * 90, .8), -9 + y), g, .006); s.add(np.maximum(np.abs((q - 1) * .15) - .012, np.abs(y - ph[1] - .075) - .020), g, .004)
    ch = led['spine_03']; s.add(s.cap([ph[0], ph[1] + .06, ph[2] + .012], [ch[0], ch[1] - .02, ch[2] + .022], .118, .124), g, .06); s.add(s.ell([ch[0], ch[1] + .02, ch[2] + .01], [.150, .15, .108]), g, .05)
    for q in (-1, 1): s.sub(s.cap([q * .012, ph[1] + .12, ph[2] + .118], [q * .010, ch[1] - .03, ch[2] + .124], .006), .02)
    HD = S([-.22, ny + .005, -.24], [.22, 2.14, .26], .0036); X, Y, Z = [HD.p[..., i] for i in range(3)]; hn = np.hypot(P[:, 0] - led['head'][0], P[:, 2] - led['head'][2]) < .17; J = I[(hn & (P[:, 1] > ny - .03) & (Rg == 0))[I].all(1)]; H = P[(Rg == 0) & (P[:, 1] > led['head'][1]) & hn]; lo, hi = H.min(0), H.max(0); c = V([led['head'][0], (lo[1] + hi[1]) / 2 + .02, (lo[2] + hi[2]) / 2]); up = P[J].mean(1)[:, 1] > lo[1] - .03; J = np.concatenate([J[~up], utsida(P, J[up], c)]); skinn(HD, P, N, Rg, J, led, g, .006, True)
    def nemes(s_, x, y, z):
        k = c; w = .098 + .085 * ss(k[1] + .06, k[1] - .14, y); kupa = np.maximum(np.hypot(x / w, (z - k[2] + .012) / .118) - 1, 0 * x - 1) * .10; topp = s_.ell(k + [0, .035, -.006], [.106, .120, .124]); duk = np.where(y > k[1] + .035, topp, kupa); r = .0035 * np.sin(y * 330 + np.abs(x) * 110); fram = z - (k[2] + .062 - .75 * np.maximum(k[1] - .02 - y, 0) * 0 - .16 * np.abs(x)); pn = np.where(y > k[1] + .070, -9., fram); f = np.maximum(np.maximum(duk - r, pn), k[1] - .20 - y); return f
    HD.add(nemes(HD, X, Y, Z), g, .004); HD.add(np.maximum(np.abs(Y - c[1] - .072) - .010, np.abs(HD.ell(c + [0, .035, -.006], [.106, .120, .124])) - .006), g, .003); HD.add(HD.cap([0, c[1] + .075, c[2] + .118], [0, c[1] + .135, c[2] + .135], .010, .013), g, .006); HD.add(HD.cap([0, lo[1] + .012, hi[2] - .045], [0, lo[1] - .085, hi[2] - .035], .013, .019) - .002 * np.sin(Y * 260), g, .005)
    for q in (-1, 1): s.add(s.box([q * .118, ny - .055, led['neck_01'][2] + .085], [.044, .125, .016], .01, R('x', -.12)) - .0035 * np.sin(y * 330), g, .012)
    s.add(nemes(s, x, y, z), g, .01); s.add(np.maximum(np.maximum(np.abs(np.hypot(x, y - ny - .03) - .13) - .055, np.abs(z - led['neck_01'][2] - .075 + .35 * np.maximum(y - ny + .05, 0)) - .045) - .003 * np.sin(np.hypot(x, y - ny - .03) * 280), 9 * (y > ny)), g, .02)
    skinn(s, P, N, Rg, I[~((hn & (P[:, 1] > ny + .06))[I].any(1))], led, g, .006); klipp = np.where(np.hypot(x, z - led['head'][2]) < .21, y - ny - .022, -9); s.f = gaussian_filter(np.maximum(s.f, klipp), .7); HD.f = np.maximum(gaussian_filter(HD.f, .55), ny + .014 - Y); return [(s, .62), (HD, .38)], (.6, .0)
def mot(a, b):
    """Vridningen som tar riktning a till riktning b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = a @ b; K = V([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
if __name__ == '__main__':
    for n in sys.argv[1:] or ['dam', 'kejsare', 'krus', 'farao']: export('staty_' + n, *globals()[n](), (15000, 5000, 1300))
