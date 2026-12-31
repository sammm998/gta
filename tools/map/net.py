"""Vägnät: OSM-vägar -> graf med körfält, korsningar, höjder och trafikljus."""
import json, math, re
from collections import defaultdict
import numpy as np, duckdb
from scipy.ndimage import gaussian_filter, map_coordinates
from config import *

# ---------------------------------------------------------------- terräng
class Dem:
    """Höjd i spelkoordinater. 10 m-nät, bilinjärt - exakt samma funktion används i spelet."""
    STEP = 10.0
    def __init__(self):
        d = np.load(f'{RAW}/dem.npy') - ELEV0
        ny, nx = d.shape
        x0, z0 = ll2xz(W, N); x1, z1 = ll2xz(E, S)
        self.x0 = math.floor(x0 / CHUNK) * CHUNK + CHUNK; self.x1 = math.floor(x1 / CHUNK) * CHUNK
        self.z0 = math.floor(z0 / CHUNK) * CHUNK + CHUNK; self.z1 = math.floor(z1 / CHUNK) * CHUNK
        gx = np.arange(self.x0, self.x1 + 1, self.STEP); gz = np.arange(self.z0, self.z1 + 1, self.STEP)
        px = (gx - x0) / (x1 - x0) * nx - .5; pz = (gz - z0) / (z1 - z0) * ny - .5
        Z, X = np.meshgrid(pz, px, indexing='ij')
        g = map_coordinates(d, [Z, X], order=1, mode='nearest').astype(np.float32)
        # jämna bara ut brus där marken redan är flack (staden); berg behåller sina former
        sm = gaussian_filter(g, 2.2)
        slope = gaussian_filter(np.hypot(*np.gradient(g, self.STEP)), 3)
        k = np.clip((.10 - slope) / .06, 0, 1)
        self.g = (g * (1 - k) + sm * k).astype(np.float32); self.slope = slope
        self.nz, self.nx = self.g.shape

    def __call__(self, x, z):
        fx = np.clip((np.asarray(x) - self.x0) / self.STEP, 0, self.nx - 1.001); fz = np.clip((np.asarray(z) - self.z0) / self.STEP, 0, self.nz - 1.001)
        ix = fx.astype(int); iz = fz.astype(int); u = fx - ix; v = fz - iz; g = self.g
        return (g[iz, ix] * (1 - u) + g[iz, ix + 1] * u) * (1 - v) + (g[iz + 1, ix] * (1 - u) + g[iz + 1, ix + 1] * u) * v


# ---------------------------------------------------------------- vägtyper
# klass: id, körfältsbredd, standardfält (enkelriktad, dubbelriktad), vägren h/v, trottoar, hastighet mph
CLS = {
    'motorway': (0, 3.7, 4, 8, 3.0, 1.5, 0, 65), 'motorway_link': (1, 4.3, 1, 2, 1.6, .8, 0, 45),
    'trunk': (2, 3.65, 3, 6, 1.5, .6, 0, 55), 'trunk_link': (3, 4.2, 1, 2, 1.2, .6, 0, 40),
    'primary': (4, 3.5, 3, 6, .6, .4, 2.2, 45), 'primary_link': (5, 4.2, 1, 2, .6, .4, 1.8, 30),
    'secondary': (6, 3.45, 2, 5, .6, .4, 2.0, 45), 'secondary_link': (7, 4.2, 1, 2, .6, .4, 1.8, 30),
    'tertiary': (8, 3.45, 1, 3, .8, .4, 1.8, 35), 'tertiary_link': (9, 4.2, 1, 2, .5, .4, 1.6, 25),
    'unclassified': (10, 3.6, 1, 2, .8, .8, 1.5, 30), 'residential': (11, 3.4, 1, 2, 1.8, 1.8, 1.4, 25),
    'living_street': (11, 3.2, 1, 2, .8, .8, 1.4, 15), 'busway': (12, 3.8, 1, 2, .4, .4, 0, 30),
    'service': (13, 3.1, 1, 2, .1, .1, 0, 15), 'parking_aisle': (14, 3.3, 1, 2, 0, 0, 0, 10),
    'driveway': (15, 3.0, 1, 1, .2, .2, 0, 10), 'raceway': (16, 7.0, 2, 2, 0, 0, 0, 65), 'track': (17, 3.0, 1, 1, 0, 0, 0, 15),
}
FOOT = {'footway', 'pedestrian', 'path', 'steps', 'corridor', 'cycleway', 'platform', 'bridleway'}


