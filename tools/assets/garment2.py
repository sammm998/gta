"""Garderoben, del två: T-shirt, piké, skjorta, linne, jeans, chinos, shorts, kjol, solglasögon, hattar. Allt är eget: skuret ur kroppens yta, utslätat som tyg och målat i kroppens UV-karta (se garment.py). Enhet: 1 = 10 cm."""
import numpy as np; from PIL import Image, ImageDraw, ImageFont, ImageFilter
from garment import Cut, norms, noise, fbm, ss, bump, rgb, polar, relax
NONE = 'b8b8b8'  # grå: färgas per person i spelet
rgba = lambda C: np.concatenate([C, np.ones(C.shape[:2] + (1,))], -1).astype(np.float32).clip(0, 1)
line = lambda d, w: np.exp(-(d / w) ** 2)
class Obj:
    """En egen bit med färdiga hörn, vikter och UV."""
    def __init__(s, p, w, tri, uv): s.p, s.w, s.tri, s.tt, s.uv = np.asarray(p, float), np.asarray(w, float), np.asarray(tri), np.asarray(tri), np.asarray(uv, float)
def axis(p, a, b):
    """Läget längs en arm eller ett ben, avståndet från dess mitt och riktningen utåt."""
    d = b - a; L = np.linalg.norm(d); d = d / L; q = p - a; t = q @ d; r = q - t[..., None] * d; n = np.linalg.norm(r, axis=-1); return t, n, r / (n[..., None] + 1e-9), L
