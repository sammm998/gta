"""Upphöjda tunnelbanor och järnvägar: höjd längs spåren med ramper, stålpelare vid trottoarkanten, stationer med plattform, tak och trappor.

hogbana.init(D) räknar ut allt en gång. hogbana.ut(...) skriver det som ligger i ett block:
  tb/tv = spår (som förut), te = ett tal per punkt: 1 = yttersta spåret till vänster, 2 = till höger, 4 = stålbana under
  vb    = portaler: x, z, räls (y*50), riktning*1e4, pelare vänster*100, pelare höger*100, mark vänster, mark höger, halva bredden*100
  sb/sv = plattformar: antal snitt, y, vägg vänster, vägg höger, namn, tak från, tak till, trappans snitt (-1 = ingen), trappans sida / snitt: vänster x z, höger x z
"""
import math, re, heapq
import numpy as np, shapely
from collections import defaultdict
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
from config import *

UPP, GAP = 8.4, 6.6   # rälsens höjd över gatan, största avstånd mellan två spår på samma bana
H = None


def num(v, d=None):
    try: return float(str(v).split(';')[0].split()[0])
    except (ValueError, IndexError): return d


def kort(nm):
    """82nd Street -> 82 St, som på skyltarna."""
    nm = re.sub(r'(\d+)(st|nd|rd|th)\b', r'\1', nm or '').replace('–', '-').replace('—', '-')
    for a, b in (('Street', 'St'), ('Avenue', 'Av'), ('Boulevard', 'Blvd'), ('Parkway', 'Pkwy'), ('Road', 'Rd'), ('Heights', 'Hts'), ('Square', 'Sq'), ('Junction', 'Jct')): nm = re.sub(rf'\b{a}\b', b, nm)
    return nm.encode('ascii', 'ignore').decode()[:30].strip()


