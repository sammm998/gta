"""Hämtar en molnfri Sentinel-2-bild (Copernicus, fri licens med källangivelse).

Band B04/B03/B02 är äkta ytreflektans, så de blir en korrekt albedo för terrängen.
Scenerna (samma överflygning 2024-06-28, 0 % moln) täcker hela spelområdet.
"""
import os
for k in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_SESSION_TOKEN'):
    os.environ.pop(k, None)
os.environ.setdefault('GDAL_HTTP_CAINFO', os.environ.get('SSL_CERT_FILE', ''))
os.environ.setdefault('GDAL_DISABLE_READDIR_ON_OPEN', 'EMPTY_DIR')
import numpy as np, rasterio
from concurrent.futures import ThreadPoolExecutor
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from rasterio.transform import from_bounds
from PIL import Image
from config import RAW, STAD, W, S, E, N, MX, MZ

B = '/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/'
SC = {'vegas': ['11/S/PA/2024/6/S2B_11SPA_20240628_0_L2A', '11/S/PV/2024/6/S2B_11SPV_20240628_0_L2A'],
      'nyc': ['18/T/WL/2024/5/S2B_18TWL_20240524_0_L2A'], 'la': ['11/S/LT/2024/6/S2B_11SLT_20240621_0_L2A']}[STAD]   # molnfria överflygningar
w, h = round((E - W) * MX / 10), round((N - S) * MZ / 10)
T = from_bounds(W, S, E, N, w, h)


def band(a):
    with rasterio.open(f'{B}{a[0]}/{a[1]}.tif') as d, WarpedVRT(d, crs='EPSG:4326', transform=T, width=w, height=h, resampling=Resampling.bilinear) as v:
        return v.read(1)


with ThreadPoolExecutor(6) as ex:
    r = list(ex.map(band, [(s, b) for s in SC for b in ('B04', 'B03', 'B02')]))
a = np.stack([np.where(r[i] > 0, r[i], r[(i + 3) % len(r)]) for i in range(3)], 2).astype(np.float32)
print('råvärden', [int(np.percentile(a, p)) for p in (0, 1, 50, 99, 100)], 'hål', float((a == 0).mean()))
off = 1000 if np.percentile(a, .5) > 900 else 0      # offset sedan bearbetning 04.00
lin = np.clip((a - off) / 10000, 0.004, 1)
np.save(f'{RAW}/albedo.npy', lin.astype(np.float16))
srgb = np.where(lin < .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)
Image.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save(f'{RAW}/sat.png')
print('klar', lin.shape, lin.reshape(-1, 3).mean(0))