def font(n):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()
def print_(kind):
    """Eget tryck på bröstet: gråskala, 512 × 512, mitten av bröstet i mitten."""
    im = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(im); T = lambda t, y, n: d.text((256, y), t, 255, font(n), anchor='mm')
    if kind == 'city': T('LAS VEGAS', 210, 76); d.rectangle((40, 262, 472, 270), fill=255); T('NEVADA', 312, 58); d.polygon([(256, 60), (270, 104), (316, 104), (279, 130), (293, 174), (256, 147), (219, 174), (233, 130), (196, 104), (242, 104)], fill=255)
    elif kind == 'sun':
        for i in range(9): y = 90 + i * 26; w = np.sqrt(max(0, 130 ** 2 - (y - 200) ** 2)); d.rectangle((256 - w, y, 256 + w, y + 24 - i * 2), fill=230)
        T('DESERT CLUB', 372, 54)
    elif kind == 'num': T('24', 260, 330)
    elif kind == 'dice':
        for x, y, a in ((190, 250, 12), (330, 270, -14)):
            q = Image.new('L', (170, 170), 0); e = ImageDraw.Draw(q); e.rounded_rectangle((10, 10, 160, 160), 26, fill=255); [e.ellipse((u - 14, v - 14, u + 14, v + 14), fill=0) for u, v in ((48, 48), (122, 122), (85, 85), (48, 122), (122, 48))]; q = q.rotate(a, expand=True); im.paste(q, (x - q.size[0] // 2, y - q.size[1] // 2), q)
    elif kind == 'small': d.ellipse((330, 150, 382, 202), fill=255); d.rectangle((350, 170, 362, 182), fill=0)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
def flowers(U, nx, seed=0):
    """Hawaiimönster: stora blommor och blad. U.x går runt kroppen 0..nx och möter sig själv. Ger (blomma, blad, blommans mitt)."""
    fl = np.zeros(U.shape[:2]); lf = fl.copy(); ce = fl.copy(); i0 = np.floor(U)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            i = i0 + [dx, dy]; ix = i[..., 0] % nx; h = lambda k: (np.sin(ix * 127.1 + i[..., 1] * 311.7 + k * 74.7 + seed) * 43758.5453) % 1; c = i + .5 + np.stack([h(1) - .5, h(2) - .5], -1) * .62; q = U - c; r = np.hypot(q[..., 0], q[..., 1]); t = np.arctan2(q[..., 1], q[..., 0]) + h(3) * 6.28; R = (.30 + .10 * h(4)); pet = R * (.56 + .44 * np.abs(np.cos(t * 2.5)) ** .7); isf = h(5) > .42
            fl = np.where(isf, np.maximum(fl, ss(pet, pet - .03, r) * (.72 + .28 * ss(0, R, r))), fl); ce = np.where(isf, np.maximum(ce, ss(.07, .05, r)), ce)
            u = q[..., 0] * np.cos(h(3) * 6.28) + q[..., 1] * np.sin(h(3) * 6.28); v = -q[..., 0] * np.sin(h(3) * 6.28) + q[..., 1] * np.cos(h(3) * 6.28); wl = .17 * np.clip(1 - (u / .5) ** 2, 0, 1); cut = np.abs(np.sin(u * 34 + np.abs(v) * 22)) > .30; lf = np.maximum(lf, ss(wl, wl - .02, np.abs(v)) * cut * (~isf | (h(6) > .5)) * .8)
    return fl, lf * (fl < .05), ce
def top(P, W, VT, F, FT, J, z, no, col=None, neck='crew', sleeve=.62, fit=1., length=0., pat=None, art=None, col2=None, women=False, crop=0., tuck=False, waist=False, fix=False):
    """Tröja eller skjorta. sleeve = andel av överarmen (0 = linne), neck crew | v | scoop | polo | shirt, fit 0 = åtsittande, 1 = ledig, 1.5 = vid. pat: None | stripe | hawaii | plaid | band."""
    nk, sh, el, hip, sp, wa = J['neck_01'], J['upperarm_l'], J['lowerarm_l'], J['thigh_l'], J['spine_02'], J['spine_01']; bot = wa[1] - .12 if waist else hip[1] + .60 if tuck else hip[1] + .02 - length + crop; mir = lambda p: np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1); tank = sleeve <= .01
    ha = J['hand_l']; L1, L2 = np.linalg.norm(el - sh), np.linalg.norm(ha - el); slen = L1 * sleeve if sleeve <= 1 else L1 + L2 * (sleeve - 1); long_ = sleeve > 1.3
    def ax2(q):  # hela armen: överarm och underarm i en följd
        t, r, d, _ = axis(q, sh, el); t2, r2, d2, _ = axis(q, el, ha); u = (t > L1 * .8) & (t2 > 0) & (r2 < r + .15) | (t > L1 * 1.02); return np.where(u, L1 + t2, t), np.where(u, r2, r), np.where(u[..., None], d2, d)
    def armof(p): t, r, d = ax2(mir(p)); return t, r, (r < 1.05) & (t > .12) & (np.abs(p[..., 0]) > sh[0] - .30)
    nd = {'crew': (.60, .60, .20), 'polo': (.62, .62, .18), 'shirt': (.62, .74, .18), 'v': (.70, 1.35, .22), 'scoop': (.86, 1.20, .50), 'strap': (.92, 1.25, .95)}[neck]  # halsringning: halva bredden, djup fram, djup bak
    strap = 1.30 if women else 1.42
    def field(p):
        x = np.abs(p[:, 0]); y = p[:, 1]; fr = p[:, 2] > nk[2] - .12; d = np.where(fr, nd[1], nd[2]); base = nk[1] + (.02 if neck in ('crew', 'polo', 'shirt') else -.10); g = base - y; e = (np.sqrt((x / nd[0]) ** 2 + (np.maximum(g, 0) / d) ** 2) - 1) * np.minimum(nd[0], d)
        if neck == 'v': e = np.where(fr, (x / nd[0] + np.maximum(g, 0) / d - 1) * nd[0] * d / np.hypot(nd[0], d), e)
        ring = np.where(g > 0, e, x - nd[0]); ring = np.where(y > base + .5, -np.abs(y - base), ring); ring = np.where(y < sh[1] - 1.8, 9., ring); t, r, arm = armof(p)
        if tank: out = np.where(y > sh[1] - 1.55, strap + .72 * ss(sh[1] - .35, sh[1] - 1.55, y) ** 1.6 - x, 9.)
        else: out = np.where(arm, slen - t, 9.)
        return np.minimum(np.minimum(out, ring), y - bot - (0 if tuck else .06 * np.cos(np.arctan2(p[:, 0], p[:, 2]) * 2)))
    c = Cut(P, W, VT, F, FT, field, 1, no); c.raw = field; t, r, arm = armof(c.p); tor = ~arm; y = c.p[:, 1]; low = ss(sh[1] - 1.2, hip[1] + .6, y) * tor; al = ss(.15, min(slen, L1) + .05, t) * (1 - .45 * ss(L1, slen, t) * long_) * arm if not tank else 0 * y
    ch_ = (np.abs(np.abs(c.p[:, 0]) - .95) < .85) & (c.p[:, 2] > sp[2] + .3) & (y < sh[1] - .7) & (y > sh[1] - 3.0) & tor; b0 = c.p.copy(); c.smooth(30, .5); wt_ = relax(c, (ch_ * 1.)[:, None], 6); c.p = b0 * (1 - wt_) + (c.p + c.n * .05) * wt_; c.base = np.where(wt_ > .05, c.p, c.base); tk = ss(wa[1] + .5, wa[1] - .2, y) if tuck else 0
    c.p += c.n * (.035 + .02 * fit * (1 - tk) - .02 * tk + (.04 + .20 * fit) * low * (1 - tk) + .17 * fit * al)[:, None]; c.smooth(int(16 + 26 * min(fit, 1.2)), .5, .035 - .02 * tk + .07 * fit * low * (1 - tk) + .05 * fit * al)
    ce = np.array([0, 0, sp[2]]); a = polar(c.p, ce); rr = np.hypot(c.p[:, 0], c.p[:, 2] - ce[2])
    if fit > .25:  # tyget hänger från bröst och skulderblad
        y1 = sh[1] - (1.75 if women else 1.55); ch = (np.abs(y - y1) < .45) & c.used & tor; bins = np.linspace(-np.pi, np.pi, 41); mid = (bins[1:] + bins[:-1]) / 2; pr = np.array([rr[ch & (np.abs((a - m + np.pi) % (2 * np.pi) - np.pi) < .14)].max(initial=0) for m in mid]); pr = np.where(pr == 0, pr[pr > 0].mean(), pr); pr = (np.roll(pr, 1) + pr * 2 + np.roll(pr, -1)) / 4
        want = np.interp(a, mid, pr, period=2 * np.pi) * (.97 - (.12 if women else .06) * ss(y1, wa[1], y)); g = min(1, fit) * (1 - (.85 * ss(wa[1] + .8, wa[1] - .1, y) if tuck else 0)); k = np.where((y < y1) & tor, 1 + (np.maximum(1, want / np.maximum(rr, .1)) - 1) * g, 1); c.p[:, 0] *= k; c.p[:, 2] = ce[2] + (c.p[:, 2] - ce[2]) * k; c.smooth(9, .5, .04)
    # veck: lodräta från bröstet, sneda från armhålan, tvärs över ärmen
    a = polar(c.p, ce); y = c.p[:, 1]; rad = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); sd = fit * 7.3 + slen; f1 = (fbm(np.stack([a * 2.3 + 9 + sd, y * .30, a * 0 + 3], 1), 3) - .5) * 2; f2 = (fbm(np.stack([a * 1.4 + y * .6 + 20, y * 1.0 - a * .5 + sd, a * 0 + 8], 1), 3) - .5) * 2; am = np.exp(-((np.hypot(np.abs(c.p[:, 0]) - (sh[0] - .1), y - (sh[1] - .95)) / 1.1) ** 2)); f3 = (fbm(np.stack([(np.abs(c.p[:, 0]) * .8 + y) * 2.6 + 4, c.p[:, 0] * .5, c.p[:, 2] * .4 + sd], 1), 2) - .5) * 2
    amt = .35 + .75 * min(fit, 1.5); c.p += rad * (((f1 * .17 + f2 * .14) * low + f2 * .03 * ss(0, .4, c.f)) * tor * amt + f3 * am * .085 * amt * ss(0, .35, c.f))[:, None]
    if not tank: q = mir(c.p); tt, rn, dr = ax2(q); dr = dr * np.stack([np.sign(c.p[:, 0]), 1 + 0 * y, 1 + 0 * y], 1); f4 = (fbm(np.stack([tt * 1.9 + 3, dr[:, 1] * .9 + tt * .8, dr[:, 2] * .9 + np.sign(c.p[:, 0]) * 3], 1), 2) - .5) * 2; c.p += dr * (f4 * .10 * al * amt * (np.abs(slen - t) > .1) * (1 + .5 * line(t - L1, .5)))[:, None]
    c.smooth(2, .35, .03); c.w = relax(c, c.w, 6); h0 = ((c.p - c.base) * c.n).sum(1); hs = relax(c, h0[:, None], 14)[:, 0]; n0 = len(h0); col_ = None
    if neck in ('polo', 'shirt'): col_ = collar(c, nk, sh, neck, W.shape[1])
    c.f = c.rimdist(); c.hem(.03, .26); pad = lambda v: np.concatenate([v, np.zeros(len(c.p) - n0)]); (p, f, h, am_, pw), m = c.bake(z, c.base, c.f, pad(h0 - hs), pad(arm * 1.), c.p); f, h, am_ = f[..., 0], h[..., 0], am_[..., 0]; X, Y, Z = p[..., 0], p[..., 1], p[..., 2]; a = np.arctan2(X, Z - sp[2]); B = rgb(col or NONE); B2 = rgb(col2) if col2 else np.minimum(B * 1.0 + .0, 1) * .55
    knit = fbm(p * [120, 60, 120], 2); hea = fbm(p * 9 + 3, 3); C = np.broadcast_to(B, p.shape) * (.93 + .10 * knit + .05 * (hea - .5))[..., None]
    if pat == 'stripe': s = (np.sin(Y * 9.0) > .25)[..., None]; C = np.where(s, C * (B2 / B), C)
    if pat == 'band': s = ((Y > sh[1] - 1.75) & (Y < sh[1] - .95) & (am_ < .5))[..., None]; C = np.where(s, C * (B2 / B), C)
    ap = (np.hypot(np.abs(X) - sh[0] - .55, (Y - sh[1] + .4) * .62) < .95) | (np.abs(X) > sh[0] + .55)  # innanför ärmsömmen
    if pat == 'plaid': u, v = np.sin(np.where(ap, Z * 9, a * 15)), np.sin(Y * 8.4); k = (.5 + .5 * np.tanh(u * 6)) * .5 + (.5 + .5 * np.tanh(v * 6)) * .5; th = line(np.abs(np.sin(np.where(ap, Z * 4.5, a * 7.5) + .8)), .05) + line(np.abs(np.sin(Y * 4.2 + .8)), .05); C = C * (1 - .62 * k)[..., None] + .22 * np.clip(th, 0, 1)[..., None]
    if pat == 'hawaii': tq, _, dq = ax2(mir(p)); UU = np.where(ap[..., None], np.stack([np.arctan2(dq[..., 1], dq[..., 2]) / 6.2832 * 5 + 5 * (X > 0) + 5, tq * 1.02], -1), np.stack([(a / 6.2832 + .5) * 10, Y * 1.02], -1)); fl, lf, cc = flowers(UU, 10, 3); C = C * .55; C = C * (1 - lf[..., None]) + np.array([.26, .29, .25]) * lf[..., None]; C = C * (1 - ss(0, .3, fl)[..., None]) + np.array([.98, .95, .92]) * fl[..., None]; C = C * (1 - cc[..., None]) + np.array([.80, .62, .22]) * cc[..., None]
    fr = Z > sp[2]
    if art: q = print_(art); sz = 2.5 if art != 'num' else 2.9; PX, PY = pw[..., 0], pw[..., 1]; u = np.clip((PX / sz + .5) * 511, 0, 511).astype(int); v = np.clip(((sh[1] - (1.15 if women else 1.35) - PY) / sz + .5) * 511, 0, 511).astype(int); k = q[v, u] * fr * (am_ < .5) * (np.abs(PX) < sz / 2) * (.86 + .14 * (knit > .42)); C = C * (1 - k[..., None]) + (np.array([.96, .95, .92]) if B.mean() < .5 or col is None else np.array([.12, .13, .16])) * k[..., None]
    ribw = .15 if neck in ('crew', 'v', 'scoop') else .02; nb = (Y > sh[1] - 1.9) & (np.abs(X) < nd[0] + .30) & (am_ < .5); rim = (1 - ss(ribw, ribw + .012, f)) * nb; hemd = np.minimum(np.abs(f - .20), np.abs(f - .235)); st = line(hemd, .009) * (np.sin((X + Y * 1.3 + Z) * 120) > -.3) * ~nb; nst = line(f - ribw - .03, .009) * nb * (np.sin((X + Z) * 120) > -.3) if ribw > .1 else 0 * f; edge = line(f - .245, .02) * ~nb
    sho = line(np.where(np.abs(X) > .5, np.abs(p @ np.array([0, 0, 1.]) - nk[2] + .10), 9.), .013) * (Y > sh[1] - .1); hole = line(np.abs(np.hypot(np.abs(X) - sh[0] - .55, (Y - sh[1] + .4) * .62) - .95), .014) * (am_ < .5) * (np.abs(X) < sh[0] + .2) * (Y > sh[1] - 1.2) if not tank else 0 * f; pl = 0 * f; btn = 0 * f
    if neck in ('polo', 'shirt'):
        yb = bot if neck == 'shirt' else sh[1] - 1.65; ok = fr & (Y > yb) & (am_ < .5); pl = (line(np.abs(X - .0) - .15, .012)) * ok; op = line(X - .15, .02) * ok; pl = np.maximum(pl, op); bs = .82 if neck == 'shirt' else .42; yo = (sh[1] - .55 - Y) % bs - bs / 2; btn = ss(.062, .05, np.hypot(X, yo)) * ok
        if neck == 'shirt': pk = np.maximum(np.abs(X - .92) / .46, np.abs(Y - (sh[1] - 1.55)) / .52); st = np.maximum(st, line(pk - 1, .03) * fr * (am_ < .5) * (pat != 'hawaii') + line(pk - .93, .02) * .5 * fr * (am_ < .5) * (pat != 'hawaii'))
    if pat == 'vest':  # väst och slips målade på skjortan
        vb = sh[1] - 2.35; vee = .16 + .60 * np.clip((Y - vb) / (nk[1] - .2 - vb), 0, 1); inv = (np.hypot(np.abs(X) - sh[0] - .55, (Y - sh[1] + .4) * .62) > .92) & (np.abs(X) < sh[0] + .55) & ((am_ < .5) | (np.abs(X) < sh[0])) & (np.abs(X) > np.where(fr & (Y > vb), vee, -1)) & ((np.abs(X) > .55) | ~fr | (Y < sh[1] + .3)) & ((f > .10) | (Y < bot + .6)); ti = fr & (np.abs(X) < .085 + .05 * np.clip((nk[1] - Y) / 2.2, 0, 1)) & (Y > vb - .1) & (Y < nk[1] - .62) & (am_ < .5); C = np.where(inv[..., None], rgb('1a1b20') * (.9 + .2 * knit)[..., None], C); ed = line(np.where(fr & (Y > vb), np.abs(X) - vee, 9), .02); H_ = inv * 2.5; C = np.where(ti[..., None], rgb(col2 or '6a1c26') * (.9 + .2 * knit)[..., None], C); btn = ss(.055, .045, np.hypot(X, (vb - .1 - Y) % .55 - .27)) * fr * (Y < vb - .02) * (Y > bot + .3); C = C * (1 - ed * .3)[..., None]; pl = line(np.abs(X - .10), .012) * fr * (Y < vb); st = st * 0; wsl = line(Y - wa[1] - .2, .02) * inv
    if long_: tq, _, _ = ax2(mir(p)); cu = line(slen - .55 - tq, .015) * (am_ > .5); st = np.maximum(st, cu * 1.6)
    D = st * .10 + nst * .12 + edge * .10 + sho * .10 + hole * .12 + pl * .16; C = C * (1 - .05 * rim - D)[..., None] * (1 + np.clip(h[..., None] * 1.9, -.20, .08)); C = C * (1 - btn[..., None]) + (np.array([.86, .84, .80]) if pat != 'vest' else np.array([.12, .12, .13])) * btn[..., None]
    H = knit * .22 + rim * (1.2 + .5 * np.sin(np.arctan2(X, Z - nk[2]) * 260)) - st * .8 - nst * .9 - edge * 1.1 - sho * .9 - hole * 1. - pl * 1.6 + btn * 2.5 + h * 11 + (H_ + ti * 3 if pat == 'vest' else 0)
    return (c, rgba(C), bump(H, .8), np.where(btn > .5, .35, .90 if pat != 'hawaii' else .72), m), col_
