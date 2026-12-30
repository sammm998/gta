"""Mjuk skugga i skrevor (ambient occlusion) och en snabb förhandsbild av figurerna, utan webbläsare."""
import numpy as np; from numba import njit, prange
@njit(cache=True, fastmath=True)
def depth(x, y, d, tri, n):
    """Djupbild n × n: största d vinner. x, y i bildpunkter."""
    z = np.full((n, n), -1e9)
    for t in range(len(tri)):
        a, b, c = tri[t]; x0, y0, x1, y1, x2, y2 = x[a], y[a], x[b], y[b], x[c], y[c]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(D) < 1e-12: continue
        for j in range(max(0, int(np.floor(min(y0, y1, y2)))), min(n - 1, int(np.ceil(max(y0, y1, y2)))) + 1):
            for i in range(max(0, int(np.floor(min(x0, x1, x2)))), min(n - 1, int(np.ceil(max(x0, x1, x2)))) + 1):
                l1 = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / D; l2 = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / D
                if l1 >= -1e-6 and l2 >= -1e-6 and l1 + l2 <= 1.000001:
                    q = d[a] * (1 - l1 - l2) + d[b] * l1 + d[c] * l2
                    if q > z[j, i]: z[j, i] = q
    return z
@njit(cache=True, fastmath=True, parallel=True)
def ao(P, N, tri, casts, m=128, n=420, bias=.10, reach=6.):
    """Andel av himlen som varje hörn ser. casts: vilka trianglar som skymmer. reach: skymning längre bort än så räknas mindre."""
    k = len(P); S = np.zeros((m, k)); Q = np.zeros((m, k)); T = tri[casts]; ax, bx, ay, by, az, bz = P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max(); e0, e1, e2 = (ax + bx) / 2, (ay + by) / 2, (az + bz) / 2; R = np.sqrt((bx - ax) ** 2 + (by - ay) ** 2 + (bz - az) ** 2) / 2 * 1.02
    for s in prange(m):
        cz = 1 - 2 * (s + .5) / m; ph = s * 2.399963; sr = np.sqrt(1 - cz * cz); d0, d1, d2 = np.cos(ph) * sr, cz, np.sin(ph) * sr; L = np.sqrt(d2 * d2 + d0 * d0) + 1e-9; u0, u1, u2 = d2 / L, 0., -d0 / L; v0, v1, v2 = d1 * u2 - d2 * u1, d2 * u0 - d0 * u2, d0 * u1 - d1 * u0
        x = np.empty(k); y = np.empty(k); w = np.empty(k)
        for i in range(k): a, b, c = P[i, 0] - e0, P[i, 1] - e1, P[i, 2] - e2; x[i] = ((a * u0 + b * u1 + c * u2) / R * .5 + .5) * (n - 1); y[i] = ((a * v0 + b * v1 + c * v2) / R * .5 + .5) * (n - 1); w[i] = a * d0 + b * d1 + c * d2
        z = depth(x, y, w, T, n); sky = 1. + .35 * d1
        for i in range(k):
            c = N[i, 0] * d0 + N[i, 1] * d1 + N[i, 2] * d2
            if c <= .02: continue
            q = z[int(y[i] + .5), int(x[i] + .5)] - w[i] - bias * (1 + 1.5 * (1 - c)); S[s, i] = c * sky; Q[s, i] = c * sky * (1. if q <= 0 else min(.55, max(0., (q - reach) / 12.)))
    return (Q.sum(0) + 1e-6) / (S.sum(0) + 1e-6)
@njit(cache=True, fastmath=True)
def spread(img, U, tri, v, n):
    """Ritar ett värde per hörn i UV-rummet. img: startvärde 1."""
    for t in range(len(tri)):
        a, b, c = tri[t]; x0, y0, x1, y1, x2, y2 = U[a, 0], U[a, 1], U[b, 0], U[b, 1], U[c, 0], U[c, 1]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(D) < 1e-9: continue
        for j in range(max(0, int(min(y0, y1, y2)) - 1), min(n - 1, int(max(y0, y1, y2)) + 2) + 1):
            for i in range(max(0, int(min(x0, x1, x2)) - 1), min(n - 1, int(max(x0, x1, x2)) + 2) + 1):
                l1 = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / D; l2 = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / D; l0 = 1 - l1 - l2; e = min(l0, l1, l2)
                if e < -.6: continue
                q = min(1., max(0., v[a] * l0 + v[b] * l1 + v[c] * l2))
                if e >= 0 or img[j, i] < 0: img[j, i] = q