def num(s, d=None):
    m = re.match(r'\s*(-?[\d.]+)', s or ''); return float(m.group(1)) if m else d


def wkt_pts(w):
    if w.startswith('LINESTRING'): body = w[w.index('(') + 1:w.rindex(')')]
    elif w.startswith('POLYGON'): body = w[w.index('((') + 2:].split(')')[0]
    else: return None
    a = np.array([[float(q) for q in p.split()[:2]] for p in body.split(',')])
    return a


class Net: pass


def load(dem):
    c = duckdb.connect()
    rows = c.execute(f"""SELECT id, map_entries(tags) t, wkt FROM '{RAW}/osm_way.parquet'
        WHERE tags['highway'] IS NOT NULL OR tags['railway'] IS NOT NULL OR tags['aeroway'] IS NOT NULL""").fetchall()
    sig = c.execute(f"""LOAD spatial; SELECT ST_X(ST_GeomFromWKB(wkb)), ST_Y(ST_GeomFromWKB(wkb)), class FROM '{RAW}/ov_infrastructure.parquet'
        WHERE class IN ('traffic_signals','stop') AND ST_GeometryType(ST_GeomFromWKB(wkb))='POINT'""").fetchall()
    n = Net(); n.ways = []; n.foot = []; n.rail = []; n.aero = []; n.names = {'': 0}
    for wid, t, wkt in rows:
        t = {e['key']: e['value'] for e in t}
        p = wkt_pts(wkt)
        if p is None or len(p) < 2: continue
        x, z = ll2xz(p[:, 0], p[:, 1]); xz = np.stack([x, z], 1)
        if xz[:, 0].max() < dem.x0 or xz[:, 0].min() > dem.x1 or xz[:, 1].max() < dem.z0 or xz[:, 1].min() > dem.z1: continue
        h = t.get('highway')
        if h is None:
            (n.rail if 'railway' in t else n.aero).append((wid, t, xz)); continue
        if h in FOOT: n.foot.append((wid, t, p, xz)); continue
        if h == 'service': h = {'parking_aisle': 'parking_aisle', 'driveway': 'driveway'}.get(t.get('service'), 'service')
        if h == 'road': h = 'unclassified'
        if h not in CLS or t.get('area') == 'yes' or t.get('access') == 'no' and h == 'track': continue
        cid, lw, d1, d2, sr, sl, sw, sp = CLS[h]
        ow = t.get('oneway') in ('yes', '1', 'true', '-1') or h in ('motorway', 'motorway_link') and t.get('oneway') != 'no' or t.get('junction') == 'roundabout'
        if t.get('oneway') == '-1': p, xz = p[::-1], xz[::-1]
        lanes = int(num(t.get('lanes'), d1 if ow else d2) or 1); lanes = max(1, min(lanes, 9))
        ctr = 0
        if not ow:
            if lanes == 1 and h not in ('driveway', 'service', 'parking_aisle', 'track'): lanes = 2
            f = int(num(t.get('lanes:forward'), 0)); b = int(num(t.get('lanes:backward'), 0))
            ctr = 1 if lanes % 2 == 1 and lanes > 2 and not (f and b and f + b == lanes) or t.get('lanes:both_ways') == '1' else 0
            if not (f and b): f = (lanes - ctr) // 2; b = max(0, lanes - ctr - f)
            if lanes == 1: f, b = 1, 1
        else: f, b = lanes, 0
        width = (lanes if lanes > 1 or ow else 1) * lw + (sr + sl if ow else sr * 2)
        if h == 'residential' and lanes <= 2: width = 10.4
        if lanes == 1 and h in ('service', 'parking_aisle', 'driveway') and not ow: width = {'service': 6.0, 'parking_aisle': 6.8, 'driveway': 3.8}[h]
        layer = int(num(t.get('layer'), 0) or 0)
        bridge = t.get('bridge') not in (None, 'no'); tunnel = t.get('tunnel') not in (None, 'no', 'building_passage')
        nm = t.get('name', '')
        n.names.setdefault(nm, len(n.names))
        sp = (num(t.get('maxspeed')) or sp) * .44704
        tl = t.get('turn:lanes') or t.get('turn:lanes:forward') or ''
        n.ways.append(dict(id=wid, h=h, cid=cid, p=p, xz=xz, ow=ow, f=f, b=b, ctr=ctr, w=width, lw=lw, sr=sr, sl=sl if ow else sr, sw=sw, sp=sp,
                           layer=layer, bridge=bridge, tunnel=tunnel or layer < 0 and not bridge, name=n.names[nm], nm=nm, ref=t.get('ref', ''), tl=tl,
                           surf=t.get('surface', '')))
    n.sig = np.array([[*ll2xz(a, b)] for a, b, k in sig if k == 'traffic_signals']); n.stop = np.array([[*ll2xz(a, b)] for a, b, k in sig if k == 'stop'])
    return n


