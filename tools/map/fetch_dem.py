"""Hämtar terräng från USGS 3DEP (1/3 bågsekund ~10 m, public domain)."""
import os
for k in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN'):
    os.environ.pop(k, None)
os.environ.setdefault('GDAL_HTTP_CAINFO', os.environ.get('SSL_CERT_FILE', ''))
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
import numpy as np, rasterio
from rasterio.windows import from_bounds
from config import RAW, W, S, E, N

BASE = '/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/13/TIFF/current/{t}/USGS_13_{t}.tif'
import math
TILES = {f'n{y + 1}w{-x:03d}': (x, y, x + 1, y + 1) for x in range(math.floor(W), math.ceil(E)) for y in range(math.floor(S), math.ceil(N))}
RES = 1 / 10800
nx, ny = round((E - W) / RES), round((N - S) / RES)
out = np.full((ny, nx), np.nan, np.float32)
for t, (w, s, e, n) in TILES.items():
    bw, bs, be, bn = max(w, W), max(s, S), min(e, E), min(n, N)
    with rasterio.open(BASE.format(t=t)) as d:
        a = d.read(1, window=from_bounds(bw, bs, be, bn, d.transform), out_shape=(round((bn - bs) / RES), round((be - bw) / RES)))
    r0, c0 = round((N - bn) / RES), round((bw - W) / RES)
    a = np.where(a < -1000, np.nan, a)
    out[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = a
    print(t, a.shape, float(np.nanmin(a)), float(np.nanmax(a)), flush=True)
np.save(f'{RAW}/dem.npy', out)
print('hål:', int(np.isnan(out).sum()), 'form', out.shape)
