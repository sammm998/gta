"""Bygger människor ur MakeHuman/MPFB:s grundpaket (CC0): kropp ur formmål, kläder, hår, skelett och en gemensam texturatlas.
python tools/assets/human.py <sökväg till paketen> [namn ...]  ->  data/cache/human/{namn}.bin + _c.png (färg+alfa) + _n.png (normal xy, råhet).
Sedan: node tools/assets/pack_humans.mjs  ->  public/models/human/
TEX=512 = snabbt prov av formen (10 s, grova bilder), NAMN=prov = skriv till ett annat namn."""
import sys, os, json, gzip, re, colorsys, numpy as np; from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../map')); from build_bin import Bin; sys.path.insert(0, os.path.dirname(__file__)); import garment as sy, garment2 as s2; from ao import ao, spread, decal
PK = sys.argv[1]; HI = os.environ.get('HI', PK + '/../dl/ara/package/assets/textures')  # samma bilder i full storlek: npm ara3d-data 1.4.0 (CC0), textures/
MP = PK + '/anny/anny/data/mpfb2'; MH = PK + '/mh/package/public/data'; OUT = 'data/cache/human'; os.makedirs(OUT, exist_ok=True); Image.MAX_IMAGE_PIXELS = None
V, VT, F, FT, G, g = [], [], [], [], {}, None
for l in open(MP + '/3dobjs/base.obj'):
    t = l.split()
    if not t: continue
    if t[0] == 'v': V.append([float(x) for x in t[1:4]])
    elif t[0] == 'vt': VT.append([float(x) for x in t[1:3]])
    elif t[0] == 'g': g = t[1]; G.setdefault(g, [])
    elif t[0] == 'f': q = [x.split('/') for x in t[1:]]; G[g].append(len(F)); F.append([int(x[0]) - 1 for x in q]); FT.append([int(x[1]) - 1 if len(x) > 1 and x[1] else 0 for x in q])
V = np.array(V); VT = np.array(VT); BODY = [i for i in G['body']]
_t = {}
def target(p):
    if p not in _t:
        f = f'{MP}/targets/{p}.target.gz'; d = np.zeros_like(V)
        if not os.path.exists(f): print('saknar', p); _t[p] = d; return d
        q = f'{OUT}/t/{p}.npy'
        if os.path.exists(q): _t[p] = np.load(q); return _t[p]
        for l in gzip.open(f, 'rt'):
            if l[0] == '#' or not l.strip(): continue
            a = l.split(); d[int(a[0])] = [float(x) for x in a[1:4]]
        os.makedirs(os.path.dirname(q), exist_ok=True); np.save(q, d.astype(np.float32))
        _t[p] = d
    return _t[p]
MAC = json.load(open(MP + '/targets/macrodetails/macro.json'))['macrotargets']
def macro(k, v):
    for p in MAC[k]['parts']:
        if p['lowest'] <= v <= p['highest']: f = min(1, max(0, (v - p['lowest']) / (p['highest'] - p['lowest']))); r = {}; [r.__setitem__(n, w) for n, w in ((p['low'], 1 - f), (p['high'], f)) if n and w > .02]; return r
    q = min(MAC[k]['parts'], key=lambda p: min(abs(p['lowest'] - v), abs(p['highest'] - v))); return {(q['low'] if abs(q['lowest'] - v) < abs(q['highest'] - v) else q['high']): 1}  # mellan två intervall: närmaste ände
def body(s):
    ge, ag, mu, we, he, pr = macro('gender', s['g']), macro('age', s['age']), macro('muscle', s['mus']), macro('weight', s['wei']), macro('height', s.get('hei', .5)), macro('proportions', s.get('pro', .75)); o = V.copy()
    for r, rw in s['race'].items():
        for g, a in ge.items():
            for h, c in ag.items(): o += rw * a * c * target(f'macrodetails/{r}-{g}-{h}')
    for g, a in ge.items():
        for h, c in ag.items():
            for m, d in mu.items():
                for w, e in we.items():
                    k = a * c * d * e; b = f'{g}-{h}-{m}-{w}'; o += k * target(f'macrodetails/universal-{b}')
                    for x, f in he.items():
                        if x and 'average' not in x: o += k * f * target(f'macrodetails/height/{b}-{x}')
                    for x, f in pr.items():
                        if 'average' not in x and x: o += k * f * target(f'macrodetails/proportions/{b}-{x}')
    for t, w in s.get('t', {}).items(): o += w * target(t)
    return o
RIG = json.load(open(MP + '/rigs/standard/rig.game_engine.json')); RIG = RIG.get('bones', RIG); WG = json.load(open(MP + '/rigs/standard/weights.game_engine.json'))['weights']
ORD = []
def _ord(p):
    for k, v in RIG.items():
        if v['parent'] == p: ORD.append(k); _ord(k)