@njit(cache=True, fastmath=True)
def decal(img, U, V, tri, tt, tex):
    """Ritar en genomskinlig bild ovanpå huden. U = platsen i huden (bildpunkter), V = platsen i bilden. img, tex: RGBA. Alfa samlas i img[..., 3]."""
    n = img.shape[0]; m = tex.shape[0]; done = np.zeros((n, n), np.uint8)
    for t in range(len(tri)):
        a, b, c = tri[t]; p, q, r = tt[t]; x0, y0, x1, y1, x2, y2 = U[a, 0], U[a, 1], U[b, 0], U[b, 1], U[c, 0], U[c, 1]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(D) < 1e-9: continue
        for j in range(max(0, int(min(y0, y1, y2))), min(n - 1, int(max(y0, y1, y2)) + 1) + 1):
            for i in range(max(0, int(min(x0, x1, x2))), min(n - 1, int(max(x0, x1, x2)) + 1) + 1):
                l1 = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / D; l2 = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / D; l0 = 1 - l1 - l2
                if min(l0, l1, l2) < -.001 or done[j, i]: continue
                u = (V[p, 0] * l0 + V[q, 0] * l1 + V[r, 0] * l2) * (m - 1); v = (1 - (V[p, 1] * l0 + V[q, 1] * l1 + V[r, 1] * l2)) * (m - 1); iu = min(max(int(u), 0), m - 2); iv = min(max(int(v), 0), m - 2); fu, fv = u - iu, v - iv; done[j, i] = 1
                w0, w1, w2, w3 = (1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv; k = tex[iv, iu, 3] * w0 + tex[iv, iu + 1, 3] * w1 + tex[iv + 1, iu, 3] * w2 + tex[iv + 1, iu + 1, 3] * w3
                for d in range(3): img[j, i, d] = img[j, i, d] * (1 - k) + k * (tex[iv, iu, d] * w0 + tex[iv, iu + 1, d] * w1 + tex[iv + 1, iu, d] * w2 + tex[iv + 1, iu + 1, d] * w3)
                img[j, i, 3] = max(img[j, i, 3], k)
@njit(cache=True, fastmath=True, parallel=True)
def shade(P, N, U, R, tri, C, M, w, h, yaw, scale, cx, cy, tint):
    """Enkel bild: solljus snett uppifrån och himmel, med textur och normalkarta."""
    k = len(P); cs, sn = np.cos(yaw), np.sin(yaw); X = P[:, 0] * cs + P[:, 2] * sn; Z = -P[:, 0] * sn + P[:, 2] * cs; x = X * scale + cx; y = cy - P[:, 1] * scale; z = np.full((h, w), -1e9); o = np.zeros((h, w, 3)) + .62; T = C.shape[0]; L0, L1, L2 = -.45, .66, .60
    for t in range(len(tri)):
        a, b, c = tri[t]; x0, y0, x1, y1, x2, y2 = x[a], y[a], x[b], y[b], x[c], y[c]; D = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(D) < 1e-9: continue
        two = R[a] == 4 or R[a] == 6
        if D > 0 and not two: continue
        for j in range(max(0, int(min(y0, y1, y2))), min(h - 1, int(max(y0, y1, y2)) + 1) + 1):
            for i in range(max(0, int(min(x0, x1, x2))), min(w - 1, int(max(x0, x1, x2)) + 1) + 1):
                l1 = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / D; l2 = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / D; l0 = 1 - l1 - l2
                if l0 < 0 or l1 < 0 or l2 < 0: continue
                q = Z[a] * l0 + Z[b] * l1 + Z[c] * l2
                if q <= z[j, i]: continue
                u = int((U[a, 0] * l0 + U[b, 0] * l1 + U[c, 0] * l2) * T) % T; v = int((U[a, 1] * l0 + U[b, 1] * l1 + U[c, 1] * l2) * T) % T
                if two and C[v, u, 3] < .45: continue
                z[j, i] = q; br = 0. if R[a] else 1 - C[v, u, 3]; p0 = N[a, 0] * l0 + N[b, 0] * l1 + N[c, 0] * l2 + (M[v, u, 0] - .5) * 1.2; p1 = N[a, 1] * l0 + N[b, 1] * l1 + N[c, 1] * l2 + (M[v, u, 1] - .5) * 1.2; p2 = N[a, 2] * l0 + N[b, 2] * l1 + N[c, 2] * l2; ln = np.sqrt(p0 * p0 + p1 * p1 + p2 * p2) + 1e-9; p0 /= ln; p1 /= ln; p2 /= ln; nx = p0 * cs + p2 * sn; nz = -p0 * sn + p2 * cs; li = max(0., nx * L0 + p1 * L1 + nz * L2) * 1.55 + .42 + .16 * p1; hv = max(0., nx * .3 + p1 * .33 + nz * .89); sp = (1 - M[v, u, 2]) ** 2 * hv ** (6 + 60 * (1 - M[v, u, 2])) * .5
                for d in range(3): o[j, i, d] = ((C[v, u, d] ** 2.2 * (1 - br) * (tint[R[a], d] if R[a] else 1.) + br * tint[4, d] * .16) * li + sp) ** (1 / 2.2)
    return o
