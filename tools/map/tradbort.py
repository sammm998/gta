"""Tar bort kartans träd och buskar där ett landmärke har något fast (en landningsmatta, en kassa), utan att bygga om kvarteret:
python tools/map/tradbort.py "x,z,radie;x,z,radie". Byggs kvarteret om med build.py måste det köras igen."""
import math, os, sys
import numpy as np
from config import *
from efterbygg import las, skriv
OUT = f'{ROOT}/public/{STAD if STAD in ("nyc", "la") else "world"}'
S = 50

for q in sys.argv[1].split(';'):
    x, z, r = map(float, q.split(',')); cx, cz = math.floor(x / CHUNK), math.floor(z / CHUNK); p = f'{OUT}/c/{cx}_{cz}.bin'; h, d = las(p); d = bytearray(d); n = 0
    for lista in (h['a'], h.get('bas', {})):
        if not lista.get('tr'): continue
        _, o, m = lista['tr']; t = np.frombuffer(bytes(d), '<i4', m, o).reshape(-1, 5); k = np.hypot(t[:, 1] / S + cx * CHUNK - x, t[:, 2] / S + cz * CHUNK - z) > r; kvar = t[k].astype('<i4'); n += int((~k).sum()); d[o:o + kvar.nbytes] = kvar.tobytes(); lista['tr'] = ['i4', o, int(kvar.size)]
    skriv(p, h, bytes(d)); print(q, 'träd bort:', n)