_ord('')
CUBE = {k: sorted({v for f in G[k] for v in F[f]}) for k in G if k.startswith('joint-')}
def joints(P): return np.array([P[CUBE[RIG[b]['head']['cube_name']]].mean(0) if RIG[b]['head']['strategy'] == 'CUBE' else P[RIG[b]['head']['vertex_indices']].mean(0) for b in ORD]), np.array([P[CUBE[RIG[b]['tail']['cube_name']]].mean(0) if RIG[b]['tail']['strategy'] == 'CUBE' else P[RIG[b]['tail']['vertex_indices']].mean(0) for b in ORD])
W = np.zeros((len(V), len(ORD)))
for b, l in WG.items():
    if b in ORD:
        for i, w in l: W[i, ORD.index(b)] = w
def hi(p):
    """Den stora bilden om den finns (2048 i stället för 512)."""
    if not p or not os.path.isdir(HI): return p
    q = p.replace('\\', '/').split('/'); f = q[-1].rsplit('.', 1)[0]; c = []
    if 'skins' in q: n = q[q.index('skins') + 1]; c = [f"skin_{n}{'2' if n.startswith('young_caucasian') and f.endswith('2') else ''}.jpg"]
    elif 'proxies' in q:
        k, n = q[q.index('proxies') + 1:q.index('proxies') + 3]; n = n.lower(); nr = '_normal' if re.search('(nrm|normal)', f, re.I) else ''
        if re.search('(_ao|ao$)', f, re.I): return p
        c = [f'hair_{n}.png'] if k == 'hair' and not nr else [f"eyes_{f.replace('_eye', '')}.png"] if k == 'eyes' else [f'outfit_{n}{nr}.jpg', f'outfit_{n}{nr}.png'] if k == 'clothes' else []
    return next((f'{HI}/{x}' for x in c if os.path.exists(f'{HI}/{x}')), p)
def load(kind, name):
    d = f'{MH}/proxies/{kind}/{name}'; f = [x for x in os.listdir(d) if x.endswith('.json')][0]; j = json.load(open(f'{d}/{f}')); q, uq, i, A = [], [], 0, j['faces']
    while i < len(A):
        t = A[i]; n = 4 if t & 1 else 3; q.append(A[i + 1:i + 1 + n]); i += 1 + n + (1 if t & 2 else 0); uq.append(A[i:i + n]); i += n
    m = j['materials'][0]; T = lambda k: f"{d}/{m[k]}" if m.get(k) and os.path.exists(f"{d}/{m[k]}") else None
    dv = j['metadata'].get('deleteVerts') or []; return dict(ref=np.array(j['ref_vIdxs']), w=np.array(j['weights']), off=np.array(j['offsets']), uv=np.array(j['uvs'][0]).reshape(-1, 2), f=q, ft=uq, dif=T('mapDiffuse'), nrm=T('mapNormal') or next((f'{d}/textures/{x}' for x in os.listdir(d + '/textures') if re.search('(nrm|normal)', x, re.I)), None), ao=T('mapAO'), dele=np.array(dv, bool) if len(dv) and isinstance(dv[0], (int, bool)) and len(dv) > 13000 else None)
def comps(n, f):
    p = list(range(n))
    def r(x):
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    for a in f:
        for b in a[1:]: p[r(a[0])] = r(b)
    return np.array([r(i) for i in range(n)])
lum = lambda a: a[..., 0] * .299 + a[..., 1] * .587 + a[..., 2] * .114
def recolor(a, col, k=1.0, con=1.0, M=None):
    """Byter färg men behåller veck och slitage. col None = grå (färgas i spelet)."""
    rgb = a[..., :3]; L = lum(rgb); m = (a[..., 3] > .3 if a.shape[2] > 3 else np.ones(L.shape, bool)) & (True if M is None else M[..., 0] > .5); mu = np.median(L[m & (L > .02)]) if (m & (L > .02)).any() else .3; d = np.clip((L / max(mu, .02)), 0, 2.4) ** con
    c = np.array([.72] * 3 if col is None else [int(col[i:i + 2], 16) / 255 for i in (0, 2, 4)]); o = a.copy(); o[..., :3] = np.clip(c * d[..., None], 0, 1) * k + rgb * (1 - k); return o
LOGO = {'male_casualsuit04_diffuse': (335, 100, 105, 100, 42), 'female_casualsuit02_diffuse': (481, 140, 140, 140, 60)}  # märke på tröjan: mitt, ren tygbit att kopiera, radie (delar av 600)
def img(p, s, mode='RGBA'):
    im = Image.open(hi(p)).convert(mode); q = LOGO.get(os.path.basename(p)[:-4])
    if q: k = im.size[0] / 600; x, y, u, v, r = [round(c * k) for c in q]; m = Image.new('L', (2 * r, 2 * r), 0); ImageDraw.Draw(m).ellipse((3, 3, 2 * r - 4, 2 * r - 4), fill=255); im.paste(im.crop((u - r, v - r, u + r, v + r)), (x - r, y - r), m.filter(ImageFilter.GaussianBlur(2)))
    return np.asarray(im.resize((s, s), Image.LANCZOS), np.float32) / 255
