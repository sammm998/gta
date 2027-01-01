"""Horisonten: bergen och landet utanför kartan (San Gabriel-bergen norr om Los Angeles, New Jersey och Long Island, Mount Charleston utanför Las Vegas), så att man inte ser hav eller tomhet där kartan slutar.
STAD=la python horisont.py  ->  public/{stad}/horisont.bin (trianglar, glesare där det är platt eller långt bort) och sat/horisont.webp (satellitfärg, alfa = bebyggt, lyser på natten).
Källor: USGS 3DEP 1 bågsekund (public domain), Sentinel-2 L2A (Copernicus), samma överflygning som kartans egen bild."""
import os, sys
for k in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN'): os.environ.pop(k, None)
os.environ.setdefault('GDAL_HTTP_CAINFO', os.environ.get('SSL_CERT_FILE', '')); os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
import json, gzip, math, numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor; from rasterio.vrt import WarpedVRT; from rasterio.enums import Resampling; from rasterio.transform import from_bounds as tb; from rasterio.windows import from_bounds; from scipy.ndimage import gaussian_filter, distance_transform_edt; from PIL import Image
from config import *; from build_bin import Bin
RUTA = {'la': (-119.05, 33.25, -117.45, 34.60), 'nyc': (-74.80, 40.25, -73.15, 41.30), 'vegas': (-116.15, 35.45, -114.15, 36.90)}[STAD]
SCEN = {'la': [f'11/S/{t}/2024/6/S2B_11S{t}_20240621_0_L2A' for t in ('LT', 'MT', 'LU', 'MU', 'KU')],
        'nyc': [f'18/T/{t}/2024/5/S2B_18T{t}_20240524_0_L2A' for t in ('WL', 'XL', 'WK', 'XK', 'VL', 'WM')] + ['18/T/XL/2024/9/S2B_18TXL_20240908_0_L2A', '18/T/XK/2024/9/S2B_18TXK_20240908_0_L2A'],
        'vegas': [f'11/S/{t}/2024/6/S2B_11S{t}_20240628_0_L2A' for t in ('PA', 'PV', 'NA', 'NV', 'QA', 'QV', 'NB', 'PB')] + ['11/S/NA/2024/6/S2A_11SNA_20240626_0_L2A', '11/S/NV/2024/6/S2A_11SNV_20240626_0_L2A', '11/S/NA/2024/6/S2B_11SNA_20240621_0_L2A', '11/S/NV/2024/6/S2B_11SNV_20240621_0_L2A']}[STAD]
w0, s0, e0, n0 = RUTA; G = 1024; PX = 2048; CACHE = f'{RAW}/horisont.npz'
def hamta():
    H = np.full((G + 1, G + 1), np.nan, np.float32); dx, dz = (e0 - w0) / G, (n0 - s0) / G
    def dem(t):
        w, n = -int(t[4:]), int(t[1:3]); s, e = n - 1, w + 1; c = [i for i in range(G + 1) if w <= w0 + i * dx <= e]; r = [j for j in range(G + 1) if s <= n0 - j * dz <= n]
        if len(c) < 2 or len(r) < 2: return None
        try:
            with rasterio.open(f'/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1/TIFF/current/{t}/USGS_1_{t}.tif') as d: a = d.read(1, window=from_bounds(w0 + (c[0] - .5) * dx, n0 - (r[-1] + .5) * dz, w0 + (c[-1] + .5) * dx, n0 - (r[0] - .5) * dz, d.transform), out_shape=(len(r), len(c)), boundless=True, fill_value=-9999, resampling=Resampling.average)
        except Exception as x: print('saknas', t, str(x)[-80:]); return None
        return r, c, np.where(a < -1000, np.nan, a)
    with ThreadPoolExecutor(6) as ex:
        for q in ex.map(dem, [f'n{y + 1:02d}w{-x:03d}' for x in range(math.floor(w0), math.ceil(e0)) for y in range(math.floor(s0), math.ceil(n0))]):
            if q: r, c, a = q; b = H[r[0]:r[-1] + 1, c[0]:c[-1] + 1]; b[...] = np.where(np.isnan(b), a, b)
    T = tb(w0, s0, e0, n0, PX, PX)
    def band(a):
        try:
            with rasterio.open(f'/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/{a[0]}/{a[1]}.tif') as d, WarpedVRT(d, crs='EPSG:4326', transform=T, width=PX, height=PX, resampling=Resampling.average) as v: return v.read(1).astype(np.float32)
        except Exception as x: print('saknas', a, str(x)[-60:]); return np.zeros((PX, PX), np.float32)
    B = ('B04', 'B03', 'B02', 'B08', 'B11')
    with ThreadPoolExecutor(8) as ex: r = list(ex.map(band, [(s, b) for s in SCEN for b in B]))
    A = np.zeros((PX, PX, 5), np.float32)
    for i in range(len(SCEN)): q = np.stack(r[i * 5:i * 5 + 5], 2); ok = (A[..., 0] == 0) & (q[..., :3] > 0).all(2); A[ok] = q[ok]
    np.savez(CACHE, H=H, A=A); return H, A
