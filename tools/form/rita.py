"""Ritar en form utan webbläsare, på några sekunder. rita.py fil ut.png [kompass=väderstreck kameran står åt | x y z yaw pitch fov] [w h]
Bara form och färg: inga skuggor, inga ytor, fönstren är enkla rutor."""
import sys, json, numpy as np; from PIL import Image
n, ut = sys.argv[1:3]; A = [float(a) for a in sys.argv[3:]]; V = np.fromfile(n + '.v', np.float32).reshape(-1, 3, 6).astype(float); C = np.fromfile(n + '.c', np.float32).reshape(-1, 3, 3); ST = np.array(json.load(open(n + '.s'))); b = json.load(open(n + '.b')); P = V[:, :, :3]
if len(A) in (0, 1, 3): # hela formen i bild, från ett väderstreck (0 = norr, 90 = öster), snett uppifrån
    k = np.radians(A[0] if A else 180); c = np.array([(b[0] + b[3]) / 2, (max(b[1], -5) + b[4]) / 2, (b[2] + b[5]) / 2]); r = np.hypot(np.hypot(b[3] - b[0], b[5] - b[2]), b[4] - max(b[1], -5)) / 2; d = r / np.tan(np.radians(19)); e = np.radians(14); E = c + d * np.array([np.sin(k) * np.cos(e), np.sin(e), -np.cos(k) * np.cos(e)]); F = (c - E) / np.linalg.norm(c - E); fov = 34; W, H = (int(A[1]), int(A[2])) if len(A) == 3 else (900, 560)
else: x, y, z, yaw, pit, fov = A[:6]; W, H = (int(A[6]), int(A[7])) if len(A) > 7 else (900, 560); a, q = np.radians(yaw), np.radians(pit); F = np.array([np.sin(a) * np.cos(q), np.sin(q), np.cos(a) * np.cos(q)]); E = np.array([x, y, z])
N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); l = np.linalg.norm(N, axis=1); ok = l > 1e-9; V, C, N = V[ok], C[ok], N[ok] / l[ok, None]; P = V[:, :, :3]; R = np.cross(F, [0, 1, 0]); R /= np.linalg.norm(R); U = np.cross(R, F)
ok = np.einsum('ij,ij->i', N, E - P[:, 0]) > 0; V, C, N = V[ok], C[ok], N[ok]; Q = V[:, :, :3] - E; q = np.stack([Q @ R, Q @ U, Q @ F], -1); ok = (q[:, :, 2] > .2).all(1); q, C, N, V = q[ok], C[ok], N[ok], V[ok]; f = H / 2 / np.tan(np.radians(fov) / 2)
sx = W / 2 + q[:, :, 0] / q[:, :, 2] * f; sy = H / 2 - q[:, :, 1] / q[:, :, 2] * f; iz = 1 / q[:, :, 2]; S = np.array([.35, .62, .7]); S /= np.linalg.norm(S); sh = .34 + .10 * N[:, 1] + .75 * np.clip(N @ S, 0, 1); col = C.mean(1); sty = V[:, 0, 5].astype(int); HT = np.where(V[:, 0, 5] - sty > 1e-4, (V[:, 0, 5] - sty) * 1000, 9e9)
Z = np.zeros((H, W)); I = np.ones((H, W, 3)) * [.45, .6, .85]; x0 = np.clip(np.floor(sx.min(1)), 0, W).astype(int); x1 = np.clip(np.ceil(sx.max(1)) + 1, 0, W).astype(int); y0 = np.clip(np.floor(sy.min(1)), 0, H).astype(int); y1 = np.clip(np.ceil(sy.max(1)) + 1, 0, H).astype(int); T = (sx[:, 1] - sx[:, 0]) * (sy[:, 2] - sy[:, 0]) - (sx[:, 2] - sx[:, 0]) * (sy[:, 1] - sy[:, 0])
for i in np.nonzero((x1 > x0) & (y1 > y0) & (abs(T) > 1e-6))[0]:
    X, Y = np.meshgrid(np.arange(x0[i], x1[i]) + .5, np.arange(y0[i], y1[i]) + .5); w1 = ((X - sx[i, 0]) * (sy[i, 2] - sy[i, 0]) - (sx[i, 2] - sx[i, 0]) * (Y - sy[i, 0])) / T[i]; w2 = ((sx[i, 1] - sx[i, 0]) * (Y - sy[i, 0]) - (X - sx[i, 0]) * (sy[i, 1] - sy[i, 0])) / T[i]; w0 = 1 - w1 - w2
    d = w0 * iz[i, 0] + w1 * iz[i, 1] + w2 * iz[i, 2]; s = (slice(y0[i], y1[i]), slice(x0[i], x1[i])); m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0) & (d > Z[s])
    if not m.any(): continue
    Z[s][m] = d[m]; c = col[i]
    if sty[i] >= 0 and abs(N[i, 1]) < .7 and ST[sty[i]][2] > 0:
        a = ST[sty[i]]; g = [(w0 * iz[i, 0] * V[i, 0, 3 + j] + w1 * iz[i, 1] * V[i, 1, 3 + j] + w2 * iz[i, 2] * V[i, 2, 3 + j]) / np.where(d == 0, 1, d) for j in (0, 1)]; bu = (g[0] / a[0]) % 1; ht = HT[i] - a[5]; fh = a[1] if ht > 1e8 else max(ht, 2.4) / max(np.floor((ht + .604) / a[1]), 1); bv = ((g[1] - a[5]) / fh) % 1; gl = a[7:10] * .5 + np.array([.10, .14, .18]); win = (abs(bu - .5) < a[2] / 2) & (bv > a[4]) & (bv < a[4] + a[3]) & (g[1] > a[5]) & (g[1] < HT[i]); cc = np.where(win[..., None], gl, c); fält = (abs(bu - .5) < a[2] / 2) & ~win & (a[13] > 0); cc = np.where(fält[..., None], a[10:13], cc); I[s][m] = (cc * sh[i])[m]
    else: I[s][m] = c * sh[i]
Image.fromarray((np.clip(I * 1.25, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(ut)
