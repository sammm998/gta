"""Snabb förhandsbild av figurer ur data/cache/human: python tools/assets/look_human.py ut.png [zoom] namn ...   zoom: hel | halv | ansikte"""
import sys, gzip, json, numpy as np; from PIL import Image; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from ao import shade
Image.MAX_IMAGE_PIXELS = None; T = dict(f4=np.float32, u1=np.uint8, u2=np.uint16, u4=np.uint32); TI = [('5b6f8c', '2f3a4e'), ('b04a3a', '6e6353'), ('e2ddd2', '3b4150'), ('4e7a66', '8f8468'), ('d7a45a', '26282e'), ('7a5a8a', '46505f')]
def read(f): b = gzip.open(f).read(); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); return {k: np.frombuffer(b, T[t], c, 4 + n + o) for k, (t, o, c) in h['a'].items()}
lin = lambda h, k: np.array([(int(h[i:i + 2], 16) / 255) ** 2.2 * k for i in (0, 2, 4)])
out, zoom, *names = sys.argv[1:]; rows = []; W, H, sc, cy = dict(hel=(300, 640, 310, 610), halv=(420, 560, 640, 1240), ansikte=(420, 460, 1500, 2700))[zoom]
for i, n in enumerate(names):
    a = read(f'data/cache/human/{n}.bin'); P = a['P'].reshape(-1, 3).astype(float); N = a['N'].reshape(-1, 3).astype(float); U = a['U'].reshape(-1, 2).astype(float); tri = a['I'].reshape(-1, 3).astype(np.int64); C = np.asarray(Image.open(f'data/cache/human/{n}_c.png').convert('RGBA'), np.float32) / 255; M = np.asarray(Image.open(f'data/cache/human/{n}_n.png').convert('RGB'), np.float32) / 255; t = np.ones((10, 3)); a1, b1 = TI[i % len(TI)]; k = 1 if n.startswith(('cole', 'cop', 'm5', 'v')) else 0
    if not k: t[1], t[2], t[4], t[3] = lin(a1, 2.0), lin(b1, 2.2), lin(['4a2f1a', '1c120c', '8f6a3c', '2e1c10'][i % 4], 2.6), lin('d8d8d8', 1.2)
    top = P[:, 1].max(); yy = cy - (1.80 - top) * sc if zoom != 'hel' else cy; rows.append(np.concatenate([shade(P, N, U, a['R'].astype(np.int64), tri, C, M, W, H, y, sc, W / 2, yy, t) for y in (-.45, np.pi - .6 if zoom == 'hel' else .9)], 1))
n = max(1, min(len(rows), 4 if zoom == 'hel' else 2)); rows += [np.ones_like(rows[0])] * (-len(rows) % n); Image.fromarray((np.concatenate([np.concatenate(rows[i:i + n], 1) for i in range(0, len(rows), n)], 0).clip(0, 1) * 255).astype(np.uint8)).save(out)