def rtin(H, fel, skala):
    """Trianglar i ett 2^n+1-rutnät med högst `fel` i vinkel (Evans m.fl., samma metod som martini)."""
    n = H.shape[0]; t = n - 1; antal = t * t * 2 - 2; foraldrar = antal - t * t; E = np.zeros((n, n), np.float32); ids = np.arange(antal) + 2; a = np.zeros((antal, 2), int); b = np.zeros((antal, 2), int); c = np.zeros((antal, 2), int); od = ids & 1 == 1
    b[od] = t; c[od, 0] = t; a[~od] = t; c[~od, 1] = t; k = ids >> 1; akt = k > 1
    while akt.any():
        m = (a + b) >> 1; o = akt & (k & 1 == 1); j = akt & ~(k & 1 == 1); nb, na, nc = b.copy(), a.copy(), c.copy(); nb[o] = a[o]; na[o] = c[o]; na[j] = b[j]; nb[j] = c[j]; nc[akt] = m[akt]; a, b, c = na, nb, nc; k = np.where(akt, k >> 1, k); akt = k > 1
    niva = np.floor(np.log2(ids)).astype(int)
    for v in range(niva.max(), 0, -1):
        i = np.flatnonzero(niva == v); A, B, C = a[i], b[i], c[i]; m = (A + B) >> 1; e = abs((H[A[:, 1], A[:, 0]] + H[B[:, 1], B[:, 0]]) / 2 - H[m[:, 1], m[:, 0]]) * skala[m[:, 1], m[:, 0]]
        if i[0] < foraldrar: L, R = (A + C) >> 1, (B + C) >> 1; e = np.maximum(e, np.maximum(E[L[:, 1], L[:, 0]], E[R[:, 1], R[:, 0]])) if True else e
        np.maximum.at(E, (m[:, 1], m[:, 0]), e)
    ut = []; st = [((0, 0), (t, t), (t, 0)), ((t, t), (0, 0), (0, t))]
    while st:
        A, B, C = st.pop(); m = ((A[0] + B[0]) >> 1, (A[1] + B[1]) >> 1)
        if abs(A[0] - C[0]) + abs(A[1] - C[1]) > 1 and E[m[1], m[0]] > fel: st += [(C, A, m), (B, C, m)]
        else: ut.append((A, B, C))
    return np.array(ut)
