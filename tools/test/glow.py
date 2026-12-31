"""Ritar studsljuset ur tests/glow.test.ts (UT=mapp): varje rum uppifrån på 1 m höjd och ett snitt från sidan.  python tools/test/glow.py mapp hotell ut.png"""
import sys, json, numpy as np; from PIL import Image, ImageDraw
D, h, ut = sys.argv[1:4]; j = json.load(open(f'{D}/{h}.json')); a = np.fromfile(f'{D}/{h}.bin', np.uint8).reshape(j['d'], j['h'], j['w'], 4); H = j['h'] // 2; z = np.array(j['z']).reshape(-1, 16); n = np.array([j['w'], j['h'], j['d']]); print({k: j[k] for k in ('w', 'h', 'd')}, round(j['ms']), 'ms'); T = []
for i, q in enumerate(j['zones'][:24]):
    if not z[i, 3]: continue
    lo = np.round(z[i, 8:11] * n - .5).astype(int); hi = np.round(z[i, 12:15] * n + .5).astype(int); y = int((1.0 + q['y']) * z[i, 1] * n[1] + z[i, 5] * n[1]); f = lambda p: np.clip(((p[..., :3] / 255.) ** 2 * 4 * .35) ** (1 / 2.2) * 255, 0, 255).astype(np.uint8)
    top = f(a[lo[2]:hi[2], y, lo[0]:hi[0]]); v = np.repeat(a[lo[2]:hi[2], y, lo[0]:hi[0], 3:], 3, 2); m = (lo[2] + hi[2]) // 2; s = f(a[m, lo[1]:hi[1], lo[0]:hi[0]])[::-1]
    im = Image.new('RGB', (top.shape[1] * 5 * 2 + 10, max(top.shape[0] * 5 + s.shape[0] * 5 + 10, 60)), (40, 0, 60))
    for k, (p, x, yy) in enumerate(((top, 0, 0), (v, top.shape[1] * 5 + 5, 0), (s, 0, top.shape[0] * 5 + 5))): im.paste(Image.fromarray(p).resize((p.shape[1] * 5, p.shape[0] * 5), 0), (x, yy))
    ImageDraw.Draw(im).text((3, 3), f"{i} {q['x1']-q['x0']:.0f}x{q['z1']-q['z0']:.0f}x{q['h']:.0f}", fill=(0, 255, 0)); T.append(im)
W = 1900; x = y = r = 0; P = []
for t in T:
    if x + t.width > W: x = 0; y += r + 6; r = 0
    P.append((t, x, y)); x += t.width + 6; r = max(r, t.height)
o = Image.new('RGB', (W, y + r), (0, 0, 0)); [o.paste(t, (x, y)) for t, x, y in P]; o.save(ut); print(o.size)
