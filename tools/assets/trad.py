"""Bladkvistar och bark till träden. Bladen är fotograferade (Poly Haven, CC0): de läggs i lager på kvistar, mörkare inåt.
Användning: python tools/assets/trad.py hamta | bygg [namn ...]   sedan   node tools/assets/pack_trad.mjs
Bilderna sparas upp och ner (rad 0 = kvistens fot) eftersom KTX2-filer inte kan vändas i webbläsaren."""
import math, random, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = Path(__file__).resolve().parents[2]; C = R / 'data/cache/trad'; UT = R / 'data/cache/trad/ut'
URL = 'https://dl.polyhaven.org/file/ph-assets/'
BLAD = {'jac': 'Models/jpg/1k/jacaranda_tree/jacaranda_tree_leaves_diff_1k.jpg', 'isl': 'Models/jpg/1k/island_tree_01/island_tree_01_leaves_diff_1k.jpg'}
BARK = {'sycamore': 'japanese_sycamore', 'brun': 'bark_brown_02', 'palm': 'palm_tree_bark', 'gra': 'bark_brown_01'}

def hamta():
    C.mkdir(parents=True, exist_ok=True)
    L = [(k + '.jpg', v) for k, v in BLAD.items()] + [(f'{k}_{s}.jpg', f'Textures/jpg/1k/{v}/{v}_{t}_1k.jpg') for k, v in BARK.items() for s, t in (('a', 'diff'), ('n', 'nor_gl'))]
    for n, u in L:
        if not (C / n).exists(): subprocess.run(['curl', '-sSf', '-o', str(C / n), URL + u], check=True); print(n)

def losa(n, lo=14, hi=34):
    """Klipper ut varje blad ur bilden (svart bakgrund) och vrider det så att skaftet pekar nedåt."""
    from scipy import ndimage as nd
    a = np.asarray(Image.open(C / (n + '.jpg')).convert('RGB')).astype(float); g = a.max(2); m = np.clip((g - lo) / (hi - lo), 0, 1); lab, k = nd.label(nd.binary_dilation(m > .5, iterations=2)); ut = []
    for i, s in enumerate(nd.find_objects(lab), 1):
        if (lab[s] == i).sum() < 4000: continue
        q = np.dstack([a[s], np.where(lab[s] == i, m[s], 0) * 255]).astype('uint8'); ut.append(Image.fromarray(q, 'RGBA'))
    return ut

def rakna(im, vinkel):
    im = im.rotate(vinkel, expand=True, resample=Image.BICUBIC); return im.crop(im.getchannel('A').getbbox())

def farg(im, ton, styrka=1., kon=1.):
    """Byter bladets grundton men behåller dess ådror, fläckar och skuggor."""
    a = np.asarray(im).astype(float); w = a[..., 3:] / 255; med = (a[..., :3] * w).sum((0, 1)) / w.sum(); ny = np.array(ton, float) * (a[..., :3] / med) ** kon
    a[..., :3] = np.clip(a[..., :3] * (1 - styrka) + ny * styrka, 0, 255); return Image.fromarray(a.astype('uint8'), 'RGBA')

def lob(tis, punkter, nerver, B=420):
    """Flikigt blad: formen ritas, ytan tas ur ett riktigt blad."""
    k = 2; m = Image.new('L', (B * k, B * k)); d = ImageDraw.Draw(m); [d.polygon([((x * .5 + .5) * B * k, (1 - y) * B * k) for x, y in f], fill=255) for f in punkter]
    t = tis.crop((int(tis.width * .28), int(tis.height * .25), int(tis.width * .72), int(tis.height * .7))).convert('RGB').resize((B * k, B * k), Image.BICUBIC); a = np.asarray(t).astype(float); a = a * .6 + a.mean((0, 1)) * .4
    v = Image.new('L', (B * k, B * k)); d = ImageDraw.Draw(v); X = lambda p: ((p[0] * .5 + .5) * B * k, (1 - p[1]) * B * k)
    for p, q, w in nerver: d.line([X(p), X(q)], fill=255, width=int(w * k))
    v = np.asarray(v.filter(ImageFilter.GaussianBlur(2.2)))[..., None] / 255.; u = np.asarray(v[..., 0]); skugga = np.roll(u, 5, 1)[..., None]; a = a * (1 - .22 * skugga) * (1 + .5 * v)
    q = Image.fromarray(np.dstack([np.clip(a, 0, 255), np.asarray(m)]).astype('uint8'), 'RGBA'); d = ImageDraw.Draw(q); d.line([X((0, .12)), X((0, 0))], fill=(150, 150, 84, 255), width=8 * k); return q.resize((B, B), Image.LANCZOS)