def graph(n, dem):
    key = lambda q: (round(q[0] * 1e7), round(q[1] * 1e7))
    use = defaultdict(int)
    for w in n.ways:
        ks = [key(q) for q in w['p']]; w['k'] = ks
        for i, k in enumerate(ks): use[k] += 2 if w.get('del') else 1   # del: höga broar delas i korta bitar så att de kan välva sig
        use[ks[0]] += 1; use[ks[-1]] += 1            # ändpunkter är alltid noder
    nodes = {}; pos = []; E_ = []
    def nid(k, q):
        if k not in nodes: nodes[k] = len(pos); pos.append(q)
        return nodes[k]
    for wi, w in enumerate(n.ways):
        ks = w['k']; last = 0
        for i in range(1, len(ks)):
            if i == len(ks) - 1 or use[ks[i]] >= 2:
                a, b = nid(ks[last], w['xz'][last]), nid(ks[i], w['xz'][i])
                q = w['xz'][last:i + 1]
                L = np.hypot(*np.diff(q, axis=0).T).sum()
                if L > .05: E_.append(dict(a=a, b=b, w=wi, q=q, L=L))
                last = i
    n.pos = np.array(pos); n.edges = E_
    n.adj = defaultdict(list)
    for i, e in enumerate(E_): n.adj[e['a']].append((i, 0)); n.adj[e['b']].append((i, 1))
    # ---- noder på terrängen
    n.y = dem(n.pos[:, 0], n.pos[:, 1]).astype(float)
    return n


