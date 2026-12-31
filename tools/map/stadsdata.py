"""Småfiler som varje stad måste ha innan spelet kan starta där. Skapar tomma där inget annat skript har skrivit något ännu.
Kör: STAD=nyc python tools/map/stadsdata.py  (efter build.py)"""
import gzip, json, os
from config import OUT, STAD
assert STAD != 'vegas', 'Las Vegas har egna skript'
TOM = {'city.json': dict(gantry=[], fuel=[], bill=[]), 'streets.json': dict(n=[], c={}, v=[]), 'hotels.json': dict(hotels=[], landmarks=[]), 'shops.json': dict(shops=[]), 'homes.json': dict(homes=[]),
       'aero.json': dict(stands=[], run=[], taxi=[], pads=[], piers=[]), 'airport.json': dict(bridges=[], jets=[], routes=[], land=[], start=[]), 'rail.json': dict(lines=[], murals=[]), 'auto.json': dict(n=0, chains=[], streets=[]), 'walk/lista.json': []}
os.makedirs(f'{OUT}/walk', exist_ok=True); os.makedirs(f'{OUT}/x', exist_ok=True)
for f, v in TOM.items():
    if not os.path.exists(f'{OUT}/{f}'): json.dump(v, open(f'{OUT}/{f}', 'w'), separators=(',', ':')); print('tom', f)
for f in ('auto.bin', 'lamps.bin'):
    if not os.path.exists(f'{OUT}/{f}'): open(f'{OUT}/{f}', 'wb').write(gzip.compress(b'', 9, mtime=0)); print('tom', f)