def init(D):
    global H
    import gator
    n, dem = D.n, D.dem; H = dict(y={}, bents=[], st=[]); upp = lambda t: t.get('bridge') not in (None, 'no'); tun = lambda t: t.get('tunnel') not in (None, 'no') or (num(t.get('layer'), 0) or 0) < 0
    SP = ('rail', 'subway', 'light_rail', 'narrow_gauge'); el = [k for k, (_, t, xz) in enumerate(n.rail) if t.get('railway') in SP and upp(t) and not tun(t) and D.rL[k].length > 1]
    if not el: return
    key = lambda p: (round(p[0], 1), round(p[1], 1)); low = {key(p) for k, (_, t, xz) in enumerate(n.rail) if t.get('railway') in SP and not (upp(t) and not tun(t)) for p in (xz[0], xz[-1])}
    # ---- höjder: mjuk kurva som går ner i marken där banan slutar. Litet ekvationssystem: följ målet, men böj inte för tvärt
    import scipy.sparse as sp; from scipy.sparse.linalg import spsolve
    ix = {}; mal, vikt, E = [], [], []; W = {}
    def nod(p, m, v):
        a = key(p)
        if a not in ix: ix[a] = len(mal); mal.append(m); vikt.append(v)
        elif v > vikt[ix[a]] or v == vikt[ix[a]] and m > mal[ix[a]]: mal[ix[a]] = m; vikt[ix[a]] = v
        return ix[a]
    for k in el:
        t = n.rail[k][1]; L = D.rL[k].segmentize(12); q = np.asarray(L.coords); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; g = dem(q[:, 0], q[:, 1]); lay = num(t.get('layer'), 1) or 1; ids = []
        for j, p in enumerate(q):
            b = gator.brohojd(n, *p); m = float(g[j]) + UPP + max(0, lay - 2) * 5.5; v = 1 / 90 ** 2 * 12
            if b and b > m: m, v = b + .3, 5
            if j in (0, len(q) - 1) and key(p) in low: m, v = float(g[j]) + .1, 1e3
            ids.append(nod(p, m, v))
        for a, b, d in zip(ids[:-1], ids[1:], np.diff(s)): E.append((a, b, 1 / max(d, .5)))
        W[k] = (s, ids)
    N = len(mal); a, b, w = map(np.array, zip(*E)); r = np.r_[a, b, a, b]; c = np.r_[a, b, b, a]; A = sp.csr_matrix((np.r_[w, w, -w, -w], (r, c)), shape=(N, N)) + sp.diags(np.array(vikt)); y = spsolve(A.tocsc(), np.array(vikt) * np.array(mal))
    for k, (s, ids) in W.items(): H['y'][k] = (s, y[ids])
    H['el'] = set(el); TL = [D.rL[k] for k in el]; TT = STRtree(TL); H['TL'], H['TT'], H['ek'] = TL, TT, el
    # ---- plattformar
    PL = []
    for k, (_, t, xz) in enumerate(n.rail):
        if t.get('railway') == 'platform' and upp(t) and len(xz) > 3 and np.allclose(xz[0], xz[-1]):
            g = shapely.Polygon(xz).buffer(0)
            if g.geom_type == 'Polygon' and g.area > 60: PL.append((g, t.get('name') or ''))
    PT = STRtree([p[0] for p in PL]) if PL else None
    # ---- portaler var 15:e meter
    nat = defaultdict(list); n_flytt = 0
    def grann(p, nn, R=16.):
        """Spår och plattformar tvärs över banan genom p: (minsta, största) sidomått för den bana p hör till, y för rälsen."""
        l = LineString([p - nn * R, p + nn * R]); O = []
        for i in TT.query(l, predicate='intersects'):
            x = l.intersection(TL[i])
            for c in getattr(x, 'geoms', [x]):
                if c.geom_type == 'Point': O.append((float(np.dot([c.x - p[0], c.y - p[1]], nn)),) * 2)
        if PT is not None:
            for i in PT.query(l, predicate='intersects'):
                x = l.intersection(PL[i][0])
                for c in getattr(x, 'geoms', [x]):
                    if c.geom_type == 'LineString': d = [float(np.dot(np.array(e) - p, nn)) for e in (c.coords[0], c.coords[-1])]; O.append((min(d) + 1.0, max(d) - 1.0))
        a = b = 0.; andra = True
        while andra:
            andra = False
            for u, v in O:
                if u < a and v > a - GAP or v > b and u < b + GAP: a, b = min(a, u), max(b, v); andra = True
                O = [o for o in O if not (o[0] >= a and o[1] <= b)]
                if andra: break
        return a, b
    for k, L in zip(el, TL):
        s, ids = W[k]; yy = y[ids]; m = max(1, round(L.length / 15))
        if L.length < 5: continue
        for j in range(m):
            d0 = (j + .5) * L.length / m; p = np.array(L.interpolate(d0).coords[0]); q = np.array(L.interpolate(min(L.length, d0 + 1)).coords[0]) - np.array(L.interpolate(max(0, d0 - 1)).coords[0]); u = q / (np.hypot(*q) or 1); nn = np.array([-u[1], u[0]]); h = float(np.interp(d0, s, yy))
            if h - float(dem(*p)) < 3.4 or gator.brohojd(n, *p): continue
            a, b = grann(p, nn); mid = p + nn * (a + b) / 2; half = (b - a) / 2 + 1.75
            if half > 15: continue
            cell = (int(mid[0] // 12), int(mid[1] // 12))
            if any(math.hypot(mid[0] - x, mid[1] - z) < 10.5 for i in (-1, 0, 1) for o in (-1, 0, 1) for x, z in nat[(cell[0] + i, cell[1] + o)]): continue
            bast = None
            for f in (0, 2.5, -2.5, 5, -5, 7.5, -7.5, 10, -10):
                if not -1 < d0 + f < L.length + 1 and f: continue
                c0 = mid + u * f; off = []; fel = 0
                for sg in (-1, 1):
                    o = half + .55; v = c0 + nn * sg * o
                    for i in D.eT.query(Point(*v).buffer(16)):
                        e = n.edges[i]; w = n.ways[e['w']]
                        if D.elev[i] or w['tunnel'] or w['cid'] > 13: continue
                        dd = D.eL[i].distance(Point(*v)); hw = w['w'] / 2
                        if dd > hw + .35: continue
                        t0 = D.eL[i].project(Point(*v)); e2 = np.array(D.eL[i].interpolate(min(e['L'], t0 + 1)).coords[0]) - np.array(D.eL[i].interpolate(max(0, t0 - 1)).coords[0]); cs = abs(np.dot(e2, u)) / (np.hypot(*e2) or 1)
                        if cs > .86:
                            c = np.array(D.eL[i].interpolate(t0).coords[0]); si = float(np.dot(v - c, nn * sg)); ny = o + hw + .5 - si   # ut till trottoarkanten
                            if 0 < ny - o < 9: o = ny; v = c0 + nn * sg * o
                            elif ny > o: fel += .3
                        elif 0 < t0 < e['L']: fel += 1
                    for i in D.bT.query(Point(*v).buffer(.6), predicate='intersects'):
                        if not (D.bl[i][6] or 0) > 3 and D.bl[i][3] not in ('roof', 'canopy', 'train_station'): o = half + .3; fel += .4; break
                    off.append(o)
                if bast is None or fel < bast[0] - .05: bast = (fel, c0, off)
                if fel == 0: break
            fel, c0, off = bast; nat[(int(c0[0] // 12), int(c0[1] // 12))].append(tuple(c0)); g = [float(dem(*(c0 + nn * sg * o))) for sg, o in zip((-1, 1), off)]; H['bents'].append((c0[0], c0[1], h, math.atan2(u[1], u[0]), off[0], off[1], g[0], g[1], half))
    # ---- stationer
    for g, nm in PL:
        r = np.asarray(g.minimum_rotated_rectangle.exterior.coords); e0, e1 = r[1] - r[0], r[2] - r[1]; u = e0 if np.hypot(*e0) > np.hypot(*e1) else e1; LL = float(np.hypot(*u)); u = u / LL; nn = np.array([-u[1], u[0]]); c = np.array(g.centroid.coords[0])
        pr = (np.asarray(g.exterior.coords) - c) @ u; s0, s1 = pr.min() + .15, pr.max() - .15; m = max(2, round((s1 - s0) / 9)); Q = []
        for s in np.linspace(s0, s1, m + 1):
            p = c + u * s; x = LineString([p - nn * 40, p + nn * 40]).intersection(g); x = max(getattr(x, 'geoms', [x]), key=lambda q: q.length)
            if x.is_empty or x.geom_type != 'LineString' or x.length < 1.2: continue
            d = sorted(float(np.dot(np.array(q) - c, nn)) for q in (x.coords[0], x.coords[-1])); Q.append((s, *d))
        if len(Q) < 3: continue
        sida = []; hy = []
        for w in (1, 2):
            z = 0
            for q in Q[1:-1]:
                p = Point(*(c + u * q[0] + nn * q[w])); i = TT.nearest(p); dd = TL[i].distance(p)
                if dd < 2.9:
                    z += 1; k = el[i]; hy.append(float(np.interp(TL[i].project(p), W[k][0], y[W[k][1]])))
            sida.append(z > len(Q) * .3)
        if not hy or not any(sida): continue
        py = float(np.median(hy)) + 1.05; mark = [float(dem(*(c + u * q[0]))) for q in Q]
        if py - max(mark) < 4: continue
        if not nm:   # kartan saknar namnet: stationerna heter efter tvärgatan
            bas = None; mitt = LineString([c + u * s0, c + u * s1])
            for i in D.eT.query(mitt.buffer(12), predicate='intersects'):
                w = n.ways[n.edges[i]['w']]
                if not w['nm'] or not 2 <= w['cid'] <= 11 or w['tunnel']: continue
                e = np.asarray(D.eL[i].coords); e = e[-1] - e[0]
                if abs(np.dot(e, u)) / (np.hypot(*e) or 1) > .6: continue
                v = D.eL[i].distance(Point(*c)) / LL + w['cid'] * .05
                if bas is None or v < bas[0]: bas = (v, w['nm'])
            nm = bas[1] if bas else ''
        # trappa från trottoaren: utanpå väggen, längs plattformen
        tr = (-1, 0, 0); tp = None; vag = [w for w in (0, 1) if not sida[w]]; tall = []
        for w in vag:
            sg = -1 if w == 0 else 1
            for j in range(1, len(Q) - 1):
                for d in (1, -1):
                    st = c + u * (Q[j][0] + d * .8) + nn * (Q[j][w + 1] + sg * 1.35); rise = py - float(dem(*(st + u * d * 15))) - .15; run = rise * 1.62; bot = st + u * d * run
                    ln = LineString([st, bot]); bad = 0
                    for i in D.eT.query(ln.buffer(16)):
                        e = n.edges[i]; ww = n.ways[e['w']]
                        if D.elev[i] or ww['tunnel'] or ww['cid'] > 13: continue
                        if D.eL[i].distance(Point(*bot)) < ww['w'] / 2 + 1.0 or D.eL[i].distance(Point(*(bot + u * d * 2))) < ww['w'] / 2 + .6: bad += 10
                        elif D.eL[i].distance(Point(*(bot - u * d * 5))) < ww['w'] / 2: bad += 4
                    for i in D.bT.query(ln.buffer(1.1), predicate='intersects'):
                        if D.bl[i][3] not in ('roof', 'canopy', 'train_station'): bad += 10; break
                    tall.append((bad + abs(j - len(Q) / 2) * .02, j, w, d, st, bot, py, py - rise))
        if tall:
            t = min(tall, key=lambda q: q[0])
            if t[0] < 6: tr = (t[1], t[2], t[3]); tp = [round(float(v), 1) for v in (*t[5], *t[4])]; H.setdefault('trapp', []).append((*t[4], *t[5], t[6], t[7]))
        a, b = round(len(Q) * .18), round(len(Q) * .82)
        H['st'].append(dict(c=c, y=py, q=[(c + u * q[0] + nn * q[1], c + u * q[0] + nn * q[2]) for q in Q], v=[int(not s) for s in sida], nm=kort(nm), tak=(a, max(a + 1, b)), tr=tr, tp=tp))
    # pelare som skulle stå i en trappa flyttas inåt eller utåt
    TR = [LineString([(t[0], t[1]), (t[2] + (t[2] - t[0]) * .12, t[3] + (t[3] - t[1]) * .12)]) for t in H.get('trapp', [])]; TRT = STRtree(TR) if TR else None; fl = 0
    for i, b in enumerate(H['bents']):
        if TRT is None or not len(TRT.query(Point(b[0], b[1]).buffer(16), predicate='intersects')): continue
        nn = np.array([-math.sin(b[3]), math.cos(b[3])]); b = list(b)
        for j, sg in ((4, -1), (5, 1)):
            fri = lambda o: not len(TRT.query(Point(*(np.array(b[:2]) + nn * sg * o)).buffer(1.55), predicate='intersects'))
            if fri(b[j]): continue
            for d in np.arange(.4, 9, .4):
                k = next((o for o in (b[j] - d, b[j] + d) if o >= b[8] - 1.2 and fri(o)), None)
                if k is not None: b[j] = float(k); b[j + 2] = float(dem(*(np.array(b[:2]) + nn * sg * k))); fl += 1; break
        H['bents'][i] = tuple(b)
    print('högbana: spår', len(el), 'portaler', len(H['bents']), 'plattformar', len(PL), '->', len(H['st']), 'trappor', len(H.get('trapp', [])), 'flyttade pelare', fl, flush=True)


def hojd(k, L, q):
    """Rälsens höjd i punkterna q på spåret k, None om det ligger på marken."""
    if not H or k not in H['y']: return None
    s, y = H['y'][k]; return np.interp([L.project(Point(*p)) for p in q], s, y)


def flaggor(k, q, y, dem, n):
    """Ett tal per punkt för biten som börjar där."""
    import gator
    o = []
    for a, b, h in zip(q[:-1], q[1:], y):
        m = (a + b) / 2; u = b - a; u = u / (np.hypot(*u) or 1); nn = np.array([-u[1], u[0]]); f = 4 if h - float(dem(*m)) > 2.6 and not gator.brohojd(n, *m) else 0
        for sg, bit in ((-1, 1), (1, 2)):
            l = LineString([m + nn * sg * .9, m + nn * sg * GAP]); f |= 0 if any(H['ek'][i] != k for i in H['TT'].query(l, predicate='intersects')) else bit
        for st in H['st']:
            if abs(st['c'][0] - m[0]) + abs(st['c'][1] - m[1]) > 260: continue
            for sg, bit in ((-1, 1), (1, 2)):
                if st.setdefault('g', shapely.Polygon([p for p, _ in st['q']] + [p for _, p in st['q'][::-1]]).buffer(.6)).contains(Point(*(m + nn * sg * 2.6))): f &= ~bit
        o.append(f)
    return o + [0]


def ut(out, meta, R, rel, lo):
    """Portaler, plattformar och trappor i blocket R. Svarar med trapporna, som läggs bland gångbroarna."""
    if not H: return [], []
    B = [b for b in H['bents'] if R.contains(Point(b[0], b[1]))]; Y = lambda v: round((v - lo) * 50)
    if B: out.put('vb', np.array([[*rel((b[0], b[1])), Y(b[2]), round(b[3] * 1e4), round(b[4] * 100), round(b[5] * 100), Y(b[6]), Y(b[7]), round(b[8] * 100)] for b in B], np.int32).ravel())
    S = [s for s in H['st'] if R.contains(Point(*s['c']))]
    if S:
        nm = sorted({s['nm'] for s in S}); meta['sn'] = nm
        out.put('sb', np.array([[len(s['q']), Y(s['y']), *s['v'], nm.index(s['nm']), *s['tak'], *s['tr']] for s in S], np.int32).ravel()); out.put('sv', np.concatenate([np.array([[*rel(a), *rel(b)] for a, b in s['q']]) for s in S]).astype(np.int32).ravel())
    fb, fv = [], []
    for ax, az, bx, bz, ya, yb in H.get('trapp', []):
        if R.contains(Point((ax + bx) / 2, (az + bz) / 2)): q = np.array([[ax, az], [bx, bz]]); fb.append([4, 210, 2]); fv.append(np.c_[rel(q), [Y(ya - .15), Y(yb)]])
    return fb, fv


def perrongvag(L):
    """Är gångvägen en perrong, en trappa eller en gång vid en station på högbanan?"""
    if not H or not H['st']: return False
    m = L.interpolate(.5, normalized=True)
    for s in H['st']:
        if abs(s['c'][0] - m.x) + abs(s['c'][1] - m.y) < 260 and s.setdefault('g', shapely.Polygon([p for p, _ in s['q']] + [p for _, p in s['q'][::-1]]).buffer(.6)).distance(m) < 14: return True
    return False


def skugga(R):
    """Marken under spår, perronger och trappor: där får inga träd växa."""
    if not H or 'TT' not in H: return []
    return [H['TL'][i].intersection(R.buffer(30)).buffer(6.2) for i in H['TT'].query(R.buffer(20), predicate='intersects')] + [shapely.Polygon([p for p, _ in s['q']] + [p for _, p in s['q'][::-1]]).buffer(3.5) for s in H['st'] if R.buffer(200).contains(Point(*s['c']))] + [LineString([t[:2], t[2:4]]).buffer(2.6) for t in H.get('trapp', []) if R.buffer(60).contains(Point(t[0], t[1]))]


def linjer(D):
    """Tågens vägar: spårbitarna sätts ihop till långa linjer i rätt körriktning (högertrafik), med stationerna längs dem. Skriver x/bana.json."""
    import json, os
    n, dem = D.n, D.dem; key = lambda p: (round(p[0], 1), round(p[1], 1)); G = defaultdict(list); upp = H['el']; use = []
    for k, (_, t, xz) in enumerate(n.rail):
        ok = k in upp or t.get('railway') == 'subway' and t.get('tunnel') in (None, 'no') and (num(t.get('layer'), 0) or 0) >= 0
        if ok and t.get('railway') == 'subway' and t.get('service') is None and D.rL[k].length > 1: use.append(k); G[key(xz[0])].append((k, 0)); G[key(xz[-1])].append((k, 1))
    kvar = set(use); LN = []
    dr = lambda k, e: (lambda q: (q[1] - q[0]) / (np.hypot(*(q[1] - q[0])) or 1) if e == 0 else (q[-2] - q[-1]) / (np.hypot(*(q[-2] - q[-1])) or 1))(np.asarray(n.rail[k][2]))
    while kvar:
        k = max(kvar, key=lambda q: D.rL[q].length); kvar.discard(k); C = [(k, 0)]
        for bak in (0, 1):
            while True:
                k, r = C[-1] if not bak else C[0]; end = (1 if not r else 0) if not bak else (0 if not r else 1); p = key(n.rail[k][2][-1 if end else 0]); d = -dr(k, end); b = None
                for q, e in G[p]:
                    if q not in kvar: continue
                    c = float(np.dot(d, dr(q, e)))
                    if c > .92 and (b is None or c > b[0]): b = (c, q, e)
                if not b: break
                kvar.discard(b[1]); C.append((b[1], b[2])) if not bak else C.insert(0, (b[1], 1 - b[2]))
        P = []
        for k, r in C:
            q = np.asarray(D.rL[k].segmentize(12).coords); y = hojd(k, D.rL[k], q); y = dem(q[:, 0], q[:, 1]) + .1 if y is None else y; a = np.c_[q[:, 0], y, q[:, 1]]; P.append(a[::-1] if r else a)
        a = np.concatenate(P); a = a[np.r_[True, np.hypot(np.diff(a[:, 0]), np.diff(a[:, 2])) > .5]]; L = LineString(a[:, [0, 2]])
        if L.length > 1500: LN.append((a, L))
    out = []; ST = [q for q in H['st'] if os.path.exists(f"{OUT}/c/{int(q['c'][0] // CHUNK)}_{int(q['c'][1] // CHUNK)}.bin")]   # bara stationer inom kartan
    for a, L in LN:
        v = h = 0   # ligger banans andra spår till vänster eller höger?
        for t in np.linspace(.05, .95, 60):
            p = np.array(L.interpolate(t, normalized=True).coords[0]); q = np.array(L.interpolate(min(L.length, t * L.length + 2)).coords[0]) - p; q = q / (np.hypot(*q) or 1); nn = np.array([-q[1], q[0]])   # höger sida: x öster, z söder
            for sg in (-1, 1):
                if len(H['TT'].query(LineString([p + nn * sg * 1.2, p + nn * sg * GAP]), predicate='intersects')): h, v = h + (sg > 0), v + (sg < 0)
        if h > v: a = a[::-1]; L = LineString(a[:, [0, 2]])
        s = np.r_[0, np.cumsum(np.hypot(np.diff(a[:, 0]), np.diff(a[:, 2])))]; st = []
        for i, q in enumerate(ST):
            c = Point(*q['c'])
            if L.distance(c) > 7: continue
            d = L.project(c); m = q['q'][len(q['q']) // 2]; w = min((0, 1), key=lambda j: L.distance(Point(*m[j])))
            if q['v'][w] or L.distance(Point(*m[w])) > 3 or abs(np.interp(d, s, a[:, 1]) + 1.05 - q['y']) > 1.6: continue
            u = np.array(L.interpolate(min(L.length, d + 2)).coords[0]) - np.array(L.interpolate(max(0, d - 2)).coords[0]); x = q['c'] - np.array(L.interpolate(d).coords[0]); st.append((d, q['nm'] or 'Station', 1 if u[0] * x[1] - u[1] * x[0] > 0 else -1, i))
        st.sort(); st = [q for j, q in enumerate(st) if not j or q[0] - st[j - 1][0] > 120]
        if len(st) < 2: continue
        # i tunnelmynningarna fortsätter banan ner under gatan
        e = [a]
        for sida in (0, 1):
            p, q = (a[0], a[2]) if sida == 0 else (a[-1], a[-3]); g = float(dem(p[0], p[2]))
            if p[1] - g < 3: u = (p - q)[[0, 2]]; u = u / np.hypot(*u); b = np.array([[p[0] + u[0] * d, p[1] - d * .05, p[2] + u[1] * d] for d in range(15, 200, 15)]); e = [b[::-1]] + e if sida == 0 else e + [b]
        off = 0 if len(e) == 1 or e[0] is a else 195.; a = np.concatenate(e); out.append(dict(p=[round(float(v), 1) for v in a.ravel()], st=[[round(d + off, 1), nm, sg, i] for d, nm, sg, i in st]))
    stp = []
    for q in ST:
        c = (q['q'][len(q['q']) // 2][0] + q['q'][len(q['q']) // 2][1]) / 2; u = q['q'][-1][0] - q['q'][0][0];   # mitt på perrongen även när den är böjd
        u = u / np.hypot(*u); nn = np.array([-u[1], u[0]]); up = None
        if q['tr'][0] < 0:   # ingen trappa får plats: hiss på trottoaren
            for r in np.arange(4, 24, 1.):
                for sg in (1, -1):
                    for f in (0, 15, -15, 30, -30, 45, -45):
                        p = Point(*(c + nn * sg * r + u * f)); fri = not any(D.eL[i].distance(p) < n.ways[n.edges[i]['w']]['w'] / 2 + 1.6 for i in D.eT.query(p.buffer(20)) if not D.elev[i] and not n.ways[n.edges[i]['w']]['tunnel'])
                        if fri and not len(D.bT.query(p.buffer(1.7), predicate='intersects')) and up is None: up = [round(p.x, 1), round(p.y, 1)]
                if up: break
        stp.append([q['nm'] or 'Station', round(float(c[0]), 1), round(q['y'], 2), round(float(c[1]), 1), round(math.atan2(u[0], u[1]), 3), up, q['tp']])
    json.dump(dict(lines=out, stops=stp), open(f'{OUT}/x/bana.json', 'w'), separators=(',', ':')); print('linjer', len(out), [(len(o['st']), o['st'][0][1], o['st'][-1][1]) for o in out], 'utan väg upp', sum(1 for q, s in zip(ST, stp) if q['tr'][0] < 0 and not s[5]), round(os.path.getsize(f'{OUT}/x/bana.json') / 1e6, 2), 'MB')


if __name__ == '__main__':
    import build; build.init(); import hogbana; hogbana.linjer(build.D)