def collar(c, nk, sh, neck, nb):
    """Krage: ett band runt halsen som viks utåt. Ger en Obj med UV över 0..1."""
    e = c.p[np.unique(c.edge)]; e = e[(np.abs(e[:, 0]) < .85) & (e[:, 1] > sh[1] - 1.1)]; ce = np.array([0, 0, e[:, 2].mean()]); th = np.arctan2(e[:, 0], e[:, 2] - ce[2]); o = np.argsort(th); th, e = th[o], e[o]; K = 44; g = .10; ta = np.linspace(g, 2 * np.pi - g, K); ta = (ta + np.pi) % (2 * np.pi) - np.pi; tq = np.linspace(g, 2 * np.pi - g, K); R = np.stack([np.interp(ta, th, e[:, k], period=2 * np.pi) for k in range(3)], 1); from scipy.spatial import cKDTree; _, ix = cKDTree(c.p).query(R); w = c.w[ix]
    d = R - ce; d[:, 1] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True); f = ss(np.pi, .4, np.abs(ta - 0) * 0 + np.minimum(tq, 2 * np.pi - tq)); up = .30 - .14 * f; tip = .42 + .42 * ss(.75, .12, np.minimum(tq, 2 * np.pi - tq)); Y = np.array([0, 1., 0]); rows = [R + d * .015 - Y * .05, R - d * .02 + Y * up[:, None], R + d * .06 + Y * (up + .03)[:, None], R + d * .17 + Y * (up - tip * .45)[:, None], R + d * (.26 + .10 * f)[:, None] + Y * (up - tip * 1.0)[:, None], R + d * (.22 + .10 * f)[:, None] + Y * (up - tip * 1.0 - .01)[:, None], R + d * .10 + Y * (up - .10)[:, None]]
    p = np.concatenate(rows); n = len(rows); T = [];
    for j in range(n - 1):
        for i in range(K - 1): a = j * K + i; T += [(a, a + 1, a + K), (a + 1, a + K + 1, a + K)]
    uv = np.stack([np.tile(np.linspace(0, 1, K), n), 1 - np.repeat(np.linspace(0, 1, n), K)], 1); T = np.array(T); nn = np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]); mid = (3 * K + K // 2 - 1) * 2; k = nn[2 * (3 * (K - 1) + K // 2)] @ d[K // 2]; T = T if k > 0 else T[:, ::-1]; return Obj(p, np.repeat(w[None], n, 0).reshape(-1, nb), T, uv)
def legs(P, W, VT, F, FT, J, z, no, kind='jeans', length=2.0, fit=1., col=None, women=False, rise=0., fix=False, hem=None, over=0.):
    """Byxor. length: 1 = knät, 2 = fotleden. kind jeans | chino | cargo | sport | tights. fit 0 = åtsittande, 1 = raka, 1.6 = vida."""
    hip, kn, an, sp = J['thigh_l'], J['calf_l'], J['foot_l'], J['spine_01']; Lh = hip[1] - kn[1]; bot = hip[1] - Lh * length if length <= 1 else kn[1] - (kn[1] - an[1]) * (length - 1) - (.12 if length > 1.95 else 0); tp = hip[1] + .78 + rise if hem is None else hem + .35; long_ = length > 1.5; tight = kind == 'tights'
    def cen(y): u = np.clip((hip[1] - y) / Lh, 0, 1)[..., None]; v = np.clip((kn[1] - y) / (kn[1] - an[1]), 0, 1)[..., None]; A = np.array([hip[0], hip[2]]); B = np.array([kn[0], kn[2]]); C = np.array([an[0], an[2]]); return A + (B - A) * u + (C - B) * v
    field = lambda p: np.minimum(p[:, 1] - bot, tp - p[:, 1] + .10 * (p[:, 2] < 0)); c = Cut(P, W, VT, F, FT, field, 1, no); c.raw = field; y = c.p[:, 1]; sx = np.sign(c.p[:, 0] + 1e-9); L = cen(y); r = np.stack([c.p[:, 0] * sx - L[:, 0], c.p[:, 2] - L[:, 1]], 1); rl = np.linalg.norm(r, axis=1, keepdims=True) + 1e-9; dirr = np.stack([r[:, 0] / rl[:, 0] * sx, 0 * y, r[:, 1] / rl[:, 0]], 1); inner = ss(.1, -.6, r[:, 0] / rl[:, 0]); crotch = hip[1] - .62; leg = ss(crotch + .5, crotch - .5, y)[:, None]; dv = c.n * (1 - leg) + dirr * leg; low = ss(hip[1] + .1, crotch - 1.0, y); hemw = ss(bot + 1.6, bot, y)
    ov = ss(hem - .30, hem + .10, y) if hem is not None else 0 * y; ease = .035 + fit * ((.16 if long_ else .34) * low * (1 - .62 * inner) + .05); ease = ease * (1 - ov) + .012 * ov + over * ss(tp - .75, tp - .35, y); c.p += dv * ease[:, None]; c.smooth(8 if tight else 26, .5, (.03 + .02 * fit) * (1 - ov) + .01 * ov)
    if long_ and not tight:  # raka ben: under låret behåller tyget sin vidd i stället för att följa vaden
        r = np.stack([c.p[:, 0] * sx - L[:, 0], c.p[:, 2] - L[:, 1]], 1); rn = np.linalg.norm(r, axis=1); a = np.arctan2(r[:, 1], r[:, 0]); ky = kn[1] + .35; band = np.abs(y - ky) < .5; mid = np.linspace(-np.pi, np.pi, 25); pr = np.array([rn[band & (np.abs((a - m + np.pi) % (2 * np.pi) - np.pi) < .3)].max(initial=0) for m in mid]); pr = np.where(pr == 0, pr[pr > 0].mean(), pr); wd = np.interp(a, mid, pr, period=2 * np.pi) * (1 - (.20 - .13 * min(1.6, fit)) * ss(ky, bot, y)); k = np.where(y < ky, np.maximum(1, wd / np.maximum(rn, .1)), 1); k = 1 + (k - 1) * min(1, .35 + .65 * fit); c.p[:, 0] = sx * (L[:, 0] + r[:, 0] * k); c.p[:, 2] = L[:, 1] + r[:, 1] * k; c.smooth(7, .5, .03)
    a = np.arctan2(r[:, 1], r[:, 0]) + (sx > 0) * 3; amt = 0 if tight else .4 + .6 * min(1.5, fit); fo = (fbm(np.stack([a * 1.2 + 5, y * .55 + 11, sx * 5 + 9], 1), 3) - .5) * 2; ho = (fbm(np.stack([a * .7 + 2, y * 2.1 + a * .5 + 30, sx * 3 + 2], 1), 3) - .5) * 2; knee = line(y - kn[1] - .1, .7) * (1 if long_ else 0); gr = line(y - crotch - .2, .55); st_ = ss(an[1] + 1.5, an[1] + .1, y) if long_ else 0 * y
    c.p += dv * ((fo * .07 * low + ho * (.06 * low + .09 * knee + .07 * gr + .15 * st_)) * amt * (1 - ov) * ss(.35, .8, tp - y) * ss(-.02, .25, c.f))[:, None]; c.smooth(2, .3, .025); m0 = .035; c.p[:, 0] = np.where((y < crotch + .15) & (np.abs(c.p[:, 0]) < m0), sx * m0, c.p[:, 0]); c.w = relax(c, c.w, 5)
    pk = 0 * y; du = dvv = fl = pk; out = (r[:, 0] / rl[:, 0]) > .1
    if kind == 'cargo': py, ph, pw = hip[1] - 1.45, .62, .74; oz = c.p[:, 2] - L[:, 1]; du = np.abs(oz + .10) / pw; dvv = np.abs(y - py) / ph; pk = ss(1.04, .94, np.maximum(du, dvv)) * out; fl = ss(1.05, .97, np.maximum(du * .97, np.abs(y - (py + ph * .72)) / (ph * .34))) * out; c.p += dirr * ((pk * .07 + fl * .03)[:, None])
    h0 = ((c.p - c.base) * dv).sum(1); hs = relax(c, h0[:, None], 14)[:, 0]; n0 = len(h0); c.f = c.rimdist(); c.hem(.03, .4); pad = lambda v: np.concatenate([v, np.zeros(len(c.p) - n0)]); (p, f, h, k, uu), m = c.bake(z, c.base, c.f, pad(h0 - hs), pad(pk), np.stack([pad(du), pad(dvv), pad(out * 1.)], 1)); X, Y, Z = p[..., 0], p[..., 1], p[..., 2]; f, h, k = f[..., 0], h[..., 0], k[..., 0]; B = rgb(col or NONE); a = np.arctan2(X, Z); L = cen(Y); ang = np.arctan2(Z - L[..., 1], np.abs(X) - L[..., 0]); fr = Z > sp[2]; dash = lambda s, q=95: (np.sin(s * q) > -.35)
    tw = fbm(p * [95, 42, 95], 2); C = np.broadcast_to(B, p.shape) * 1.; H = tw * 1.2; ro = .92; side = line((ang + .10) * .9, .016) * (Y < hip[1] + .6); insd = line(np.abs(np.abs(ang) - 2.95) * .8, .016) * (Y < crotch); band = ss(tp - .36, tp - .35, Y); fly = line(np.abs(X - .02) - .26, .012) * fr * (Y > hip[1] - .30) * (Y < tp - .36) * dash(Y); mid = line(X, .013) * (Y > crotch - .15) * (Y < tp - .35); wl = np.exp(-((Y - tp + .36) / .012) ** 2); hem_ = line(Y - bot - .16, .011) * dash(a * 3 + X)
    if kind == 'tights': C *= (.95 + .10 * tw)[..., None]; H = tw * .5; D = side * .12 + mid * .10; ro = .62; wl *= .6
    else:
        fp = fr & (Y < tp - .34) & (Y > hip[1] - .55); q = np.hypot(np.abs(X) - 1.42, (Y - tp + .30) * 1.0); pkt = line(q - .72, .014) * fp * (np.abs(X) < 1.6); pks = line(q - .77, .010) * fp * dash(np.abs(X) + Y) * (np.abs(X) < 1.6); bx = np.maximum(np.abs(np.abs(X) - .74) / .46, np.abs(Y - (hip[1] + .02)) / .50); bp = line(bx - 1, .026) * ~fr; bs = line(bx - .93, .018) * ~fr * dash(X + Y); loop = (np.abs(((a * 2.4 + .3) % 1) - .5) < .05) & (Y > tp - .40); btn = ss(.075, .06, np.hypot(X, Y - tp + .18)) * fr
        if kind == 'jeans':  # tvättad denim: ljusare fram på låren och knäna, orange stickningar
            fade = line((np.abs(X) - L[..., 0]) / .55, 1) * fr * (line(Y - (hip[1] - 1.5), 1.6) * .8 + line(Y - kn[1], .8) * .6) + ~fr * line(np.abs(X) - .75, .5) * line(Y - hip[1] + .1, .7) * .7; grain = fbm(p * [140, 9, 140], 2); wh = np.clip((h * 6), 0, 1); C = C * (.80 + .28 * tw + .22 * (grain - .5))[..., None]; C = C + (np.array([.80, .84, .90]) - C) * np.clip(fade * .30 + wh * .22, 0, .5)[..., None]; D = side * .25 + insd * .25 + mid * .28 + pkt * .35 + bp * .30; S = np.clip(wl * dash(a * 2) + pks + bs + fly + hem_ + line((ang + .10) * .9 - .045, .008) * (Y < hip[1] + .6) * dash(Y), 0, 1) * .55; C = C * (1 - D)[..., None]; C = C * (1 - S[..., None]) + np.array([.80, .56, .30]) * S[..., None]; D = 0 * D; H += (side + insd + mid) * -2.5 - pkt * 3 - bp * 2.5 - S * 2 + (side > .2) * 0
        else: C *= (.90 + .16 * tw)[..., None]; pk2 = line((np.abs(X) - 1.02) + (Y - hip[1] - .2) * .28, .016) * fr * (Y > hip[1] - .35) * (Y < tp - .36) if kind != 'sport' else 0 * Y; bq = line(Y - hip[1] - .32, .014) * ~fr * (np.abs(np.abs(X) - .72) < .40) * (kind != 'sport'); D = side * .22 + insd * .16 + mid * .18 * (kind != 'sport') + pk2 * .35 + bq * .4 + wl * .15 + fly * .10 * (kind != 'sport') + hem_ * .10
        if kind == 'cargo': du, dvv, ou = uu[..., 0], uu[..., 1], uu[..., 2] > .5; pe = line(np.maximum(du, dvv) - 1, .022) * ou; ps = line(np.maximum(du, dvv) - .93, .013) * ou * dash(Y + Z); fe = line(Y - (hip[1] - 1.45 + .25), .018) * (du < 1.02) * ou; D = D + pe * .32 + ps * .15 + fe * .35; H = H - pe * 2.5 - fe * 2.5 + k * 1.5
        if kind == 'sport': s = (np.abs(ang + .10) < .16) & (Y < tp - .3); C = np.where(s[..., None], C * .45 + .5, C); loop = loop & False; btn = btn * 0; D = D - fly * 0; H += band * np.sin(a * 190) * 1.2; ro = .7
        C *= (1 - .10 * loop)[..., None]; C = C * (1 - btn[..., None]) + np.array([.55, .46, .32]) * btn[..., None]; H = H + band * 1.5 + loop * 2.2 + btn * 3 - (hem_ + fly) * .9 - D * 3
    C = C * (1 - np.clip(D, 0, .8))[..., None] * (1 + np.clip(h * 1.7, -.26, .10))[..., None]; H = H + h * 9; return c, rgba(C), bump(H, .75), ro, m
def skirt(P, W, J, z, no, length=2.6, flare=.35, y0=None, pleat=1., col=None, pat=None, src=None, nb=None, names=None, reg=1, fix=False):
    """Kjol: en tub runt höften med veck. y0 = överkant, length = längd i dm. src = plagget den sitter ihop med."""
    hip, wa = J['thigh_l'], J['spine_01']; y0 = wa[1] if y0 is None else y0; K, R = 72, 22; q = P[W[:, no].sum(1) < .3]; zc = hip[2] - .02; ta = np.arange(K) / K * 2 * np.pi; ys = y0 - np.linspace(0, 1, R) ** 1.05 * length; S = src.p[src.w[:, no].sum(1) < .3] if src is not None else q; prof = []
    def ring(A, y, h=.22): r = np.hypot(A[:, 0], A[:, 2] - zc); a = np.arctan2(A[:, 0], A[:, 2] - zc); k = np.abs(A[:, 1] - y) < h; o = np.array([r[k & (np.abs((a - t + np.pi) % (2 * np.pi) - np.pi) < .20)].max(initial=0) for t in ta]); o = np.where(o == 0, np.median(o[o > 0]) if (o > 0).any() else 1, o); return o
    prev = ring(S, y0) + .035; prof.append(prev)
    for j in range(1, R):
        y = ys[j]; b = ring(q, y) + .07; d = (y0 - y); g = np.maximum(b, prev + (flare * (1.5 - 1.0 * j / R) * (ys[j - 1] - y))); 
        if flare < .06: g = np.maximum(b, prev * (1 - .018) if y < hip[1] - .4 else b)
        for _ in range(3): g = (np.roll(g, 1) + 2 * g + np.roll(g, -1)) / 4
        g = np.maximum(g, b - .02); prev = g; prof.append(g)
    G = np.array(prof); t = np.linspace(0, 1, R)[:, None]; w = np.cos(ta * 10 + np.sin(ta * 2 + 1) * 1.5) * .62 + np.cos(ta * 6 + 2 + np.sin(ta * 3) * 1.1) * .38; G = G + w[None] * t ** 1.1 * (.05 + 1.05 * flare) * pleat * .8; p = np.stack([np.sin(ta)[None] * G, np.repeat(ys[:, None], K, 1) + .05 * np.cos(ta * 2)[None] * t, zc + np.cos(ta)[None] * G], -1); seam = np.concatenate([p, p[:, :1]], 1); K1 = K + 1; inn = seam[-1] - np.stack([np.sin(np.r_[ta, 0]), 0 * np.r_[ta, 0], np.cos(np.r_[ta, 0])], 1) * .04 + [0, .02, 0]; inn2 = inn + [0, .35, 0]; pts = np.concatenate([seam.reshape(-1, 3), inn, inn2]); RR = R + 2; T = []
    for j in range(RR - 1):
        for i in range(K): a = j * K1 + i; T += [(a, a + K1, a + 1), (a + 1, a + K1, a + K1 + 1)]
    T = np.array(T); nn = np.cross(pts[T[0, 1]] - pts[T[0, 0]], pts[T[0, 2]] - pts[T[0, 0]]); T = T if nn[2] > 0 else T[:, ::-1]; v = np.r_[np.linspace(.01, .97, R), .985, .995]; uv = np.stack([np.tile(np.linspace(.005, .995, K1), RR), 1 - np.repeat(v, K1)], 1)
    ww = np.zeros((len(pts), W.shape[1])); x = pts[:, 0]; y = pts[:, 1]; th = ss(hip[1] + .5, hip[1] - 1.6, y) * .88; l = ss(-1.1, 1.1, x); I = names.index; ww[:, I('thigh_l')] = th * l; ww[:, I('thigh_r')] = th * (1 - l); s = ss(hip[1] + .4, wa[1] + .3, y); ww[:, I('pelvis')] = (1 - th) * (1 - s); ww[:, I('spine_01')] = (1 - th) * s
    U, V_ = np.meshgrid(np.linspace(0, 1, z), np.linspace(0, 1, z)); B = rgb(col or NONE); from scipy.ndimage import map_coordinates; hh = np.interp(U, np.r_[ta, 2 * np.pi] / (2 * np.pi), np.r_[w, w[0]]) * V_ ** 1.1; tw = noise(np.stack([U * 900, V_ * 500, U * 0], -1)); C = np.broadcast_to(B, (z, z, 3)) * (.93 + .10 * tw)[..., None]; pp = np.stack([np.sin(U * 2 * np.pi) * 2, -V_ * length * 1.0, np.cos(U * 2 * np.pi) * 2], -1); H = tw * .5
    C, H, ro = fabric(C, H, pp, pat, B); C *= (1 + np.clip(hh * .22 * pleat, -.26, .08))[..., None]; H = H + hh * 14 * pleat; D = line(V_ - .955, .003) * (np.sin(U * 2400) > -.3); C *= (1 - .14 * D - .10 * line(V_ - .02, .004))[..., None]; return Obj(pts, ww, T, uv), rgba(C), bump(H - D * 1.5, .9), ro, np.ones((z, z), bool)
def fabric(C, H, p, pat, B):
    """Mönster som delas av klänningens liv och kjol."""
    ro = .88
    if pat == 'floral':
        fl, lf, cc = flowers(np.stack([(np.arctan2(p[..., 0], p[..., 2]) / 6.2832 + .5) * 18, p[..., 1] * 1.9], -1), 18, 4); C = C * (1 - lf[..., None] * .5) + np.array([.10, .20, .10]) * lf[..., None] * .5; C = C * (1 - ss(0, .3, fl)[..., None]) + np.array([.97, .93, .90]) * fl[..., None]; C = C * (1 - cc[..., None]) + np.array([.85, .66, .22]) * cc[..., None]
    if pat == 'sequin': q = np.stack([np.arctan2(p[..., 0], p[..., 2]) * 26, p[..., 1] * 16], -1); i = np.floor(q + [[.5, 0]] * (np.floor(q[..., 1:2]) % 2 > .5)); h = (np.sin(i[..., 0] * 127.1 + i[..., 1] * 311.7) * 43758.5) % 1; f = (q + [[.5, 0]] * (np.floor(q[..., 1:2]) % 2 > .5)) - i - .5; r = np.hypot(f[..., 0], f[..., 1]); C = C * (.55 + .8 * h * (r < .46))[..., None]; H = H + (f[..., 0] * (h - .5) * 5 + f[..., 1] * ((h * 7) % 1 - .5) * 5) * (r < .46); ro = .24
    if pat == 'dots': a = np.arctan2(p[..., 0], p[..., 2]); q = np.stack([a * 3.2, p[..., 1] * 2.2], -1); q = q + [[.5, 0]] * (np.floor(q[..., 1:2]) % 2 > .5); f = q - np.floor(q) - .5; k = ss(.17, .14, np.hypot(f[..., 0], f[..., 1]))[..., None]; C = C * (1 - k) + .96 * k
    return C, H, ro
def bodice(c, C, N, ro, m, J, z, pat, col):
    """Samma mönster på livet som på kjolen."""
    if not pat: return C, N, ro
    (p,), _ = c.bake(z, c.base); X, H, r = fabric(C[..., :3], np.zeros((z, z)), p - [0, J['spine_01'][1], J['spine_02'][2]], pat, rgb(col or NONE)); N = N.copy(); b = bump(H, .9); N[..., :2] = np.clip(N[..., :2] + b[..., :2] - .5, 0, 1); return rgba(X), N, r
def glasses(P, W, eyeL, eyeR, hb, rect=(.14, .87, .12, .10), style='way', nb=0):
    """Solglasögon: två välvda glas, båge och skalmar. rect = plats i rutan. Mörkt glas ligger i vänstra halvan av rutan, bågen i högra."""
    hd = P[W[:, hb] > .85]; x0, y0, w, h = rect; e = (eyeL + eyeR) / 2; front = lambda x, y: hd[(np.abs(hd[:, 0] - x) < .16) & (np.abs(hd[:, 1] - y) < .16)][:, 2].max(initial=e[2]); ex = abs(eyeL[0]); fz = max(front(0, e[1] + .02) - .06, front(ex, e[1]) + .05); pts, uv, T = [], [], []; g = lambda u, v, d: (x0 + (.25 + u * .23 if d else .75 + u * .2) * w, 1 - (y0 + (.5 - v * .45) * h)); W2, H2 = (.255, .180) if style == 'way' else (.235, .205)
    def shape(t): c, s = np.cos(t), np.sin(t); k = 2.8 if style == 'way' else 2.2; r = (abs(c) ** k + abs(s) ** k) ** (-1 / k); return c * r, s * r * (1 if s > 0 else (.92 if style == 'way' else 1.05)) + (.06 * c if style == 'way' else 0)
    curve = lambda x, y: fz + .02 - .16 * (abs(x) / .62) ** 2.2 - .04 * abs(y)
    def add(p, u, t): b = sum(map(len, pts)); pts.append(np.array(p, float)); uv.append(np.array(u, float)); T.extend([tuple(b + i for i in q) for q in t])
    M = 22
    for s in (1, -1):
        cx = s * ex * 1.02; o = [shape(i / M * 2 * np.pi) for i in range(M)]; at = lambda u, v, k, dz: (cx + s * u * W2 * k, e[1] - .02 + v * H2 * k, curve(cx + s * u * W2 * k, v * H2) + dz)
        p = [at(0, 0, 1, .015)] + [at(u, v, .94, 0) for u, v in o]; add(p, [g(0, 0, 1)] + [g(u, v, 1) for u, v in o], [(0, 1 + i, 1 + (i + 1) % M) if s > 0 else (0, 1 + (i + 1) % M, 1 + i) for i in range(M)])
        p = [at(u, v, .92, .012) for u, v in o] + [at(u, v, 1.07, .012) for u, v in o] + [at(u, v, 1.07, -.04) for u, v in o] + [at(u, v, .92, -.03) for u, v in o]; add(p, [g(u, v, 0) for _ in range(4) for u, v in o], [t for r in range(3) for i in range(M) for a, b in [(r * M + i, r * M + (i + 1) % M)] for t in ([(a, a + M, b), (b, a + M, b + M)] if s > 0 else [(a, b, a + M), (b, b + M, a + M)])])
        ear = hd[(np.abs(hd[:, 1] - e[1]) < .5) & (hd[:, 0] * s > 0)]; xm = np.abs(ear[:, 0]).max(); zz = [curve(cx + s * W2 * 1.1, 0) - .02, e[2] - .35, e[2] - .95, e[2] - 1.18]; xx = [ex * 1.02 + W2 * 1.08, max(ex * 1.02 + W2 * 1.02, xm * .86), xm * .90, xm * .90]; yy = [e[1] + .09, e[1] + .07, e[1] + .04, e[1] - .16]; p = []
        for j in range(4): p += [(s * (xx[j] + a), yy[j] + b, zz[j]) for a, b in ((.03, .05), (.03, -.04), (-.01, -.04), (-.01, .05))]
        add(p, [g(.3 * a, .3 * b, 0) for _ in range(4) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))], [t for j in range(3) for i in range(4) for a, b in [(j * 4 + i, j * 4 + (i + 1) % 4)] for t in ([(a, b, a + 4), (b, b + 4, a + 4)] if s < 0 else [(a, a + 4, b), (b, a + 4, b + 4)])])
    zf = curve(.1, 0); p = [(x, e[1] + .06 + b, zf + d) for x in (-(ex - W2 * .9), (ex - W2 * .9)) for b, d in ((.05, -.03), (.05, .03), (-.03, .03), (-.03, -.03))]; add(p, [g(0, 0, 0)] * 8, [t for i in range(4) for a, b in [(i, (i + 1) % 4)] for t in ((a, b, a + 4), (b, b + 4, a + 4))]); q = np.concatenate(pts); ww = np.zeros((len(q), W.shape[1])); ww[:, hb] = 1; T = np.array(T)
    # vänd alla ytor utåt från en punkt inne i huvudet
    o = Obj(q, ww, T, np.concatenate(uv)); return o, rect