def elevate(n, dem):
    """Broar: noder får höjd så att de går fritt över vägarna under, med max ~6 % lutning på ramper."""
    from shapely import STRtree, LineString
    W_ = n.ways
    up = [i for i, e in enumerate(n.edges) if (W_[e['w']]['bridge'] or W_[e['w']]['layer'] > 0) and not W_[e['w']]['tunnel']]
    lines = [LineString(e['q']) for e in n.edges]
    main = [i for i, e in enumerate(n.edges) if W_[e['w']]['cid'] <= 13 and not W_[e['w']]['tunnel']]
    railL = [LineString(x) for _, t, x in n.rail if t.get('railway') in ('rail', 'light_rail') and t.get('tunnel') is None and t.get('bridge') is None]
    tr = STRtree([lines[i] for i in main] + railL)
    # noder mitt på en bro ligger i luften: rak linje mellan brofästena, inte markens höjd (annars dyker långa broar ner i dalen)
    y = n.y; air = [k for k in range(len(y)) if n.adj[k] and len(n.adj[k]) > 1 and all(W_[n.edges[i]['w']]['bridge'] for i, _ in n.adj[k])]
    nb = {k: [(n.edges[i]['b'] if d == 0 else n.edges[i]['a'], 1 / max(1., n.edges[i]['L'])) for i, d in n.adj[k]] for k in air}; g0 = y.copy()
    for _ in range(400):
        m = 0.
        for k in air:
            v = max(g0[k], sum(y[o] * w for o, w in nb[k]) / sum(w for _, w in nb[k])); m = max(m, abs(v - y[k])); y[k] = v
        if m < .01: break
    for k in air:
        if y[k] - g0[k] < 9: y[k] = g0[k]        # vanliga broar över vägar lyfts av fri höjd här nedanför
    n.air = [k for k in air if y[k] > g0[k]]
    if getattr(n, 'bro', None): n.bro(n)
    ground = n.y.copy()
    for k, v in getattr(n, 'niva', {}).items(): y[k] = max(y[k], v)
    need = {}
    base = [None] * len(n.edges)
    for it in range(3):
        for i in up:
            e = n.edges[i]; w = W_[e['w']]; l = lines[i]
            for jx in tr.query(l, predicate='intersects'):
                if jx < len(main):
                    j = main[jx]; f = n.edges[j]; v = W_[f['w']]
                    if j == i or {e['a'], e['b']} & {f['a'], f['b']} or v['layer'] >= w['layer'] and v['bridge']: continue
                    p = l.intersection(lines[j]); p = p.centroid
                    s = lines[j].project(p) / f['L']; yo = y[f['a']] * (1 - s) + y[f['b']] * s
                    if not v['bridge'] and v['layer'] <= 0: yo = float(dem(p.x, p.y)); 
                    gap = 6.1 if STAD == 'vegas' or w['cid'] < 4 else 5.4
                else:
                    if STAD != 'vegas' and w['cid'] >= 4: continue   # stadsgator går plant över spår som ligger i dike
                    p = l.intersection(railL[jx - len(main)]).centroid; yo = float(dem(p.x, p.y)); gap = 8.2
                s = l.project(p) / e['L']; cur = y[e['a']] * (1 - s) + y[e['b']] * s
                d = yo + gap - cur
                if d > .05:
                    y[e['a']] += d; y[e['b']] += d
        # sprid ut lyft längs anslutande vägar med maxlutning
        import heapq
        lift = y - ground; hq = [(-v, k) for k, v in enumerate(lift) if v > .3]; heapq.heapify(hq)
        while hq:
            v, k = heapq.heappop(hq); v = -v
            if v < y[k] - ground[k] - 1e-6: continue
            for ei, _ in n.adj[k]:
                e = n.edges[ei]; o = e['b'] if e['a'] == k else e['a']
                g = .055 if W_[e['w']]['cid'] <= 9 else .08
                lo = y[k] - g * e['L']
                if lo > y[o] + .01: y[o] = lo; heapq.heappush(hq, (-(y[o] - ground[o]), o))
    n.ground = ground
    # låga broar över diken och kulvertar: körbanan ligger på marken, så de byggs som vanlig väg (annars växer buskar upp genom vägen)
    for i in up:
        e = n.edges[i]
        if y[e['a']] - ground[e['a']] > .25 or y[e['b']] - ground[e['b']] > .25: continue
        l = lines[i]; k = max(2, int(e['L'] / 5)); s = np.arange(k + 1) / k; p = np.array([l.interpolate(t, normalized=True).coords[0] for t in s]); gap = y[e['a']] * (1 - s) + y[e['b']] * s - dem(p[:, 0], p[:, 1])
        if gap.max() < 1.6: e['low'] = True
    return n


