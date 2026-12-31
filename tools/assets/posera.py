"""Ställer en figur ur data/cache/human i samma hållning som i spelet (anim/rig.ts och anim/pose.ts), så att kroppen kan granskas utan webbläsare."""
import numpy as np
R2 = np.pi / 180
def qm(a, b): return np.array([a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] + a[1] * b[3] + a[2] * b[0] - a[0] * b[2], a[3] * b[2] + a[2] * b[3] + a[0] * b[1] - a[1] * b[0], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]])
def rot(q, v): u = np.array(q[:3]); t = 2 * np.cross(u, v); return np.asarray(v) + q[3] * t + np.cross(u, t)
def mat(q): return np.stack([rot(q, e) for e in np.eye(3)], 1)
def between(a, b): a = np.asarray(a, float); b = np.asarray(b, float); a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); q = np.append(np.cross(a, b), 1 + a @ b); return q / np.linalg.norm(q)
def eul(x, y, z): f = lambda v: (np.sin(v * R2 / 2), np.cos(v * R2 / 2)); (a, b), (c, d), (e, g) = f(x), f(z), f(y); return qm(qm([a, 0, 0, b], [0, 0, c, d]), [0, e, 0, g])
def align(h, B):
    ix = {n: i for i, n in enumerate(h['bones'])}; al = {n: np.array([0, 0, 0, 1.]) for n in ix}; d = lambda a, b: B[ix[b]] - B[ix[a]]; dn = [0, -1, 0]
    for s in 'lr':
        q = between(d(f'upperarm_{s}', f'lowerarm_{s}'), dn); al[f'upperarm_{s}'] = q; q = qm(between(rot(q, d(f'lowerarm_{s}', f'hand_{s}')), dn), q); al[f'lowerarm_{s}'] = q; q = qm(between(rot(q, d(f'hand_{s}', f'middle_01_{s}')), dn), q); al[f'hand_{s}'] = q
        for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            for k in ('01', '02', '03'): al[f'{f}_{k}_{s}'] = q
        t = between(d(f'thigh_{s}', f'calf_{s}'), [(1 if s == 'l' else -1) * .03, -1, 0]); al[f'thigh_{s}'] = t; al[f'calf_{s}'] = qm(between(rot(t, d(f'calf_{s}', f'foot_{s}')), dn), t)
    return al
def sta(w=.7, klav=0, br=0):
    """Avslappnad ståställning (idle, style 0). w = tyngd på ena benet."""
    E = {}; a, b = max(0, w), max(0, -w); lg = lambda s, hp, o, t, k, an: E.update({f'thigh_{s}': (-hp, t * m(s), o * m(s)), f'calf_{s}': (k, 0, 0), f'foot_{s}': (-an, 0, 0)}); m = lambda s: 1 if s == 'l' else -1
    for s, q in (('l', b), ('r', a)): lg(s, 2 + q * 13, 2 + q * 4, 7 + q * 6, 4 + q * 22, 2 + q * 9)
    E['pelvis'] = (0, w * 3, w * 3.6)
    for n, k in (('spine_01', .3), ('spine_02', .35), ('spine_03', .35)): E[n] = (1.5 * k, -w * 2 * k, -w * 4.4 * k)
    E['neck_01'] = (-.45, 0, w * .6); E['head'] = (-.55, 0, w * .9)
    for s, fl, ou, tw, el in (('l', 1, 3.5, 10, 17), ('r', 3, 3.5, 10, 20)): E[f'clavicle_{s}'] = (0, 0, -klav * m(s)); E[f'upperarm_{s}'] = (-fl, -tw * m(s), (ou + klav) * m(s)); E[f'lowerarm_{s}'] = (-el, -16 * m(s), 0); E[f'hand_{s}'] = (0, 0, 2 * m(s))
    for s in 'lr':
        for k, f in enumerate(('index', 'middle', 'ring', 'pinky')):
            c = .28 * (1 + k * .06) + .03 * k
            for j, u in (('01', 78), ('02', 92), ('03', 60)): E[f'{f}_{j}_{s}'] = (0, 0, -u * c * m(s))
    return E
def posera(a, h, E):
    B = a['B'].reshape(-1, 3).astype(float); al = align(h, B); n = len(h['bones']); C, Q, T = [None] * n, [None] * n, [None] * n
    for i, b in enumerate(h['bones']):
        p = h['parent'][i]; q = eul(*E.get(b, (0, 0, 0))); C[i] = q if p < 0 else qm(C[p], q); Q[i] = qm(C[i], al[b]); T[i] = B[i] if p < 0 else T[p] + rot(Q[p], B[i] - B[p])
    M = np.stack([mat(q) for q in Q]); t = np.stack([T[i] - M[i] @ B[i] for i in range(n)]); J = a['J'].reshape(-1, 4); W = a['W'].reshape(-1, 4) / 255.; P = a['P'].reshape(-1, 3).astype(float); N = a['N'].reshape(-1, 3).astype(float)
    A = (M[J] * W[..., None, None]).sum(1); v = np.einsum('nij,nj->ni', A, P) + (t[J] * W[..., None]).sum(1); u = np.einsum('nij,nj->ni', A, N); v[:, 1] -= v[:, 1].min(); return v, u / np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