def hat(P, W, hb, kind='straw', rect=(.52, .84, .46, .155)):
    """Hatt: straw (stråhatt), cowboy, bucket. Kullen och brättet är en svarvad ellips runt huvudet. rect = plats i rutan."""
    hd = P[W[:, hb] > .9]; hi = hd[:, 1].max(); k = hd[:, 1] > hi - 1.05; X = np.abs(hd[k][:, 0]).max() + .07; z0, z1 = hd[k][:, 2].min() - .07, hd[k][:, 2].max() + .06; zc = (z0 + z1) / 2; Z = (z1 - z0) / 2; K = 40; ta = np.arange(K + 1) / K * 2 * np.pi; by = hi - .86; tl = .12
    prof = {'straw': [(1.62, .02), (1.50, -.05), (1.15, -.02), (1.01, .03), (1.0, .10), (.97, .60), (.93, .88), (.80, 1.02), (.4, 1.05), (.001, 1.02)], 'cowboy': [(1.72, .0), (1.5, .0), (1.2, .0), (1.02, .04), (1.0, .12), (.96, .70), (.90, 1.05), (.72, 1.22), (.4, 1.16), (.001, 1.08)], 'bucket': [(1.42, -.42), (1.38, -.38), (1.05, .04), (1.0, .10), (.97, .60), (.92, .88), (.80, .96), (.4, .98), (.001, .97)]}[kind]
    rows = []
    for r, y in prof:
        s, c = np.sin(ta), np.cos(ta); br = max(0, r - 1.02) / .7; ex = np.where(True, 1, 1); x = s * X * r; z = c * Z * (1 + (r - 1) * .82); yy = np.full(K + 1, by + y)
        if kind == 'cowboy': x = x * (1 - .16 * br); yy = yy + br * (.72 * np.abs(s) ** 2.4 - .10) ; yy = yy + (y > .9) * (-.20 * np.exp(-(x / .22) ** 2) * (r < .85) + .10 * c * (r > .3)); x = np.where((y > .6) & (c > .2), x * (1 - .16 * c), x)
        if kind == 'straw': yy = yy + br * .05 * np.sin(ta * 3 + 1)
        yy = yy + (z) * -tl * .55; rows.append(np.stack([x, yy, zc + z], 1))
    under = rows[0] - [0, .025, 0]; u2 = rows[2 if kind != 'bucket' else 1] - [0, .03, 0]; u3 = rows[3 if kind != 'bucket' else 2] - [0, .05, 0]; L = [u3, u2, under] + rows; p = np.concatenate(L); n = len(L); T = []
    for j in range(n - 1):
        for i in range(K): a = j * (K + 1) + i; T += [(a, a + 1, a + K + 1), (a + 1, a + K + 2, a + K + 1)]
    T = np.array(T); x0, y0, w, h = rect; v = np.r_[.02, .06, .10, np.linspace(.12, .98, n - 3)]; uv = np.stack([x0 + w * np.tile(np.linspace(.01, .99, K + 1), n), 1 - (y0 + h * np.repeat(v, K + 1))], 1); nn = np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]); j = (4 + (4 if kind != 'bucket' else 3)) * K * 2; T = T if nn[j] @ np.array([0, .2, 1]) > 0 else T[:, ::-1]; ww = np.zeros((len(p), W.shape[1])); ww[:, hb] = 1; f = lambda q: (q[:, 1] + (q[:, 2] - zc) * tl * .55 - by - .06) * 1.2
    return Obj(p, ww, T, uv), rect, f, v[3:]