def clusters(n):
    """Slår ihop de 2-4 noderna i en stor korsning till ett kluster och hittar trafikljus."""
    W_ = n.ways; N_ = len(n.pos); par = list(range(N_))
    def fd(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    real = lambda c: c <= 11
    deg = np.zeros(N_, int); big = np.zeros(N_, int)
    for e in n.edges:
        c = W_[e['w']]['cid']
        if c <= 13:
            deg[e['a']] += 1; deg[e['b']] += 1
            if c <= 9: big[e['a']] += 1; big[e['b']] += 1
    n.deg = deg
    for i, e in enumerate(n.edges):
        w = W_[e['w']]
        if w['cid'] in (0, 1) or w['cid'] > 11 or w['bridge']: continue
        if e['L'] < 42 and deg[e['a']] >= 3 and deg[e['b']] >= 3 and big[e['a']] >= 3 and big[e['b']] >= 3 and w['ow'] or e['L'] < 9 and deg[e['a']] >= 3 and deg[e['b']] >= 3:
            par[fd(e['a'])] = fd(e['b'])
    n.cl = np.array([fd(i) for i in range(N_)])
    from scipy.spatial import cKDTree
    n.signal = np.zeros(N_, bool); n.stopn = np.zeros(N_, bool)
    J = np.where(deg >= 3)[0]; tr = cKDTree(n.pos[J])
    bigJ = np.where((deg >= 3) & (big >= 2))[0]; trb = cKDTree(n.pos[bigJ])
    for s in n.sig:
        d, k = trb.query(s)
        if d < 42: n.signal[bigJ[k]] = True
    for s in n.stop:
        d, k = tr.query(s)
        if d < 25: n.stopn[J[k]] = True
    cs = set(n.cl[n.signal]); n.csig = cs
    n.signal = np.isin(n.cl, list(cs))
    return n


def heading(q, end):
    """Riktning UT från noden längs vägen."""
    p = q if end == 0 else q[::-1]
    d = np.zeros(2); acc = 0
    for i in range(1, len(p)):
        d = p[i] - p[0]
        if np.hypot(*d) > 12: break
    return math.atan2(d[1], d[0])


def trims(n):
    """Hur långt från noden varje väg slutar (korsningsytan)."""
    W_ = n.ways
    for e in n.edges: e['t'] = [0., 0.]; e['ctl'] = [0, 0]; e['inside'] = False
    for i, e in enumerate(n.edges):
        w = W_[e['w']]
        if n.cl[e['a']] == n.cl[e['b']] and n.deg[e['a']] >= 3 and n.deg[e['b']] >= 3 and e['L'] < 60: e['inside'] = True
    for k, L in n.adj.items():
        arms = [(ei, en, W_[n.edges[ei]['w']]) for ei, en in L]
        arms = [a for a in arms if a[2]['cid'] <= 13]
        if len(arms) < 3: continue
        hd = [heading(n.edges[ei]['q'], en) for ei, en, _ in arms]
        for i, (ei, en, w) in enumerate(arms):
            t = 0
            for j, (_, _, v) in enumerate(arms):
                if i == j: continue
                th = abs((hd[i] - hd[j] + math.pi) % (2 * math.pi) - math.pi)
                if th > 2.75 or th < .28: 
                    if th < .28: t = max(t, min(18, (w['w'] + v['w']) / 2 / max(.12, th) * .7))
                    continue
                t = max(t, (v['w'] / 2 + w['w'] / 2 * math.cos(th)) / math.sin(th))
            minor_only = all(v['cid'] >= 13 for j, (_, _, v) in enumerate(arms) if j != i and not (abs(abs((hd[i] - hd[j] + math.pi) % (2 * math.pi) - math.pi) - math.pi) < .4))
            if minor_only and w['cid'] < 13: t = 0         # infarter bryter inte huvudvägens linjer
            e = n.edges[ei]; e['t'][en] = min(max(t, 0), e['L'] * .48, 34)
            # styrning: 1 = signal, 2 = stopp, 3 = väjning
            into = en == 1 or not w['ow']
            if into and not e['inside'] and w['cid'] > 1:
                if n.signal[k] and w['cid'] <= 13: e['ctl'][en] = 1 if t > 0 else 0
                elif t > 0:
                    mc = min(v['cid'] for _, _, v in arms)
                    if w['cid'] > mc + 1 or w['cid'] >= 10 and mc <= 9: e['ctl'][en] = 2
                    elif n.stopn[k]: e['ctl'][en] = 2
    # signalfas: gruppera infarter i ett kluster efter riktning
    n.phase = {}
    byc = defaultdict(list)
    for i, e in enumerate(n.edges):
        for en in (0, 1):
            if e['ctl'][en] == 1: byc[n.cl[e['a'] if en == 0 else e['b']]].append((i, en, heading(e['q'], en) % math.pi, W_[e['w']]['cid'], W_[e['w']]['w']))
    for c, L in byc.items():
        ref = max(L, key=lambda a: a[4])[2]
        for i, en, h, _, _ in L:
            d = abs((h - ref + math.pi / 2) % math.pi - math.pi / 2)
            n.phase[(i, en)] = 0 if d < math.pi / 4 else 1
    return n


def all_net(dem, efter=None):
    n = load(dem)
    if efter: efter(n, dem)          # storstäderna: bredder mätta mellan husen, höga broar delas upp
    graph(n, dem)
    if STAD != 'vegas': import gator; gator.dika(n, dem)
    elevate(n, dem); clusters(n); trims(n)
    return n


if __name__ == '__main__':
    import time
    t = time.time(); dem = Dem(); print('dem', dem.g.shape, dem.x0, dem.x1, dem.z0, dem.z1, round(time.time() - t, 1))
    n = load(dem); print('vägar', len(n.ways), 'gång', len(n.foot), 'räls', len(n.rail), 'flyg', len(n.aero), 'signaler', len(n.sig), round(time.time() - t, 1))
    graph(n, dem); print('noder', len(n.pos), 'kanter', len(n.edges), round(time.time() - t, 1))
    elevate(n, dem); l = n.y - n.ground; print('upphöjda noder', (l > .5).sum(), 'max', l.max(), round(time.time() - t, 1))
    clusters(n); print('signalkorsningar', len(n.csig), round(time.time() - t, 1))
    trims(n); print('klar', round(time.time() - t, 1), 'km väg', sum(e['L'] for e in n.edges) / 1000)