def platan(tis, r):
    """Platanblad: fem breda flikar med några grova tänder, lika brett som långt."""
    F = [(-112, .50), (-55, .84), (0, 1.), (55, .84), (112, .50)]; c = (0, .28); P = [[(c[0] + math.cos(k * .6) * .25, c[1] + math.sin(k * .6) * .19) for k in range(11)], [(-.13, .3), (0, .10), (.13, .3)]]; N = []
    for a, L in F:
        a += r.uniform(-5, 5); L *= .70 * r.uniform(.93, 1.05); A = math.radians(a); U = (math.sin(A), math.cos(A)); V = (U[1], -U[0]); w = .20 * (.55 + .45 * L / .7); q = lambda t, s: (c[0] + (U[0] * L * t + V[0] * w * s), c[1] + (U[1] * L * t + V[1] * w * s))
        P.append([q(0, -.95), q(.45, -1.0), q(.52, -1.32), q(.66, -.86), q(.74, -.98), q(.84, -.46), q(1, 0), q(.84, .46), q(.74, .98), q(.66, .86), q(.52, 1.32), q(.45, 1.0), q(0, .95)]); N.append(((0, .12), q(.94, 0), 6))
        for t in (.36, .52, .68): N += [(q(t, 0), q(t + .16, s * .85), 2.6) for s in (-1, 1)]
    return lob(tis, P, N)

def ek(tis, r):
    H = []; N = [((0, .05), (0, .97), 6)]
    for i, (y, w) in enumerate(((.24, .30), (.44, .50), (.65, .44), (.83, .26))):
        w *= r.uniform(.9, 1.08); H += [(.05, y - .07), (w * .62, y - .015), (w, y + .075), (w * .74, y + .065), (w * .66, y + .11), (w * .5, y + .06), (.075, y + .075)]
        for s in (-1, 1): N.append(((0, y - .04), (s * w * .9, y + .06), 3.5))
    P = [(0, .06)] + H + [(.05, .93), (0, 1)] + [(-x, y) for x, y in reversed(H + [(.05, .93)])]; return lob(tis, [P], N, 400)

def par(blad, r, n=11, L=430, W=96):
    """Parbladigt blad (gleditsia, mesquite): småblad i två rader."""
    im = Image.new('RGBA', (int(W * 2.4), L + 40)); d = ImageDraw.Draw(im); x0 = im.width / 2; d.line([(x0, im.height), (x0, 24)], fill=(140, 138, 78, 255), width=5)
    for i in range(n):
        t = i / n; y = im.height - 50 - t * (L - 60)
        for s in (-1, 1):
            b = blad[r.randrange(len(blad))]; h = W * r.uniform(.86, 1.06) * (1 - .35 * abs(t - .45)); q = b.resize((max(4, int(h * .36)), int(h)), Image.LANCZOS).rotate(-s * r.uniform(56, 74), expand=True, resample=Image.BICUBIC); im.alpha_composite(q, (max(0, int(x0 + s * h * .47 - q.width / 2)), max(0, int(y - h * .2 - q.height / 2))))
    return im

def blomma(r, ton, B=120):
    k = 3; im = Image.new('RGBA', (B * k, B * k)); d = ImageDraw.Draw(im); c = B * k / 2
    for i in range(5):
        a = i * 1.2566 + r.uniform(-.15, .15); s = r.uniform(.86, 1.1); x, y = c + math.cos(a) * B * k * .24, c + math.sin(a) * B * k * .24; q = [int(v * s) for v in ton]; w = B * k * .19; d.ellipse([x - w, y - w, x + w, y + w], fill=(*[min(255, v) for v in q], 255))
    d.ellipse([c - 26, c - 26, c + 26, c + 26], fill=(*[int(v * .72) for v in ton], 255)); d.ellipse([c - 11, c - 11, c + 11, c + 11], fill=(236, 226, 180, 255)); return im.resize((B, B), Image.LANCZOS)