def mask(uv, ft, faces, s):
    from PIL import ImageDraw; im = Image.new('L', (s, s)); d = ImageDraw.Draw(im)
    for i in faces: d.polygon([(uv[k][0] * s, (1 - uv[k][1]) * s) for k in ft[i]], fill=255)
    return np.asarray(im.filter(ImageFilter.MaxFilter(9)), np.float32) / 255
# Huden har en egen indelning: ansiktet får dubbelt så många bildpunkter i båda led, resten av kroppen (mest under kläder) lite färre.
def _warp(a, b, k=2.35, r=.035):
    t = np.linspace(0, 1, 4097); d = 1 + (k - 1) * sy.ss(a - r, a + r, t) * (sy.ss(b + r, b - r, t) if b < 1 else 1); c = np.r_[0, np.cumsum((d[1:] + d[:-1]) / 2)]; return t, c / c[-1]
WX, WY = _warp(.748, 1.), _warp(.425, .622)  # var i hudbilden ansiktet ligger, från vänster och uppifrån
def warp(a, n):
    """Ritar om hudbilden till n × n med den indelningen, med medelvärden så att inget flimrar."""
    a = np.asarray(a, np.float32); a = a[..., None] if a.ndim == 2 else a
    for ax, (t, c) in ((0, WY), (1, WX)):
        m = a.shape[ax]; e = np.interp(np.arange(n + 1) / n, c, t) * m; mid = (e[1:] + e[:-1]) / 2; w = np.maximum(e[1:] - e[:-1], 1); lo, hi_ = np.clip(mid - w / 2, 0, m), np.clip(mid + w / 2, 0, m); C = np.concatenate([np.zeros_like(a.take([0], ax), np.float64), np.cumsum(a, ax, np.float64)], ax)
        def at(x): i = np.minimum(x.astype(int), m - 1); f = (x - i).reshape([-1 if k == ax else 1 for k in range(3)]); return C.take(i, ax) * (1 - f) + C.take(i + 1, ax) * f
        a = ((at(hi_) - at(lo)) / (hi_ - lo).reshape([-1 if k == ax else 1 for k in range(3)])).astype(np.float32)
    return a
_f = {}
def flecks(n):  # samma brus för alla, räknas en gång
    q = f'{OUT}/t/flecks{n}.npy'
    if n not in _f:
        if os.path.exists(q): _f[n] = np.load(q)
        else: yy, xx = np.mgrid[0:n, 0:n] / n; _f[n] = np.stack([sy.fbm(np.stack([xx * 26, yy * 26, xx * 0 + 2], -1), 4) - .5, sy.fbm(np.stack([xx * 90, yy * 90, xx * 0 + 7], -1), 3) - .5, sy.fbm(np.stack([xx * 420, yy * 420, xx * 0 + 5], -1), 2) - .5], -1).astype(np.float32); os.makedirs(f'{OUT}/t', exist_ok=True); np.save(q, _f[n])
    return _f[n]
SKINUV = {}
for i in BODY:
    for a_, b_ in zip(F[i], FT[i]): SKINUV.setdefault(a_, b_)
