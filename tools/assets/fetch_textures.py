"""Laddar ner CC0-texturer från Poly Haven och packar dem: A = albedo + roughness, B = normal.xy + AO + metall."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
R = os.path.join(os.path.dirname(__file__), '..', '..'); C = f'{R}/data/cache/tex'; O = f'{R}/data/cache/pack'
os.makedirs(C, exist_ok=True); os.makedirs(O, exist_ok=True)
L = json.load(open(f'{R}/tools/assets/layers.json'))
U = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{i}/{i}_{m}_1k.jpg'
def get(a):
    i, m = a; f = f'{C}/{i}_{m}_1k.jpg'
    if not os.path.exists(f): subprocess.run(['curl', '-sf', '-m', '60', '-o', f, U.format(i=i, m=m)])
    return a, os.path.exists(f)
with ThreadPoolExecutor(10) as ex:
    miss = [a for a, ok in ex.map(get, [(i, m) for i in L for m in ('diff', 'nor_gl', 'arm', 'rough', 'ao')]) if not ok and a[1] in ('diff', 'nor_gl')]
print('saknas:', miss)
op = lambda i, m, mode='RGB': np.asarray(Image.open(f'{C}/{i}_{m}_1k.jpg').convert(mode).resize((1024, 1024)))
stat = {}
for k, i in enumerate(L):
    d, n = op(i, 'diff'), op(i, 'nor_gl')
    if os.path.exists(f'{C}/{i}_arm_1k.jpg'): a = op(i, 'arm'); ao, ro, me = a[..., 0], a[..., 1], a[..., 2]
    else:
        ro = op(i, 'rough', 'L') if os.path.exists(f'{C}/{i}_rough_1k.jpg') else np.full(d.shape[:2], 190, np.uint8)
        ao = op(i, 'ao', 'L') if os.path.exists(f'{C}/{i}_ao_1k.jpg') else np.full(d.shape[:2], 255, np.uint8); me = np.zeros_like(ro)
    Image.fromarray(np.dstack([d, ro])).save(f'{O}/a{k:02d}.png'); Image.fromarray(np.dstack([n[..., 0], n[..., 1], ao, me])).save(f'{O}/b{k:02d}.png')
    lin = ((d / 255.) ** 2.2).reshape(-1, 3).mean(0); stat[i] = [round(float(x), 3) for x in lin] + [round(float(ro.mean() / 255), 2)]
json.dump(stat, open(f'{O}/stat.json', 'w')); print(stat)
