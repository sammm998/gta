"""Kontrollbild: satellit + hotellkonturer. python satview.py ut.png x0 z0 x1 z1 [x0 z0 x1 z1 ...]"""
import sys, json; from PIL import Image, ImageDraw; from config import RAW, W, S, E, N, ll2xz, OUT
im = Image.open(f'{RAW}/sat.png').convert('RGB'); X0, Z0 = ll2xz(N, W) if False else ll2xz(W, N); X1, Z1 = ll2xz(E, S); fx = lambda x: (x - X0) / (X1 - X0) * im.size[0]; fz = lambda z: (z - Z0) / (Z1 - Z0) * im.size[1]
d = json.load(open(f'{OUT}/hotels.json')); a = list(map(float, sys.argv[2:])); o = []
for q in range(0, len(a), 4):
    x0, z0, x1, z1 = a[q:q + 4]; f = 860 / max(x1 - x0, z1 - z0); c = im.transform((int((x1 - x0) * f), int((z1 - z0) * f)), Image.EXTENT, (fx(x0), fz(z0), fx(x1), fz(z1)), Image.BICUBIC); g = ImageDraw.Draw(c); P = lambda p: [((v[0] - x0) * f, (v[1] - z0) * f) for v in p]
    for h in d['hotels']:
        for p in h['pod']: g.polygon(P(p), outline=(255, 255, 0))
        for t in h['tow']: g.polygon(P(t['p']), outline=(255, 60, 60))
        g.text(P([h['door']])[0], h['id'], fill=(0, 255, 0))
    for x in range(int(x0 // 100) * 100, int(x1), 100): g.text(((x - x0) * f, 0), str(x), fill=(0, 255, 255))
    for z in range(int(z0 // 100) * 100, int(z1), 100): g.text((0, (z - z0) * f), str(z), fill=(0, 255, 255))
    o.append(c)
S_ = Image.new('RGB', (1740, 870 * ((len(o) + 1) // 2)));
for i, c in enumerate(o): S_.paste(c, (870 * (i % 2), 870 * (i // 2)))
S_.save(sys.argv[1])
