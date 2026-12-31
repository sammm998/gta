"""Skulpterar egna statyer med avståndsfunktioner (SDF) och marching cubes: lejon, sfinx och frihetsgudinna.
Kör: python tools/assets/sculpt.py [namn ...]  ->  public/models/{namn}.glb med noderna L0, L1, L2."""
import sys, numpy as np, trimesh, fast_simplification as fs; from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter, map_coordinates
V = np.array
class S:
    """Rutnät med en ackumulerad SDF och färg per punkt."""
    def __init__(s, lo, hi, d): s.lo = V(lo, float); s.d = d; s.n = np.ceil((V(hi) - s.lo) / d).astype(int); g = np.meshgrid(*[s.lo[i] + np.arange(s.n[i]) * d for i in range(3)], indexing='ij'); s.p = np.stack(g, -1).astype(np.float32); s.f = np.full(s.n, 9., np.float32); s.c = np.zeros((*s.n, 4), np.float32)
    def add(s, f, col, k=.2):
        h = np.clip(.5 + .5 * (s.f - f) / k, 0, 1); s.f = s.f * (1 - h) + f * h - k * h * (1 - h); s.c = s.c * (1 - h[..., None]) + V(col, np.float32) * h[..., None]; return s
    def sub(s, f, k=.1): h = np.clip(.5 - .5 * (s.f + f) / k, 0, 1); s.f = s.f * (1 - h) - f * h + k * h * (1 - h); return s
    def ell(s, c, r, rot=None):
        q = s.p - V(c, np.float32)
        if rot is not None: q = q @ rot.astype(np.float32)
        r = V(r, np.float32); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    def cap(s, a, b, r0, r1=None): a, b = V(a, np.float32), V(b, np.float32); r1 = r0 if r1 is None else r1; ab = b - a; t = np.clip(((s.p - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(s.p - a - t[..., None] * ab, axis=-1) - (r0 + (r1 - r0) * t)
    def box(s, c, h, r=.05, rot=None):
        q = s.p - V(c, np.float32)
        if rot is not None: q = q @ rot.astype(np.float32)
        q = np.abs(q) - V(h, np.float32) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
    def mesh(s): v, f, n, _ = marching_cubes(s.f, 0); c = np.stack([map_coordinates(s.c[..., i], v.T, order=1) for i in range(4)], -1); return v * s.d + s.lo, f[:, ::-1], c
def R(ax, a): c, q = np.cos(a), np.sin(a); return V({'x': [[1, 0, 0], [0, c, -q], [0, q, c]], 'y': [[c, 0, q], [0, 1, 0], [-q, 0, c]], 'z': [[c, -q, 0], [q, c, 0], [0, 0, 1]]}[ax])
def lin(h): c = V([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return [*np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1.]
def lion():  # sittande lejon, 10 m högt, tittar mot +z
    s = S([-3.1, -.2, -4.6], [3.1, 10.3, 4.4], .062); g = lin('c79a45'); x, y, z = [s.p[..., i] for i in range(3)]
    s.add(s.ell([0, 2.6, -1.9], [2.05, 2.6, 2.3]), g, .1); s.add(s.cap([0, 3, -1.4], [0, 6.1, 1.1], 1.75, 1.6), g, .8); s.add(s.ell([0, 4.8, 1.2], [1.5, 1.9, 1.35]), g, .6)
    for q in (-1, 1):
        s.add(s.ell([q * 1.45, 1.9, -1.3], [.95, 1.9, 1.95], R('x', .25)), g, .35); s.add(s.cap([q * 1.5, .5, -1.6], [q * 1.45, .45, 1.1], .55, .5), g, .3); s.add(s.ell([q * 1.45, .42, 1.35], [.62, .46, .85]), g, .15)
        s.add(s.cap([q * 1.05, 5, 1.5], [q * 1.0, 2.6, 2.0], .82, .62), g, .4); s.add(s.cap([q * 1.0, 2.6, 2.0], [q * 1.0, .6, 2.15], .60, .5), g, .2); s.add(s.ell([q * 1.0, .45, 2.65], [.68, .5, .98]), g, .2)
        for t in (-.36, -.12, .12, .36): s.add(s.ell([q * 1.0 + t, .38, 3.42], [.15, .3, .34]), g, .08); s.add(s.ell([q * 1.45 + t * .9, .34, 2.05], [.14, .26, .3]), g, .08)
    s.add(s.cap([.4, .7, -3.9], [2.2, .4, -2.6], .28, .24), g, .3); s.add(s.cap([2.2, .4, -2.6], [2.65, .4, -.6], .24, .2), g, .1); s.add(s.ell([2.68, .45, -.1], [.36, .36, .65]), g, .1)
    # man: lager av lockar runt huvudet och bröstet
    m = np.minimum(s.ell([0, 7.35, .85], [1.95, 2.15, 1.45]), s.ell([0, 5.6, 1.35], [1.65, 1.9, 1.5])); a = np.arctan2(x, y - 7.2); rad = np.hypot(x, y - 7.2); m += .10 * np.sin(a * 22 + np.sin(rad * 5) * 1.6) * np.clip(rad - .8, 0, 1) + .06 * np.sin(y * 9 + np.sin(x * 6) * 1.4); s.add(m, g, .18)
    H = [0, 7.6, 2.15]; s.add(s.ell(H, [1.02, 1.12, 1.05]), g, .22); s.add(s.ell([0, 7.95, 2.65], [.62, .5, .6]), g, .25); s.add(s.ell([0, 7.22, 3.05], [.56, .46, .62]), g, .16); s.add(s.cap([0, 8.05, 2.95], [0, 7.45, 3.5], .26, .27), g, .12); s.add(s.ell([0, 6.86, 2.85], [.42, .3, .5]), g, .12); s.add(s.ell([0, 7.5, 3.66], [.24, .15, .12]), lin('6b4a1e'), .05)
    for q in (-1, 1):
        s.add(s.ell([q * .25, 7.16, 3.42], [.28, .24, .24]), g, .08); s.add(s.cap([q * .22, 8.12, 3.0], [q * .72, 8.2, 2.7], .16, .12), g, .1); s.sub(s.ell([q * .47, 7.88, 3.06], [.2, .13, .14]), .05); s.add(s.ell([q * .46, 7.87, 2.98], [.15, .12, .12]), lin('4a3212'), .02); s.add(s.ell([q * 1.12, 8.75, 1.75], [.38, .42, .2]), g, .1); s.sub(s.ell([q * 1.12, 8.74, 1.98], [.22, .26, .14]), .06)
    s.sub(s.cap([-.42, 6.98, 3.3], [.42, 6.98, 3.3], .035), .05); return s, (.32, .9)
def liberty():  # frihetsgudinnan, 27 m till facklans topp, tittar mot +z
    s = S([-4.6, -.2, -3.6], [4.6, 27.6, 3.8], .1); g = lin('6fa893'); x, y, z = [s.p[..., i] for i in range(3)]
    t = np.clip(y / 15, 0, 1); a = np.arctan2(z, x); w = 3.3 - 1.35 * t ** .8 + .35 * np.exp(-((y - 13.5) / 2) ** 2); fold = .17 * np.sin(a * 11 + y * .22) * (1 - t * .5) + .09 * np.sin(a * 23 + y * .5 + 1); body = np.maximum(np.hypot(x * 1.0, z * 1.12) - w - fold, np.maximum(y - 15.4, -y)) * .8; s.add(body, g, .1)
    s.add(s.ell([0, 15.2, 0], [2.15, 2.6, 1.6]) + .05 * np.sin((x + y) * 5), g, .8); s.add(s.cap([-2.2, 15.5, .6], [2.0, 9.6, 1.6], .55, .8) + .06 * np.sin((x - y) * 6), g, .5); s.add(s.cap([0, 17, 0], [0, 18.6, .15], .68, .62), g, .3)
    s.add(s.ell([0, 19.35, .25], [.92, 1.2, 1.0]), g, .15); s.add(s.ell([0, 19.7, -.35], [1.12, 1.1, 1.0]) + .05 * np.sin(y * 9) * np.sin(a * 9), g, .15); s.add(s.cap([0, 19.55, 1.2], [0, 19.1, 1.42], .12, .16), g, .1); s.add(s.ell([0, 18.72, 1.08], [.3, .1, .16]), g, .06); s.add(s.ell([0, 18.4, .98], [.3, .2, .25]), g, .1)
    for q in (-1, 1): s.sub(s.ell([q * .36, 19.42, 1.16], [.2, .11, .12]), .06)
    s.add(np.maximum(np.abs(y - 20.45 - .1 * z) - .22, np.abs(np.hypot(x, z + .1) - 1.12) - .12), g, .08)
    for i in range(7): b = np.pi * (i + .5) / 7; d = V([np.cos(b), .78 * np.sin(b) + .28, .18]); d /= np.linalg.norm(d); o = V([0, 20.45, .05]); s.add(s.cap(o + d * .9, o + d * 2.9, .16, .05), g, .05)
    s.add(s.cap([1.9, 16.6, 0], [2.7, 19.6, .3], .85, .56), g, .4); s.add(s.cap([2.7, 19.6, .3], [2.95, 23.2, .5], .52, .34), g, .2); s.add(s.ell([2.98, 23.5, .55], [.42, .45, .42]), g, .1); s.add(s.cap([2.98, 23, .55], [3.02, 24.9, .55], .2, .3), g, .1); s.add(np.maximum(np.abs(y - 25) - .16, np.hypot(x - 3.02, z - .55) - .8), g, .06); s.add(s.ell([3.02, 26.1, .55], [.48, 1.15, .48]) + .07 * np.sin(y * 6 + a * 3), [*lin('f2b63a')[:3], 2.], .05)
    s.add(s.cap([-1.9, 16.4, .1], [-2.5, 13.6, .7], .78, .55), g, .4); s.add(s.cap([-2.5, 13.6, .7], [-1.6, 13.3, 2.0], .5, .36), g, .2); s.add(s.box([-1.9, 14.2, 2.05], [.95, 1.5, .2], .05, R('z', .25)), g, .05); return s, (.62, .25)
def sphinx():  # Luxors sfinx: 33 m hög, tittar mot +z, rygg och tassar längs z
    s = S([-15, -.3, -36], [15, 34.5, 34], .24); g = lin('c9a26a'); B, Y = lin('2c5f9e'), lin('dcae4a'); x, y, z = [s.p[..., i] for i in range(3)]
    s.add(s.ell([0, 8.5, -16], [9.5, 9.2, 17]), g, .1); s.add(s.cap([0, 9.5, -22], [0, 12, 4], 8.4, 8.2), g, 2); s.add(s.ell([0, 12, 5], [8.6, 9, 6.5]), g, 2)
    for q in (-1, 1): s.add(s.box([q * 6.8, 3.1, 17], [2.7, 3.1, 15], 1.6), g, 1.2); s.add(s.ell([q * 6.8, 2.9, 31], [3.2, 2.9, 2.8]), g, .8); s.add(s.ell([q * 8.4, 5.5, -22], [4.2, 6, 9]), g, 1.5); [s.sub(s.cap([q * 6.8 + t, .2, 34], [q * 6.8 + t, 4.6, 31.5], .22), .3) for t in (-1.5, 0, 1.5)]
    st = np.where(np.sin(y * 2.4) > 0, 1, 0)[..., None] * V(B) + np.where(np.sin(y * 2.4) > 0, 0, 1)[..., None] * V(Y)  # randig nemes
    nem = np.maximum(s.ell([0, 25.6, 3.6], [6.6, 7.6, 5.6]), 14.5 - y); lap = np.minimum(s.box([-4.6, 17.2, 7.2], [1.7, 5, 1.1], .5), s.box([4.6, 17.2, 7.2], [1.7, 5, 1.1], .5)); wing = np.maximum(s.ell([0, 20.5, 3.6], [8.6, 9.5, 2.6]), 15 - y); k = np.minimum(np.minimum(nem, wing), lap)
    h = np.clip(.5 + .5 * (s.f - k) / .3, 0, 1); s.f = s.f * (1 - h) + k * h - .3 * h * (1 - h); s.c = s.c * (1 - h[..., None]) + st.astype(np.float32) * h[..., None]
    f = lin('d3a873'); s.add(s.ell([0, 25, 7.0], [4.3, 5.7, 4.2]), f, .3); s.add(s.cap([0, 26.6, 10.9], [0, 24.6, 11.9], .55, .85), f, .5); s.add(s.ell([0, 22.35, 10.7], [1.5, .42, .6]), lin('a8664a'), .25); s.add(s.ell([0, 20.8, 10], [1.5, 1.1, 1.1]), f, .5); s.add(s.cap([0, 20, 10.4], [0, 16.4, 11.2], .75, 1.0), B, .15)
    for q in (-1, 1): s.sub(s.ell([q * 1.75, 26.3, 10.9], [1.1, .6, .7]), .3); s.add(s.ell([q * 1.75, 26.3, 10.15], [.95, .5, .55]), lin('f2ece0'), .05); s.add(s.ell([q * 1.75, 26.3, 10.6], [.4, .42, .25]), lin('1d1a18'), .03); s.add(s.cap([q * .8, 27.6, 10.9], [q * 3.1, 27.6, 9.7], .24, .16), lin('1f3560'), .1); s.add(s.ell([q * 4.4, 25.4, 6.9], [.5, 1.5, 1.0]), f, .2)
    s.add(np.maximum(np.abs(y - 29.4 + .25 * (z - 8)) - .5, s.ell([0, 26.2, 5.2], [6.1, 7.6, 6.2])), Y, .1); s.add(s.cap([0, 29.5, 10.1], [0, 32, 10.9], .5, .6), Y, .2); s.add(s.ell([0, 15.6, 8.9], [6.2, 3.2, 2.2]) + .15 * np.sin(np.hypot(x, y - 21) * 5), Y, .3); return s, (.72, .12)
def export(n, s, mat, nivaer=(26000, 6000, 1200)):  # s kan vara flera delar: [(rutnät, andel av trianglarna), ...]
    sc = trimesh.Scene(); L_ = [(q, k, *q.mesh()) for q, k in (s if isinstance(s, list) else [(s, 1)])]; print(n, 'rå', [len(q[3]) for q in L_])
    for i, T in enumerate(nivaer):
        ms, cs = [], []
        for s, k, v, f, c in L_:
            vv, ff = fs.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=max(0, 1 - T * k / len(f))); m = trimesh.Trimesh(vv, ff, process=True)
            if len(L_) == 1: m.fix_normals()
            else:  # normaler ur själva avståndsfältet: mjuk skuggning även med få trianglar
                if m.volume < 0: m.invert()
                q = ((m.vertices - s.lo) / s.d).T; G_ = [map_coordinates(gaussian_filter(np.gradient(s.f, axis=i), .6), q, order=1, mode='nearest') for i in range(3)]; w = np.stack(G_, -1); w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-6); w = np.where((w * m.vertex_normals).sum(1, keepdims=True) < .15, m.vertex_normals, w); m = trimesh.Trimesh(m.vertices, m.faces, vertex_normals=w, process=False)
            ms.append(m)
            ix = ((m.vertices - s.lo) / s.d).T; cs.append(np.stack([map_coordinates(s.c[..., q], ix, order=1, mode='nearest') for q in range(4)], -1))
            if len(L_) > 1:  # mörkare i djupa veck: hur fritt det är en bit utanför ytan
                ao = np.mean([np.clip(np.min([map_coordinates(b.f, ((m.vertices + m.vertex_normals * d - b.lo) / b.d).T, order=1, mode='constant', cval=9.) for b, *_ in L_], axis=0) / d, 0, 1) for d in (.012, .025, .05)], 0); cs[-1][:, :3] *= (.30 + .70 * ao)[:, None]
        nn = np.concatenate([m.vertex_normals for m in ms]); m = trimesh.util.concatenate(ms) if len(ms) > 1 else ms[0]; cc = np.concatenate(cs)
        if len(ms) > 1: m = trimesh.Trimesh(m.vertices, m.faces, vertex_normals=nn, process=False)
        m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=np.clip(cc[:, :4] * [255, 255, 255, 127], 0, 255).astype(np.uint8)); sc.add_geometry(m, node_name=f'L{i}', geom_name=f'L{i}')
    b = sc.export(file_type='glb', include_normals=True); import json, struct
    L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); j['materials'] = [{'name': n, 'pbrMetallicRoughness': {'roughnessFactor': mat[0], 'metallicFactor': mat[1]}}]
    for m in j['meshes']: 
        for p in m['primitives']: p['material'] = 0
    t = json.dumps(j).encode(); t += b' ' * (-len(t) % 4); r = b[20 + L:]; open(f'public/models/{n}.glb', 'wb').write(struct.pack('<4sII', b'glTF', 2, 20 + len(t) + len(r)) + struct.pack('<I4s', len(t), b'JSON') + t + r)
if __name__ == '__main__':
    for n in sys.argv[1:] or ['lion', 'liberty', 'sphinx']: export(n, *globals()[n]())