def klocka(r, ton, B=110):
    """Jakarandans blomma: en lång klocka med ljus mynning."""
    k = 3; w, h = int(B * .62) * k, B * k; im = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(im); s = r.uniform(.84, 1.12); t = [min(255, int(v * s)) for v in ton]; d.polygon([(w * .42, 0), (w * .58, 0), (w * .82, h * .72), (w * .18, h * .72)], fill=(*[int(v * .86) for v in t], 255))
    for i in range(5): x = w * (.18 + .16 * i); d.ellipse([x - w * .15, h * (.66 + .05 * (i & 1)), x + w * .15, h * (.94 + .05 * (i & 1))], fill=(*[min(255, int(v * 1.12)) for v in t], 255))
    d.ellipse([w * .3, h * .70, w * .7, h * .84], fill=(*[int(v * .62) for v in t], 255)); return im.resize((w // k, h // k), Image.LANCZOS)

def kvist(blad, frö, stor, antal, grenar=6, bred=.34, lang=.92, bark=(92, 78, 58), skott=7, skl=.30, blommor=None, nb=0, bst=80, tät=1.):
    """En kvist sedd framifrån: foten mitt i underkanten. Bladen läggs bakifrån och fram."""
    r = random.Random(frö); B = 2048; im = Image.new('RGBA', (B, B)); lager = []; streck = []
    def gren(x, y, a, L, n, tj, krok, k, t0):
        P = [(x, y)]
        for i in range(n): x += math.cos(a) * L / n; y += math.sin(a) * L / n; a += r.uniform(-.09, .09) + krok; P.append((x, y))
        streck.append((P, tj)); at = lambda t: (lambda j, f: (P[j][0] + (P[j + 1][0] - P[j][0]) * f, P[j][1] + (P[j + 1][1] - P[j][1]) * f, math.atan2(P[j + 1][1] - P[j][1], P[j + 1][0] - P[j][0])))(min(n - 1, int(t * n)), t * n - min(n - 1, int(t * n)))
        m = max(2, int(L * (1 - t0) / B * antal))
        for i in range(m):
            t = t0 + (1 - t0) * (i + r.random() * .8) / m; X, Y, A = at(t)
            for s in (-1, 1):
                if r.random() <= tät: lager.append((r.random(), X, Y, A + s * r.uniform(.45, 1.15) * (1.1 - .55 * t), stor * r.uniform(.72, 1.12) * (1 - .18 * t), 0))
        lager.append((r.uniform(.5, 1), *at(1)[:2], at(1)[2] + r.uniform(-.2, .2), stor * .9, 0))
        if blommor and (k or not skott):
            for i in range(nb): t = r.uniform(.4, 1); X, Y, A = at(t); lager.append((.55 + r.random() * .45, X + r.gauss(0, 34), Y + r.gauss(0, 34), r.uniform(0, 6.28), bst * r.uniform(.75, 1.15), 1))
        if k == 0:
            for i in range(skott): t = .16 + .78 * (i + r.random() * .6) / skott; X, Y, A = at(t); s = 1 if i & 1 else -1; gren(X, Y, A + s * r.uniform(.5, .95), B * skl * r.uniform(.7, 1.15) * (1 - .55 * t), 8, tj * .5, r.uniform(-.03, .03), 1, .12)
    for g in range(grenar): u = (g - (grenar - 1) / 2) / max(1, (grenar - 1) / 2); gren(B / 2, B * .995, -math.pi / 2 + u * bred * math.pi + r.uniform(-.06, .06), B * lang * (1 - .20 * abs(u)) * r.uniform(.88, 1.02), 26, 1., .012 * u, 0, .12)
    lager.sort(key=lambda q: q[0]); ritat = False
    for z, X, Y, A, S, bl in lager:
        if z > .42 and not ritat:
            ritat = True; d = ImageDraw.Draw(im)
            for P, tj in streck:
                for i in range(len(P) - 1): w = int((15 * (1 - i / len(P)) + 4) * tj) + 1; d.line([P[i], P[i + 1]], fill=(*bark, 255), width=w); d.line([(P[i][0] - w * .22, P[i][1]), (P[i + 1][0] - w * .22, P[i + 1][1])], fill=(*[min(255, int(v * 1.35)) for v in bark], 255), width=max(1, w // 3))
        b = (blommor if bl else blad)[r.randrange(len(blommor if bl else blad))]; k = S / b.height; tilt = r.uniform(.55, 1.); q = b.resize((max(3, int(b.width * k * tilt)), max(3, int(S * r.uniform(.82, 1.)))), Image.LANCZOS); e = np.asarray(q).astype(float); lj = (.50 + .58 * z) * r.uniform(.86, 1.16); gul = r.gauss(0, .06); e[..., 0] *= lj * (1 + gul); e[..., 1] *= lj; e[..., 2] *= lj * (1 - gul); q = Image.fromarray(np.clip(e, 0, 255).astype('uint8'), 'RGBA')
        dx, dy = math.cos(A) * S * .46, math.sin(A) * S * .46; q = q.rotate(-math.degrees(A) - 90, expand=True, resample=Image.BICUBIC); x, y = int(X + dx - q.width / 2), int(Y + dy - q.height / 2)
        # skuggan bladet kastar på det som ligger under
        sk = Image.new('L', (q.width + 40, q.height + 40)); sk.paste(q.getchannel('A'), (20, 20)); sk = sk.filter(ImageFilter.GaussianBlur(7)); x1, y1, x2, y2 = max(0, x - 14), max(0, y - 8), min(B, x - 14 + sk.width), min(B, y - 8 + sk.height)
        if x2 <= x1 or y2 <= y1: continue
        u = np.asarray(im.crop((x1, y1, x2, y2))).astype(float); m = np.asarray(sk.crop((x1 - x + 14, y1 - y + 8, x2 - x + 14, y2 - y + 8)))[..., None] / 255.; u[..., :3] *= 1 - .42 * m; im.paste(Image.fromarray(u.astype('uint8'), 'RGBA'), (x1, y1))
        cx1, cy1 = max(0, x), max(0, y)
        if x >= B or y >= B or x + q.width <= 0 or y + q.height <= 0: continue
        q = q.crop((cx1 - x, cy1 - y, min(q.width, B - x), min(q.height, B - y)))
        if q.width > 0 and q.height > 0: im.alpha_composite(q, (cx1, cy1))
    return im

def palmblad(r):
    """Dadelpalmens blad: mittnerv med hundra smala, vikta småblad på varje sida. Foten längst ner."""
    W, H = 1024, 4096; im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); n = 104
    for i in range(n):
        t = i / n; y = H - 60 - t * (H - 360); L = W * .47 * min(1, .30 + t * 3.2) * (1 - max(0, t - .45) * 1.25) * r.uniform(.92, 1.06); w = 11.5 * (1 - .45 * t)
        for s in (-1, 1):
            a = math.radians(r.uniform(34, 44) - 18 * t); ton = np.array((92, 116, 74)) * r.uniform(.74, 1.18); P = []; x0, y0 = W / 2, y + r.uniform(-8, 8)
            for k in range(9): f = k / 8; P.append((x0 + s * math.cos(a - .30 * f) * L * f, y0 - math.sin(a - .30 * f) * L * f + 34 * f * f))
            b = lambda f: w * (1 - f ** 2.2) + 1.2
            for o, l in ((-.5, .78), (.5, 1.16)): d.polygon([(p[0], p[1] + min(0, o) * 2 * b(k / 8)) for k, p in enumerate(P)] + [(p[0], p[1] + max(0, o) * 2 * b(k / 8)) for k, p in reversed(list(enumerate(P)))], fill=(*[int(min(255, v * l)) for v in ton], 255))
            if r.random() < .3: q = P[-2]; d.line([q, P[-1]], fill=(168, 146, 96, 255), width=6)
    d.polygon([(W / 2 - 15, H), (W / 2 + 15, H), (W / 2 + 3, 220), (W / 2 - 3, 220)], fill=(158, 150, 92, 255)); d.line([(W / 2 - 6, H), (W / 2 - 1, 220)], fill=(192, 184, 124, 255), width=6); return im

def solfjader(r, torr):
    """Solfjäderpalmens blad: vikta segment som är hopväxta inåt, djupt delade ytterst och med spetsar som hänger."""
    B = 2048; im = Image.new('RGBA', (B, B)); d = ImageDraw.Draw(im); cx, cy = B / 2, B * .905; n = 38; bas = np.array((138, 112, 78) if torr else (86, 106, 56)); up = np.array((0, -1.)) 
    for i in r.sample(range(n), n):
        if torr and r.random() < .16: continue
        am = -math.pi * (.03 + .94 * (i + .5) / n); mitt = math.sin(-am); u = math.pi * .94 / n; L = B * (.56 if torr else .70) * (.66 + .34 * mitt) * r.uniform(.88, 1.04); J = r.uniform(.36, .46); ton = bas * r.uniform(.76, 1.16) * np.array((r.uniform(.96, 1.08), 1, r.uniform(.9, 1.05)))
        böj = r.uniform(.05, .20) * (1.6 if torr else 1); sid = r.uniform(-.035, .035) * (2 if torr else 1); K = 12; P = []
        for k in range(K + 1):
            f = k / K; a = am + sid * f * f; q = max(0, f - .55) / .45; P.append((cx + math.cos(a) * L * f * (1 - .10 * q * q), cy + math.sin(a) * L * f - böj * L * q * q * (1 - mitt * .6)))
        b = lambda f: L * (math.sin(u / 2) * f * 1.02 if f < J else math.sin(u / 2) * J * 1.02 * (1 - ((f - J) / (1 - J)) ** 1.5) * .92 + .0015)
        def kant(s):
            U = []
            for k in range(K + 1):
                a, c = P[max(0, k - 1)], P[min(K, k + 1)]; x, y = c[0] - a[0], c[1] - a[1]; m = math.hypot(x, y) or 1; U.append((P[k][0] - y / m * b(k / K) * s, P[k][1] + x / m * b(k / K) * s))
            return U
        for s, l in ((-1, 1.15), (1, .74)): d.polygon(P + kant(s)[::-1], fill=(*[int(min(255, v * l)) for v in ton], 255))
        if r.random() < .5: q = P[-2]; d.line([q, (q[0] + r.uniform(-30, 30), q[1] - r.uniform(30, 90))], fill=(176, 158, 116, 255), width=4)
        d.line(P[:9], fill=(*[int(min(255, v * 1.32)) for v in ton], 255), width=5)
    d.polygon([(cx - 20, B), (cx + 20, B), (cx + 9, cy), (cx - 9, cy)], fill=(138, 114, 70, 255) if torr else (122, 126, 66, 255)); return im

def blod(im):
    """Fyller det genomskinliga med närmaste bladfärg, annars får kanterna en mörk rand på håll."""
    from scipy import ndimage as nd
    a = np.asarray(im).copy(); i = nd.distance_transform_edt(a[..., 3] < 128, return_distances=False, return_indices=True); med = a[..., :3][a[..., 3] > 200].mean(0); d = nd.distance_transform_edt(a[..., 3] < 128)[..., None]; f = np.clip(d / 90, 0, 1); a[..., :3] = a[i[0], i[1], :3] * (1 - f) + med * f; return Image.fromarray(a, 'RGBA')

def bygg(val):
    UT.mkdir(parents=True, exist_ok=True); r = random.Random(4); isl = [q for q in losa('isl')]; jac = losa('jac'); print(len(isl), 'blad', len(jac), 'parblad')
    isl = [q for q in isl if q.height > q.width * 1.3]; jac = sorted(jac, key=lambda q: -q.width * q.height); J = [rakna(jac[0], 90 - 6), rakna(jac[1], -90 + 6)] if jac[0].getbbox() else jac
    # skaftet ska peka nedåt: den smala, nästan tomma änden
    def ner(q):
        a = np.asarray(q)[..., 3]; h = q.height // 5; return q if a[-h:].sum() < a[:h].sum() else q.rotate(180)
    J = [ner(q) for q in J]; F = lambda L, ton, s=1., k=1.: [farg(q, ton, s, k) for q in L]
    smal = lambda L, k=.55: [q.resize((int(q.width * k), q.height)) for q in L]
    K = {  # bladens storlek: kortet är omkring 1,75 m brett, 2048 bildpunkter
        'fikus': lambda: kvist(F(isl, (62, 88, 42), .85), 3, 132, 40, 7, bred=.36, skott=8),
        'ek': lambda: kvist([ek(q, r) for q in F(isl[:4], (70, 98, 44))], 5, 180, 31, 6, skott=7),
        'platan': lambda: kvist([platan(q, r) for q in F(isl[:5], (92, 122, 52))], 7, 225, 21, 6, skott=7),
        'gleditsia': lambda: kvist([par(F(isl, (128, 150, 58), .9), r) for _ in range(4)], 9, 270, 19, 6, bred=.36, skott=6),
        'jakaranda': lambda: kvist(F(J, (96, 122, 62), .7), 11, 440, 7, 6, bred=.36, skott=3, blommor=[klocka(r, (142, 118, 206)) for _ in range(6)], nb=22, bst=80),
        'mesquite': lambda: kvist(F(J, (104, 122, 70), .8), 13, 250, 20, 6, bred=.36, skott=6),
        'paloverde': lambda: kvist([par(F(isl, (146, 156, 76), .9), r, 9, 300, 46) for _ in range(4)], 15, 200, 25, 7, bred=.36, bark=(128, 138, 72), skott=7),
        'ask': lambda: kvist(F(isl, (88, 116, 54), .85), 17, 170, 32, 6, skott=8),
        'oleanderrosa': lambda: kvist(smal(F(isl, (84, 108, 58), .85)), 19, 330, 17, 6, bred=.30, skott=3, blommor=[blomma(r, (226, 122, 152)) for _ in range(5)], nb=7, bst=120),
        'oleander': lambda: kvist(smal(F(isl, (92, 114, 60), .85)), 21, 310, 19, 6, bred=.32, skott=4),
        'oleandervit': lambda: kvist(smal(F(isl, (78, 104, 60), .85)), 23, 330, 17, 6, bred=.30, skott=3, blommor=[blomma(r, (236, 230, 220)) for _ in range(5)], nb=7, bst=120),
        'dadel': lambda: palmblad(r), 'solfjader': lambda: solfjader(r, False), 'solfjadertorr': lambda: solfjader(r, True),
    }
    for n, f in K.items():
        if val and n not in val: continue
        im = f(); im = blod(im).resize((512, 1024) if im.height > im.width else (1024, 1024), Image.LANCZOS); im.transpose(Image.FLIP_TOP_BOTTOM).save(UT / f'k_{n}.png'); print(n, f'täcker {(np.asarray(im)[..., 3] > 128).mean():.2f}')
    for n in BARK:
        if val and 'bark' not in val: continue
        a = np.asarray(Image.open(C / f'{n}_a.jpg').convert('RGB')).astype(float); g = a.mean(2, keepdims=True)
        if n == 'brun': a = (g * .75 + a * .25) * np.array([1.02, .97, .90]) * .92  # mossan bort
        if n == 'gra': a = (g * .82 + a * .18); a = a.mean((0, 1)) + (a - a.mean((0, 1))) * .55; a = a * 1.12  # fikus: slät och grå
        if n == 'palm': a = (g * .5 + a * .5) * np.array([.80, .74, .66])
        # jämna ut stora ljusskillnader så att skarvarna inte syns
        from scipy import ndimage as nd
        lj = nd.gaussian_filter(a.mean(2), 90, mode='wrap'); a = a * (.6 + .4 * (lj.mean() / lj)[..., None]); Image.fromarray(np.clip(a, 0, 255).astype('uint8')).resize((512, 512 if a.shape[0] == a.shape[1] else 1024), Image.LANCZOS).save(UT / f'b_{n}.png'); q = Image.open(C / f'{n}_n.jpg').convert('RGB'); q.resize((512, 512 if q.width == q.height else 1024), Image.LANCZOS).save(UT / f'n_{n}.png')

if __name__ == '__main__': hamta() if sys.argv[1:2] == ['hamta'] else bygg(sys.argv[2:])
