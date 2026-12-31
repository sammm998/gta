"""Tar bort huden på axlarna där den är helt täckt av kläder: annars sticker den igenom tröjan när armarna hänger ner. Halsen och armarna rörs inte: där syns huden genom kragen och ärmen.
python tools/assets/trim.py [namn ...]  (utan namn: alla i data/cache/human). human.py kör trim() själv. Sedan: BARA=form node tools/assets/pack_humans.mjs [namn ...]"""
import gzip, json, glob, os, sys, numpy as np; from scipy.spatial import cKDTree
T = dict(f4=np.float32, u1=np.uint8, u2=np.uint16, u4=np.uint32, i1=np.int8)

def read(f):
    b = gzip.open(f).read(); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); return h, {k: np.frombuffer(b, T[t], c, 4 + n + q).copy() for k, (t, q, c) in h['a'].items()}

def write(f, h, a):
    o, bs, m = 0, [], {}
    for k, v in a.items():
        pad = -o % 4; bs.append(b'\0' * pad); o += pad; m[k] = [h['a'][k][0], o, len(v)]; r = v.tobytes(); bs.append(r); o += len(r)
    j = json.dumps({**h, 'a': m}).encode(); j += b' ' * (-(len(j) + 4) % 4); open(f, 'wb').write(gzip.compress(len(j).to_bytes(4, 'little') + j + b''.join(bs), 6))

def comps(q, n):
    p = np.arange(n)
    while True:
        r = p.copy(); np.minimum.at(r, q.ravel(), np.repeat(p[q].min(1), 3)); r = r[r]
        if (r == p).all(): return p
        p = r

def covered(P, N, I, R, J, W, head, joints, edge=.025, reach=.05):
    """Hörn på kroppen (R 0) som ligger under ett plagg, minst edge meter från plaggets öppna kant."""
    _, u = np.unique(np.round(P, 5), axis=0, return_inverse=True); u = u.reshape(-1); cloth = np.isin(R, (1, 2, 7, 8)); t = I[cloth[I].all(1)]; q = u[t]; c = comps(q, u.max() + 1); hid = np.zeros(len(P), bool); skin = (R == 0) & (np.where(J == head, W, 0).sum(1) < 128) & (abs(P[:, 0]) > .085) & (np.minimum(*[np.linalg.norm(P - q, axis=1) for q in joints]) < .15)
    for k, n in zip(*np.unique(c[q[:, 0]], return_counts=True)):
        if n < 500: continue
        s = c[q[:, 0]] == k; e = np.sort(np.concatenate([q[s][:, [0, 1]], q[s][:, [1, 2]], q[s][:, [2, 0]]]), 1); e, m = np.unique(e, axis=0, return_counts=True); rim = np.unique(e[m == 1])
        if not len(rim): continue
        pos = np.zeros((u.max() + 1, 3)); pos[u] = P; v = np.unique(q[s]); far = cKDTree(pos[rim]).query(pos[v])[0] > edge; ix = np.where(skin)[0]; d, g = cKDTree(pos[v]).query(P[ix]); out = ((pos[v][g] - P[ix]) * N[ix]).sum(1) > -.002; hid[ix[(d < reach) & far[g] & out]] = True
    return hid

def trim(h, a):
    P, N = a['P'].reshape(-1, 3).astype(float), a['N'].reshape(-1, 3).astype(float); N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]; I = a['I'].reshape(-1, 3); hid = covered(P, N, I, a['R'], a['J'].reshape(-1, 4), a['W'].reshape(-1, 4), h['bones'].index('head'), [a['B'].reshape(-1, 3)[h['bones'].index('upperarm_' + q)] for q in 'lr'], h.get('edge', .025)); k = hid[I].sum(1); keep = ~((k == 3) | (k == 2) & (abs(P[I].mean(1)[:, 0]) > .1) & (a['R'][I] == 0).all(1)); a['I'] = I[keep].reshape(-1).copy(); return int((~keep).sum())

if __name__ == '__main__':
    for f in ([f'data/cache/human/{n}.bin' for n in sys.argv[1:]] or sorted(glob.glob('data/cache/human/*.bin'))):  # figurer utan ansiktsrörelser (gamla) hoppas över
        h, a = read(f)
        if 'M' not in a: continue
        n = trim(h, a); print(os.path.basename(f)[:-4], 'bort', n, 'kvar', len(a['I']) // 3)
        if n and not os.environ.get('TORRT'): write(f, h, a)