def paint(z, rect, kind, **o):
    """Målar en ruta: hatt, solglasögon eller krage. Ger färg, normal, råhet, mask."""
    x0, y0, w, h = rect; X = (np.arange(z) + .5) / z; U, V_ = np.meshgrid((X - x0) / w, (X - y0) / h); m = (U > -.02) & (U < 1.02) & (V_ > -.03) & (V_ < 1.03); H = np.zeros((z, z)); ro = np.full((z, z), .9)
    if kind == 'glasses': C = np.where((U < .5)[..., None], rgb(o.get('lens', '0b0c0e')) * (1 + .5 * (1 - V_)[..., None]), rgb(o.get('frame', '141314'))); ro = np.where(U < .5, .06, .28)
    elif kind == 'collar': tw = noise(np.stack([U * 260, V_ * 90, U * 0], -1)); C = np.broadcast_to(rgb(o.get('col') or NONE), (z, z, 3)) * (.92 + .1 * tw)[..., None]; e = line(V_ - .60, .012) * (np.sin(U * 700) > -.3); C = C * (1 - .14 * e)[..., None]; H = tw * .5 - e; C *= .97
    else:
        tw = noise(np.stack([U * 420, V_ * 60, U * 0], -1)); wv = np.sin(U * 620) * np.sin(V_ * 330 / 3); B = rgb(o.get('col', 'd8c08c')); C = np.broadcast_to(B, (z, z, 3)) * ((.80 + .16 * (wv > 0) + .12 * tw) if kind == 'straw' else (.90 + .14 * tw))[..., None]; b0, b1 = o['band']; bd = (V_ > b0) & (V_ < b1); C = np.where(bd[..., None], rgb(o.get('bandc', '2a1c14')) * (.9 + .2 * tw)[..., None], C); H = (wv * 1.6 if kind == 'straw' else tw * .8) * ~bd + bd * 1.
    return rgba(C), bump(H, .8), ro, m
