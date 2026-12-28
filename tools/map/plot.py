"""Ritar block uppifrån för kontroll: python plot.py x0 z0 x1 z1 px/m ut.png (blockindex)"""
import sys, gzip, json, numpy as np
from PIL import Image, ImageDraw
from config import OUT
x0, z0, x1, z1 = map(int, sys.argv[1:5]); s = float(sys.argv[5]); S = int(500 * s)
C = [(70,70,74),(96,96,100),(176,172,164),(196,180,160),(96,140,70),(200,180,150),(205,175,130),(120,150,80),(60,170,210),(230,215,170),(90,170,80),(150,150,155),(120,105,95),(50,110,150),(190,185,170),(110,160,90),(175,140,105)]
T = {'f4': np.float32, 'u1': np.uint8, 'i1': np.int8, 'u2': np.uint16, 'i2': np.int16, 'u4': np.uint32, 'i4': np.int32}
def load(cx, cz):
    b = gzip.decompress(open(f'{OUT}/c/{cx}_{cz}.bin', 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); d = b[4 + n:]
    return h, {k: np.frombuffer(d, T[t], c, o) for k, (t, o, c) in h['a'].items()}
if __name__ == '__main__':
    im = Image.new('RGB', ((x1 - x0) * S, (z1 - z0) * S)); dr = ImageDraw.Draw(im)
    for cx in range(x0, x1):
        for cz in range(z0, z1):
            try: h, a = load(cx, cz)
            except FileNotFoundError: continue
            ox, oz = (cx - x0) * S, (cz - z0) * S; f = lambda v: [(ox + p[0] / 50 * s, oz + p[1] / 50 * s) for p in v]
            v = a['pv'].reshape(-1, 2); ri = 0; vi = 0
            for m, r in zip(a['pm'], a['pr']):
                for k in range(r):
                    c = a['pc'][ri]; q = f(v[vi:vi + c]); vi += c; ri += 1
                    if k == 0: dr.polygon(q, fill=C[m])
                    else: dr.polygon(q, fill=(255, 0, 255) if False else None, outline=None)
            # hål ritas av de andra ytorna; byggnader
            if 'bb' in a:
                B = a['bb'].reshape(-1, 10); v = a['bv'].reshape(-1, 2); i = 0
                for b in B:
                    q = f(v[i:i + b[5]]); i += b[5:5 + b[4]].sum(); g = min(255, 70 + int(b[1] / 10)); dr.polygon(q, fill=(g, 60, 60) if b[0] == 5 else (g, g - 20, g - 40), outline=(20, 20, 20))
            if 'rb' in a:
                v = a['rv'].reshape(-1, 3); i = 0
                for b in a['rb'].reshape(-1, 13): dr.line(f(v[i:i + b[8]]), fill=(255, 220, 60) if not b[3] & 2 else (255, 255, 255), width=1); i += b[8]
            for k, col in (('db', (255, 120, 0)), ('fb', (255, 0, 255))):
                if k in a:
                    v = a[k[0] + 'v'].reshape(-1, 3); i = 0
                    for b in a[k].reshape(-1, 4 if k == 'db' else 3): dr.line(f(v[i:i + b[2]]), fill=col, width=3); i += b[2]
            if 'cb' in a:
                for b in a['cb'].reshape(-1, 5): dr.line(f([b[:2], b[2:4]]), fill=(255, 255, 255), width=3)
            if 'tr' in a:
                for t in a['tr'].reshape(-1, 5): x, z = f([t[1:3]])[0]; dr.ellipse((x - 2, z - 2, x + 2, z + 2), fill=(20, 110, 30))
            if 'pp' in a:
                for t in a['pp'].reshape(-1, 5): x, z = f([t[1:3]])[0]; dr.rectangle((x - 1, z - 1, x + 1, z + 1), fill={2: (255, 0, 0), 0: (255, 255, 0), 16: (60, 60, 255)}.get(int(t[0]), (0, 255, 255)))
    im.save(sys.argv[6]); print(im.size)
