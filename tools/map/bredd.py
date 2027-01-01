"""Hur breda är trottoarerna på riktigt? Mäter från varje gångväg till husvägg, trottoarkant, vatten och gräs på båda sidor och skriver bredden i gångnätet (<stad>/walk/*.bin).

  STAD=nyc python bredd.py            # efter walk.py. Fjärde talet i varje kant blir vänster + 4096 * höger (1/50 m)
"""
import glob, gzip, json, os, struct, time
import numpy as np, shapely
from shapely import STRtree
import build, gator, stadshus
from config import *
GRÖNT = {'garden', 'grass', 'flowerbed', 'park', 'dog_park', 'pitch', 'playground', 'cemetery', 'meadow', 'tee', 'fairway', 'green', 'bunker', 'recreation_ground', 'track', 'greenfield', 'construction'}
MAXB, VAGG, KANT = 5.5, .55, .75      # längsta bredd åt ett håll, avstånd till vägg och till kantsten (där står lyktor och brevlådor)
def main():
    t0 = time.time(); build.init(); D = build.D; n = D.n; files = sorted(glob.glob(f'{OUT}/walk/*.bin')); print('data', round(time.time() - t0), 's', flush=True)
    hus = np.array([b[10] for b in D.bl], object); gata = [shapely.buffer(D.eL[i], n.ways[e['w']]['w'] / 2, cap_style='flat') for i, e in enumerate(n.edges) if n.ways[e['w']]['cid'] <= 11 and not n.ways[e['w']]['tunnel'] and not D.elev[i]]
    G = [(h, VAGG) for h in hus] + [(h, KANT) for h in gata] + [(x[-1], .8) for x in D.wa] + [(x[-1], .3) for x in D.lu if x[1] in GRÖNT]; print('hinder', len(G), round(time.time() - t0), 's', flush=True)
    # kanterna i korta bitar: en strand med hundratusen hörn går annars inte att mäta mot
    bit, marg = [], []
    for g, m in G:
        for r in shapely.get_parts(shapely.boundary(g)):
            c = shapely.get_coordinates(r)
            for a in range(0, len(c) - 1, 24): bit.append(c[a:a + 25]); marg.append(m)
    n_ = np.array([len(c) for c in bit]); bit = shapely.linestrings(np.concatenate(bit), indices=np.repeat(np.arange(len(bit)), n_)); marg = np.array(marg); T = STRtree(bit); print('kanter', len(bit), round(time.time() - t0), 's', flush=True)
    F = []; MM, RR = [], []
    for f in files:
        raw = gzip.decompress(open(f, 'rb').read()); q = struct.unpack('<I', raw[:4])[0]; H = json.loads(raw[4:4 + q]); body = bytearray(raw[4 + q:]); X, Z = (float(v) * 1000 for v in os.path.basename(f)[:-4].split('_'))
        get = lambda k: np.frombuffer(body, '<i4', H['a'][k][2], H['a'][k][1]); assert H['a']['p'][0] == 'i4' and H['a']['e'][0] == 'i4', H['a']
        P = get('p').reshape(-1, 3) / 20 + [X, Z, 0]; e = get('e').reshape(-1, 5).copy(); assert e[:, 3].max() < 4096, 'redan mätt: hämta filerna ur git eller kör walk.py först'; A, B = P[e[:, 0]][:, :2], P[e[:, 1]][:, :2]; d = B - A; L = np.maximum(np.hypot(*d.T), 1e-6); d /= L[:, None]; r = np.c_[-d[:, 1], d[:, 0]]; js = np.where((e[:, 2] == 0) & (L > 1.5))[0]
        F.append((f, raw[:4 + q], body, H, e, js, L)); MM.append(np.stack([A[js] * (1 - t) + B[js] * t for t in (.12, .5, .88)], 1).reshape(-1, 2)); RR.append(np.repeat(r[js], 3, axis=0))
    M, rr = np.concatenate(MM), np.concatenate(RR); pt = shapely.points(M); print('mätpunkter', len(M), round(time.time() - t0), 's', flush=True)
    bad = np.zeros(len(M), bool); gp = np.array([g for g, _ in G], object); shapely.prepare(gp); bad[STRtree(pt).query(gp, predicate='contains')[1]] = True; print('mitt i något', int(bad.sum()), round(time.time() - t0), 's', flush=True)
    fri = np.full((2, len(M)), MAXB)
    for s, sg in enumerate((-1, 1)):
        ray = shapely.linestrings(np.stack([M, M + rr * sg * (MAXB + .8)], 1)); i, g = T.query(ray, predicate='intersects'); np.minimum.at(fri[s], i, np.maximum(shapely.distance(pt[i], shapely.intersection(ray[i], bit[g])) - marg[g], 0))
    # utåt från gatan: inte längre än till trottoarens ritade kant (i New Yorks inre delar går den ända in till husväggen). Gångvägar i parker behåller sin bredd, torgen mäts
    torg = np.zeros(len(M), bool); tp = np.array([x[-1] for x in D.lu if x[1] in ('pedestrian', 'plaza')], object)
    if len(tp): shapely.prepare(tp); torg[STRtree(pt).query(tp, predicate='contains')[1]] = True
    vid = [i for i, e in enumerate(n.edges) if 2 <= n.ways[e['w']]['cid'] <= 11 and not n.ways[e['w']]['tunnel'] and not D.elev[i]]; eL = np.array([D.eL[i] for i in vid], object); halv = np.array([n.ways[n.edges[i]['w']]['w'] / 2 for i in vid])
    def innerstad(i):
        q = D.eL[i].interpolate(.5, normalized=True); return gator.NYC and (n.ways[n.edges[i]['w']]['cid'] in gator.AVENY or gator.omrade(q.x // 500 * 500 + 250, q.y // 500 * 500 + 250) in stadshus.GAMMAL)
    ut_ = np.array([gator.TROTT + (6 if innerstad(i) else 0) for i in vid]); pi, gi = STRtree(eL).query(pt, predicate='dwithin', distance=30); dc = shapely.distance(pt[pi], eL[gi]); o = np.argsort(dc - halv[gi])[::-1]; near = np.full(len(M), -1); near[pi[o]] = gi[o]; har = near >= 0; k = near[har]
    dist = shapely.distance(pt[har], eL[k]); lim = halv[k] + ut_[k] - dist - .3; nb = shapely.get_coordinates(shapely.line_interpolate_point(eL[k], shapely.line_locate_point(eL[k], pt[har]))); bort = ((M[har] - nb) * rr[har]).sum(1) >= 0   # höger sida pekar bort från gatan
    HW = np.concatenate([np.repeat((e[js, 3] & 4095) / 50, 3) for _, _, _, _, e, js, _ in F]); L1 = np.full((2, len(M)), np.inf); L1[:, ~har] = HW[~har]; idx = np.where(har)[0]; L1[np.where(bort, 1, 0), idx] = np.maximum(lim, HW[har]); park = lim < -.2; L1[:, idx[park]] = HW[idx[park]]; L1[:, torg] = np.inf; fri = np.minimum(fri, L1)
    print('på torg', int(torg.sum()), 'i park', int((~har).sum() + park.sum()), flush=True)
    fri[:, bad] = -1; fri = fri.reshape(2, -1, 3).min(2); nya = []; tot = 0; stat = []; o0 = 0
    for f, head, body, H, e, js, L in F:
        hw = (e[:, 3] & 4095) / 50; ut = np.stack([hw, hw], 1); v = fri[:, o0:o0 + len(js)].T; o0 += len(js); w = hw[js][:, None]; ut[js] = np.where(v < 0, w, np.maximum(v, np.minimum(w, .35)))
        e[:, 3] = np.round(ut[:, 0] * 50).astype(int) + 4096 * np.round(ut[:, 1] * 50).astype(int); stat.append(np.c_[ut[js], L[js]]); o = H['a']['e'][1]; body[o:o + e.size * 4] = e.astype('<i4').tobytes(); nya.append((f, gzip.compress(head + bytes(body), 9, mtime=0)))
    for f, b in nya: open(f, 'wb').write(b); tot += len(b)
    S = np.concatenate(stat); w = S[:, 0] + S[:, 1]; print('kanter', len(S), 'bredd medel', round(float(np.average(w, weights=S[:, 2])), 2), 'kvartiler', np.round(np.quantile(w, [.1, .25, .5, .75, .9]), 1), round(tot / 1e6, 1), 'MB', round(time.time() - t0), 's')
if __name__ == '__main__': main()