def main():
    if os.path.exists(CACHE) and '--om' not in sys.argv: d = np.load(CACHE); H, A = d['H'], d['A']
    else: H, A = hamta()
    print('höjd saknas', float(np.isnan(H).mean()), 'bild saknas', float((A[..., 0] == 0).mean())); H = np.where(np.isnan(H), 0, H)
    X = (w0 + np.arange(G + 1) * (e0 - w0) / G - LON0) * MX; Z = -(n0 - np.arange(G + 1) * (n0 - s0) / G - LAT0) * MZ; sx, sz = X[1] - X[0], Z[1] - Z[0]
    b = gzip.decompress(open(f'{OUT}/terrain.bin', 'rb').read()); n = int.from_bytes(b[:4], 'little'); m = json.loads(b[4:4 + n]); x0, z0, x1, z1 = m['x0'], m['z0'], m['x0'] + (m['nx'] - 1) * 40, m['z0'] + (m['nz'] - 1) * 40; gx, gz = np.meshgrid(X, Z)
    ute = np.hypot(np.maximum(0, np.maximum(x0 - gx, gx - x1)), np.maximum(0, np.maximum(z0 - gz, gz - z1))); hav = (H < .6) if STAD != 'vegas' else np.zeros_like(H, bool); Y = np.where(hav, -12, H) - ELEV0
    T = rtin(Y, {'vegas': .002, 'la': .0015, 'nyc': .0009}[STAD], np.where(ute > 0, 1 / np.maximum(ute, 1500), 0)); xy = T.reshape(-1, 2); inne = (X[T[..., 0]] > x0 + 400).all(1) & (X[T[..., 0]] < x1 - 400).all(1) & (Z[T[..., 1]] > z0 + 400).all(1) & (Z[T[..., 1]] < z1 - 400).all(1); allhav = hav[T[..., 1], T[..., 0]].all(1); T = T[~inne & ~allhav]
    u, ix = np.unique(T[..., 1] * (G + 1) + T[..., 0], return_inverse=True); r, c = u // (G + 1), u % (G + 1); S = gaussian_filter(np.where(hav, 0, H), .8); nx, nz = -np.gradient(S, sx, axis=1)[r, c], -np.gradient(S, sz, axis=0)[r, c]; l = np.sqrt(nx ** 2 + 1 + nz ** 2)
    I = ix.reshape(-1, 3); P = np.stack([X[c], Y[r, c], Z[r]], 1); f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])[:, 1] < 0; I[f] = I[f][:, ::-1]
    q = Bin(); q.put('p', np.round(P / [4, .25, 4]).astype(np.int16).ravel()); q.put('n', np.round(np.stack([nx / l, 1 / l, nz / l, 0 * l], 1) * 127).astype(np.int8).ravel()); q.put('i', I.astype(np.uint32).ravel()); q.save(f'{OUT}/horisont.bin', x0=float(X[0]), z0=float(Z[0]), w=float(X[-1] - X[0]), d=float(Z[-1] - Z[0]))
    L = A[..., :3]; off = 1000 if np.percentile(L[L[..., 0] > 0], .5) > 900 else 0; lin = np.clip((L - off) / 10000, .004, 1); hal = A[..., 0] == 0
    if hal.any(): i = distance_transform_edt(hal, return_distances=False, return_indices=True); fyll = lin[i[0], i[1]]; fyll = np.stack([gaussian_filter(fyll[..., k], 25) for k in range(3)], 2); lin[hal] = fyll[hal]
    nir, sw = np.maximum(A[..., 3] - off, 1), np.maximum(A[..., 4] - off, 1); ndbi, ndvi = (sw - nir) / (sw + nir), (nir - (A[..., 0] - off)) / np.maximum(nir + A[..., 0] - off, 1); gy, gx2 = np.gradient(gaussian_filter(H, 1), sz, sx); lut = np.asarray(Image.fromarray(np.hypot(gx2, gy).astype(np.float32)).resize((PX, PX), Image.BILINEAR)); hoj = np.asarray(Image.fromarray(H.astype(np.float32)).resize((PX, PX), Image.BILINEAR))
    by = np.clip((ndbi + .32) / .22, 0, 1) * np.clip((.13 - lut) / .07, 0, 1) * np.clip((.62 - ndvi) / .2, 0, 1) * (hoj > 1) * (hoj < 620) * (lin.mean(2) > .05); by = gaussian_filter(by, 2.5); by = np.clip((by - .25) * 1.9, 0, 1) if STAD != 'vegas' else by * 0
    sr = np.where(lin < .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055); im = Image.fromarray((np.clip(np.dstack([sr, .35 + .65 * by]), 0, 1) * 255).astype(np.uint8), 'RGBA'); im.save(f'{OUT}/sat/horisont.webp', quality=78, alpha_quality=70, method=6)
    print(STAD, len(P), 'hörn', len(I), 'trianglar', round(os.path.getsize(f'{OUT}/horisont.bin') / 1e6, 2), 'MB, bild', round(os.path.getsize(f'{OUT}/sat/horisont.webp') / 1e6, 2), 'MB, högsta', float(P[:, 1].max()), 'bebyggt', round(float(by.mean()), 3))
main()