# Ansiktets rörelser: hopp i meter vid full styrka (samma tal i src/gfx/figures.ts)
FACE = dict(blink=(.02, {'eye-left-closure': 1, 'eye-right-closure': 1}), jaw=(.045, {'mouth-open': 1}), smile=(.02, {'mouth-corner-puller': .72, 'mouth-retraction': .35, 'mouth-elevation': .15, 'eye-left-slit': .25, 'eye-right-slit': .25}), brow=(.012, {'eyebrows-left-inner-up': 1, 'eyebrows-right-inner-up': 1, 'eyebrows-left-up': .8, 'eyebrows-right-up': .8, 'eyebrows-left-extern-up': .3, 'eyebrows-right-extern-up': .3}))
def build(name, s):
    S = int(os.environ.get('TEX', s.get('tex', 1024))); H = S // 2; A = np.zeros((2 * S, 2 * S, 4), np.float32); N = np.zeros((2 * S, 2 * S, 3), np.float32); N[..., :2] = .5; N[..., 2] = .8; A[..., 3] = 1
    P = body(s); parts = []; dele = np.zeros(len(V), bool); fl = P[BODY and sorted({v for f in BODY for v in F[f]})]; y0 = fl[:, 1].min(); sc = s['cm'] / 100 / (fl[:, 1].max() - y0)
    def put(x, y, z, c, n, r):  # lägger en bild i atlasen
        A[y:y + z, x:x + z] = c
        if n is not None: N[y:y + z, x:x + z, :2] = n[..., :2]
        N[y:y + z, x:x + z, 2] = r
    def place(uv, x, y, z): q = np.clip(uv, .002, .998); return np.stack([(x + q[:, 0] * z) / (2 * S), (y + (1 - q[:, 1]) * z) / (2 * S)], 1)
    # hud: finporer ur bildens högfrekvens
    Z = min(2048, S * 2) if 'TEX' in os.environ else 2048; sk = img(f"{MH}/skins/{s['skin']}", Z); sk[..., 3] = 1; tone = np.array(s.get('tone', [1, 1, 1])); u8 = Image.fromarray((np.clip(sk[..., :3], 0, 1) * 255).astype(np.uint8)); bl = np.asarray(u8.filter(ImageFilter.GaussianBlur(Z / 500)), np.float32) / 255; sk[..., :3] += (sk[..., :3] - bl) * .6  # skärpa
    nz, n2, n3 = np.moveaxis(flecks(Z), -1, 0); sk[..., :3] *= 1 + nz[..., None] * [.10, .17, .19] + n2[..., None] * [.05, .09, .10]  # fläckig hudton
    sk[..., :3] = np.clip(sk[..., :3] * tone, 0, 1); L = lum(sk); b = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(Z / 380)), np.float32) / 255; h = np.clip((L - b) * 5, -1, 1) + n3 * .5 + n2 * .25
    n = np.stack([.5 - np.gradient(h, axis=1) * .6, .5 + np.gradient(h, axis=0) * .6], -1).clip(0, 1); rough = np.clip(.52 - (L - b) * .8, .36, .7)
    # läpparna är blankare
    if s.get('beard'): sk[..., :3] = sy.beard(sk[..., :3], P, W, VT, [F[i] for i in BODY], [FT[i] for i in BODY], P[CUBE['joint-mouth']].mean(0), P[CUBE['joint-jaw']].mean(0), ORD.index('head'), Z, *s['beard'])
    # ögonbrynen målas i huden, mjukt. Alfa i huden = hur mycket bryn (får hårets färg i spelet)
    c = load('eyebrows', s['brow']); tx = img(c['dif'], 512); own = isinstance(s['hair'][1], tuple) and s['hair'][1][0]; tx = recolor(tx, own or None, 1, .5); tx[..., :3] *= .62 if own else .8; tx = np.asarray(Image.fromarray((tx.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.9)), np.float32) / 255; tx[..., 3] = np.clip(tx[..., 3] * 1.05, 0, .86); uvb = (VT[[[SKINUV[v] for v in r] for r in c['ref']]] * c['w'][..., None]).sum(1); T_, Q_ = zip(*[((a[0], a[i], a[i + 1]), (q[0], q[i], q[i + 1])) for a, q in zip(c['f'], c['ft']) for i in range(1, len(a) - 1)]); sk = sk.astype(np.float32); sk[..., 3] = 0; sk0 = sk[..., :3].copy(); decal(sk, uvb * [Z, -Z] + [0, Z] - .5, c['uv'].astype(float), np.array(T_), np.array(Q_), tx)
    if own: sk[..., 3] = 1
    else: sk[..., :3] = sk0; sk[..., 3] = 1 - sk[..., 3]  # färgas i spelet
    put(0, 0, S, warp(sk, S), warp(n, S), warp(rough, S)[..., 0])
    skinuv = lambda uv: np.stack([np.interp(uv[:, 0].clip(0, 1), *WX) * .5, np.interp(1 - uv[:, 1].clip(0, 1), *WY) * .5], 1)
    # egna plagg: linne och keps och klocka i en ruta, shorts i en annan, alla i kroppens egen UV-karta
    JJ = dict(zip(ORD, joints(P)[0])); hb = ORD.index('head'); bf, bt = [F[i] for i in BODY], [FT[i] for i in BODY]; under = lambda q: np.full(len(q), -9.); box = np.zeros((S, S, 4), np.float32); boxn = np.zeros((S, S, 3), np.float32) + [.5, .5, .85]
    def sew(c, C, N_, ro, m, reg, slot):
        x, y = slot; m3 = m[..., None]; A[y:y + S, x:x + S] = np.where(m3, C, A[y:y + S, x:x + S]); N[y:y + S, x:x + S, :2] = np.where(m3, N_ if N_ is not None else .5, N[y:y + S, x:x + S, :2]); N[y:y + S, x:x + S, 2] = np.where(m, ro, N[y:y + S, x:x + S, 2]); parts.append((c.p, c.w, c.tri.tolist(), c.tt.tolist(), place(c.uv, x, y, S), np.full(len(c.p), reg, np.uint8), None))
    ix = lambda f: np.array([i for i, b_ in enumerate(ORD) if f(b_)]); arm = ix(lambda b_: b_.startswith(('lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')) or b_ in ('head', 'neck_01')); far = ix(lambda b_: b_.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')))
    hem = last = None; last_tuck = False; edge = .025
    for it in s.get('sew', []):
        k, a = it[0], it[1] if len(it) > 1 else {}
        if k == 'tank': c, *o = sy.tank(P, W, VT, bf, bt, JJ, S, ix(lambda b_: b_.startswith(('lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')) or b_ == 'head'), **a); sew(c, *o, 1, (S, 0)); edge = .05; dele |= (c.field(P, W) > .62) & ((W[:, far].sum(1) < .3) | (P[:, 1] > JJ['upperarm_l'][1] - 1.7))
        elif k == 'shorts': c, *o = sy.shorts(P, W, VT, bf, bt, JJ, S, far, **a); sew(c, *o, 2, (S, S)); dele |= c.field(P, W) > .5
        elif k == 'cap': c, *o, under = sy.cap(P, W, VT, bf, bt, JJ, hb, S, **a); sew(c, *o, 7, (S, 0)); dele |= (c.field(P, W) > .3)
        elif k == 'capf':  # keps med skärmen fram: samma keps, kroppen vänd ett halvt varv
            hd = P[W[:, hb] > .9]; cz = hd[:, 2].min() + hd[:, 2].max(); turn = lambda q: np.stack([-q[:, 0], q[:, 1], cz - q[:, 2]], 1); c, *o, u_ = sy.cap(turn(P), W, VT, bf, bt, JJ, hb, S, tl=-.06, dn=.90, **a); dele |= c.field(turn(P), W) > .3; c.p = turn(c.p); under = lambda q, u_=u_, turn=turn: u_(turn(q)); sew(c, *o, 7, (S, 0))
        elif k == 'watch': c, *o = sy.watch(P, W, VT, bf, bt, JJ, S, **a); sew(c, *o, 7, (S, 0))
        elif k == 'top':
            pat = a.get('pat'); fab = pat if pat in ('floral', 'sequin', 'dots') else None; q = dict(a); q['pat'] = None if fab else pat; (c, C, N_, ro, m), kr = s2.top(P, W, VT, bf, bt, JJ, S, ix(lambda b_: b_.startswith(('hand', 'thumb', 'index', 'middle', 'ring', 'pinky') + (() if a.get('sleeve', .62) > 1 else ('lowerarm',))) or b_ == 'head'), **q); C, N_, ro = s2.bodice(c, C, N_, ro, m, JJ, S, fab, a.get('col')); sew(c, C, N_, ro, m, 7 if a.get('fix') else 1, (S, 0)); dele |= (c.raw(P) > .42) & (W[:, c.no if a.get('sleeve', .62) > .01 else far].sum(1) < .3); last = c; last_tuck = bool(a.get('tuck')); hem = None if a.get('tuck') or a.get('waist') else c.p[c.p[:, 1] < c.p[:, 1].min() + .3][:, 1].mean()
            if kr: rect = (.26, .86, .24, .12); kr.uv = np.stack([rect[0] + kr.uv[:, 0] * rect[2], 1 - (rect[1] + (1 - kr.uv[:, 1]) * rect[3])], 1); sew(kr, *s2.paint(S, rect, 'collar', col='6a6a6a' if pat == 'hawaii' else a.get('col')), 7 if a.get('fix') else 1, (S, 0))
        elif k == 'legs': c, *o = s2.legs(P, W, VT, bf, bt, JJ, S, far, hem=hem, over=.045 if last_tuck else 0., **a); sew(c, *o, 7 if a.get('fix') else 2, (S, S)); dele |= (c.raw(P) > .35) & (W[:, far].sum(1) < .3)
        elif k == 'skirt': c, *o = s2.skirt(P, W, JJ, S, far, src=last, names=ORD, **a); sew(c, *o, 7 if a.get('fix') else a.get('reg', 1), (S, S)); y_ = JJ['spine_01'][1] if a.get('y0') is None else a['y0']; dele |= (P[:, 1] < y_ - .1) & (P[:, 1] > y_ - a.get('length', 2.6) + .7) & (W[:, far].sum(1) < .3)
        elif k == 'glasses': eye = lambda q: P[CUBE[f'joint-{q}-eye']].mean(0); c, rect = s2.glasses(P, W, eye('l') if eye('l')[0] > 0 else eye('r'), eye('r') if eye('l')[0] > 0 else eye('l'), hb, style=a.get('style', 'way')); sew(c, *s2.paint(S, rect, 'glasses', **{x: y for x, y in a.items() if x != 'style'}), 7, (S, 0))
        elif k == 'hat': c, rect, under, hv = s2.hat(P, W, hb, a.get('kind', 'straw')); b0 = {'straw': (hv[3] - .01, hv[4] + .07), 'cowboy': (hv[3], hv[4] + .03), 'bucket': (.0, .0)}[a.get('kind', 'straw')]; sew(c, *s2.paint(S, rect, a.get('kind', 'straw'), band=b0, **{x: y for x, y in a.items() if x != 'kind'}), 7, (S, 0)); dele |= under(P) * (W[:, hb] > .9) > .25
    def cloth(kind, nm, slot, cols, rough, reg, alpha=False, grow=0):
        nonlocal dele; c = load(kind, nm); x, y, z = slot; q = (P[c['ref']] * c['w'][..., None]).sum(1) + c['off']; wt = (W[c['ref']] * np.clip(c['w'], 0, None)[..., None]).sum(1); a = img(c['dif'], z)
        if c['ao']: a[..., :3] *= (img(c['ao'], z)[..., :3] * .75 + .25)
        nr = img(c['nrm'], z, 'RGB') if c['nrm'] else None; co = comps(len(q), c['f'])
        if nr is None and kind == 'hair': hl = lum(a) * (a[..., 3] > .2); hl = np.asarray(Image.fromarray((hl.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255; nr = sy.bump(hl / max(hl[a[..., 3] > .5].mean() if (a[..., 3] > .5).any() else .3, .05), .55)
        fc = np.array([co[f[0]] for f in c['f']]); cy = {k: q[co == k, 1].mean() for k in set(co)}; R = np.full(len(q), reg, np.uint8)
        if s.get('drop') and kind == 'clothes' and nm in s['drop']: dr = s['drop'][nm]; order = sorted(cy, key=lambda k: -(co == k).sum()); bad = [k for k in cy if (cy[k] >= 0) == (dr == 'top')]; keep = [i for i in range(len(fc)) if fc[i] not in bad]; c['f'] = [c['f'][i] for i in keep]; c['ft'] = [c['ft'][i] for i in keep]; fc = fc[keep]
        if isinstance(cols, dict):
            low = [k for k in cy if cy[k] < 0]; up = [k for k in cy if cy[k] >= 0]; up.sort(key=lambda k: -(co == k).sum()); gr = {'bottom': low, 'top': up[:1], 'shirt': up[1:2], 'inner': up[2:]}; base = a.copy()
            for g_, ks in gr.items():
                if not ks: continue
                for k in ks: R[co == k] = {'bottom': 2, 'top': 1, 'shirt': 8, 'inner': 8}[g_]
                if g_ in cols: m = mask(c['uv'], c['ft'], [i for i in range(len(fc)) if fc[i] in ks], z)[..., None]; v = cols[g_]; a[:] = recolor(base, v[0], v[1], v[2], m) * m + a * (1 - m)
        elif cols is not False: a = recolor(a, *(cols if isinstance(cols, tuple) else (cols,)))
        if not alpha: a[..., 3] = 1
        if nm == 'HighPolyEyes': keep = [i for i in range(len(fc)) if not (np.abs(c['uv'][c['ft'][i]].mean(0) - [.937, .069]) < .1).all()]; c['f'] = [c['f'][i] for i in keep]; c['ft'] = [c['ft'][i] for i in keep]; fc = fc[keep]  # den genomskinliga hornhinnan blev svart
        if kind == 'teeth':  # bara framtänderna, och bara den sida som syns
            zf = {k: q[co == k, 2].mean() - P[CUBE['joint-mouth']].mean(0)[2] for k in cy}; keep = [i for i, v in enumerate(c['f']) if zf[fc[i]] > .62 and (co == fc[i]).sum() < 200 and np.cross(q[v[1]] - q[v[0]], q[v[2]] - q[v[0]])[2] > -1e-5]; c['f'] = [c['f'][i] for i in keep]; c['ft'] = [c['ft'][i] for i in keep]; a[..., :3] = np.clip(a[..., :3] * [.86, .83, .76], 0, 1); q = q.copy(); up = np.array([cy[co_] > np.median([cy[k_] for k_ in cy if zf[k_] > .62 and (co == k_).sum() < 200]) for co_ in co]); q[up, 1] -= .05
        if kind == 'hair' and s.get('sew'):  # under kepsen finns inget hår, och luggen skärs bort
            g = under(q); hc = P[W[:, hb] > .9]; mid = np.array([0, 0, (hc[:, 2].min() + hc[:, 2].max()) / 2]); in_ = sy.ss(-.5, .1, g)[:, None]; q = q + (mid * [1, 0, 1] + q * [0, 1, 0] - q) * in_ * .13; keep = [i for i, v in enumerate(c['f']) if g[v].min() < .12 and not (q[v].mean(0)[2] > mid[2] + s.get('fringe', 9) )]; c['f'] = [c['f'][i] for i in keep]; c['ft'] = [c['ft'][i] for i in keep]
        put(x, y, z, a, nr, rough)
        if c['dele'] is not None and kind == 'clothes': dele[:min(len(c['dele']), len(V))] |= c['dele'][:len(V)]
        if nm.startswith('shoes') and s.get('sock'):  # låga strumpor
            lim = y0 + s['sock']; keep = [i for i, v in enumerate(c['f']) if q[v][:, 1].mean() < lim]; c['f'] = [c['f'][i] for i in keep]; c['ft'] = [c['ft'][i] for i in keep]; dele &= ~((P[:, 1] > lim - .14) & (P[:, 1] < y0 + 3.5))
        parts.append((q, wt, c['f'], c['ft'], place(c['uv'], x, y, z), R, (c['ref'], np.clip(c['w'], 0, None)) if kind in ('eyes', 'eyelashes', 'teeth') else None))
    for it in s.get('wear', []): cloth('clothes', it[0], (S, 0, S) if it[1] == 'suit' else (0, S, H) if it[1] == 'shoes' else (S, S, S), it[2], it[3], {'suit': 1, 'shoes': 3}.get(it[1], 7))
    cloth('hair', s['hair'][0], (H, S, H), s['hair'][1], .42 if s.get('hero') else .60 if not s['hair'][0].startswith(('afro', 'short04')) else .82, 4, True)
    for i in range(1, len(s['hair']) // 2): cloth('hair', s['hair'][2 * i], (H, S + H, H), s['hair'][2 * i + 1], .5, 4, True)
    if s.get('strands'): C4, Nl = sy.lock(H, s['hair'][1][0]); put(H, S + H, H, C4, Nl, .42); pp, TT, uu, ww = sy.strands(P, W, hb, under, **s['strands']); parts.append((pp, ww, TT.tolist(), TT.tolist(), place(uu, H, S + H, H), np.full(len(pp), 4, np.uint8), None))
    cloth('eyes', 'HighPolyEyes' if s.get('hero') else 'Low-Poly', (0, S + H, H // 2), False, .06, 5); e = img(f"{MH}/proxies/eyes/{'HighPolyEyes' if s.get('hero') else 'Low-Poly'}/textures/{s['eye']}_eye.png", H // 2); e[..., 3] = 1; g = lum(e)[..., None]; e[..., :3] = (g + (e[..., :3] - g) * (.50 if 'brown' in s['eye'] else .72)) * [.97, .95, .93]; A[S + H:S + H + H // 2, 0:H // 2] = e
    cloth('teeth', 'Teeth_Base', (H // 2, S + H, H // 2), False, .18, 7); cloth('eyelashes', s.get('lash', 'Eyelashes01'), (0, S + H + H // 2, H // 2), False, .6, 6, True)
    parts.insert(0, (P, W, [F[i] for i in BODY if not dele[F[i]].all()], [FT[i] for i in BODY if not dele[F[i]].all()], skinuv(VT), np.zeros(len(V), np.uint8), 0))
    mo = []
    for k, (full, us) in FACE.items(): mo.append(sum(rw * w * target(f'expression/units/{r}/{t}') for r, rw in s['race'].items() for t, w in us.items()) * sc / full)
    oP, oN, oU, oJ, oW, oR, oI, oM = [], [], [], [], [], [], [], []; base = 0
    for q, wt, f, ft, uv, R, via in parts:
        nn = np.zeros_like(q); tri = []; tt = []
        for a, b in zip(f, ft):
            for i in range(1, len(a) - 1): tri.append((a[0], a[i], a[i + 1])); tt.append((b[0], b[i], b[i + 1]))
        tri, tt = np.array(tri), np.array(tt); c = np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]); [np.add.at(nn, tri[:, k], c) for k in range(3)]; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
        key = tri.reshape(-1).astype(np.int64) * 200000 + tt.reshape(-1); u, inv = np.unique(key, return_inverse=True); vi, ui = u // 200000, u % 200000; top = np.argsort(-wt[vi], 1)[:, :4]; ww = np.take_along_axis(wt[vi], top, 1); ww /= ww.sum(1, keepdims=True) + 1e-12; wq = np.round(ww * 255).astype(int); wq[:, 0] += 255 - wq.sum(1)
        oP.append((q[vi] - [0, y0, 0]) * sc); oN.append(nn[vi]); oU.append(uv[ui]); oJ.append(top); oW.append(wq); oR.append(R[vi]); oI.append(inv + base); base += len(vi)
        D = np.zeros((len(q), 4, 3)) if via is None else np.stack(mo, 1) if isinstance(via, int) else np.stack([(m[via[0]] * via[1][..., None]).sum(1) for m in mo], 1)
        if (R == 5).any():  # ögat: i stället för käke och leende ligger här hur det rör sig när det vrids åt sidan och uppåt
            for sg in (-1, 1): k = q[:, 0] * sg > 0; r = (q[k] - q[k].mean(0) * [1, 1, 0] - [0, 0, (q[k][:, 2].max() + q[k][:, 2].min()) / 2 - .02]) * sc; o0 = r[:, 0] * 0; D[k, 0] = 0; D[k, 3] = 0; D[k, 1] = np.stack([r[:, 2], o0, -r[:, 0]], 1) / FACE['jaw'][0]; D[k, 2] = np.stack([o0, r[:, 2], -r[:, 1]], 1) / FACE['smile'][0]
        oM.append(D[vi].reshape(-1, 12))
    cP, cN, cU, cR, cI = np.concatenate(oP), np.concatenate(oN), np.concatenate(oU), np.concatenate(oR), np.concatenate(oI).astype(np.int64).reshape(-1, 3); q = ao(cP * 10 / sc * sc, cN, cI, ~np.isin(cR[cI[:, 0]], (6,)))
    if s.get('loose'): q2 = ao(cP * 10 / sc * sc, cN, cI, ~np.isin(cR[cI[:, 0]], (4, 6))); q = np.where(cR == 4, q, q * .25 + q2 * .75)  # luftigt hår släpper igenom ljus
    q0 = q; px = np.full((2 * S, 2 * S), -1.); ok = ~np.isin(cR[cI[:, 0]], (4, 6)); spread(px, cU * (2 * S) - .5, cI[ok], q, 2 * S); px = np.where(px < 0, 1, px); q = np.asarray(Image.fromarray((px * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(S / 700)), np.float32) / 255; mc, (mq, mp) = P[CUBE['joint-mouth']].mean(0), (np.ones(len(cP)), cP / sc + [0, y0, 0]); lipz = P[[v for v in SKINUV if abs(P[v, 0]) < .1 and abs(P[v, 1] - mc[1] + .35) < .12]][:, 2].max(); inne = (cR == 0) & (np.abs(mp[:, 0]) < .42) & (np.abs(mp[:, 1] - mc[1] + .3) < .42) & (mp[:, 2] < lipz - .13) & (q0 < .10); mq[inne] = .22; pm = np.full((2 * S, 2 * S), -1.); spread(pm, cU * (2 * S) - .5, cI[cR[cI[:, 0]] == 0], mq, 2 * S); A[..., :3] *= np.where(pm < 0, 1, pm)[..., None].astype(np.float32); print('munhåla', inne.sum())
    reg = np.full((2 * S, 2 * S), .72, np.float32); reg[:S, :S] = .5; reg[S + H:S + H + H // 2, :H // 2] = .28; reg[S + H:S + H + H // 2, H // 2:H] = .40; q = np.clip(q * 1.12, .12, 1) ** 1.05; k = (1 - reg * (1 - q))[..., None]; A[..., :3] *= np.where((np.arange(2 * S)[:, None] < S) & (np.arange(2 * S)[None] < S), 1, 0)[..., None] * (k ** np.array([.72, 1.05, 1.1]) - k) + k
    J, T = joints(P); b = Bin(); b.put('P', np.concatenate(oP).astype(np.float32)); b.put('N', np.concatenate(oN).astype(np.float32)); b.put('U', np.concatenate(oU).astype(np.float32)); b.put('J', np.concatenate(oJ).astype(np.uint8)); b.put('W', np.concatenate(oW).clip(0, 255).astype(np.uint8)); b.put('R', np.concatenate(oR)); mm = np.concatenate(oM); print(name, 'ansiktsrörelser', np.abs(mm.reshape(-1, 4, 3)).max((0, 2)).round(2)); b.put('M', np.round(mm.clip(-1, 1) * 127).astype(np.int8)); b.put('I', np.concatenate(oI).astype(np.uint32)); b.put('B', ((J - [0, y0, 0]) * sc).astype(np.float32)); b.put('T', ((T - [0, y0, 0]) * sc).astype(np.float32))
    b.save(f'{OUT}/{name}.bin', bones=ORD, parent=[ORD.index(RIG[x]['parent']) if RIG[x]['parent'] else -1 for x in ORD], gender=s['g'], hero=bool(s.get('hero')), edge=edge, lods=s.get('lods', [14000, 4500, 1200])); Image.fromarray((A * 255).clip(0, 255).astype(np.uint8)).save(f'{OUT}/{name}_c.png', compress_level=1); Image.fromarray((N * 255).clip(0, 255).astype(np.uint8)).save(f'{OUT}/{name}_n.png', compress_level=1); print(name, base, 'hörn', len(np.concatenate(oI)) // 3, 'trianglar', flush=True)
    from trim import read, write, trim; h_, a_ = read(f'{OUT}/{name}.bin'); trim(h_, a_); write(f'{OUT}/{name}.bin', h_, a_)  # hud under kläderna
from human_list import LIST
if __name__ == '__main__':
    for n in sys.argv[2:] or LIST: build(os.environ.get('NAMN', n), LIST[n])
