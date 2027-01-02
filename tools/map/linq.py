"""LINQ Promenade i Las Vegas: butikerna man kan gå in i och träden längs gågatan (med små buskar i samma låda). Husen ritas i src/world/linq.ts (LINQ_DORR har samma dörrar, linqTrad() samma träd; tests/linq.test.ts jämför).
Kör: python linq.py   (shops.py tar med butikerna av sig själv; träden ligger i kvarterets fil och måste läggas dit igen om kvarteret 0_-1 byggs om)"""
import json, os
from config import *
MARK = [11.96, 11.83, 11.68, 11.43, 11.11, 10.8, 10.53, 10.24, 9.9, 9.54, 9.24, 9.04, 8.89, 8.7, 8.43, 8.15, 7.88, 7.62, 7.4, 7.18, 6.88, 6.48]
def mark(x): i = max(0, min(len(MARK) - 2, int(x // 20))); return MARK[i] + (MARK[i + 1] - MARK[i]) * max(0, min(1, x / 20 - i))
# id, sort, namn, undertext, meny, (x, z, riktning), husets bredd och höjd, färger (vägg, skylt, bokstäver)
S = [('lqglass', 'diner', 'COLD SNAP CREAMERY', 'Ice cream', 'glass', (48.8, -302.1, 1), 19.8, 8.6, ('e6e0d4', '5fa8a0', 'fff8ec')),
     ('lqklader', 'klader', 'IRON & INDIGO', 'Clothing', None, (86.6, -304.8, 1), 29.1, 10.4, ('9a4e3a', '1f2a3c', 'f2dcb0')),
     ('lqarkad', 'arkad', 'KINGPIN ALLEY', 'Arcade', None, (146, -319.6, 1), 33.7, 13.4, ('7d4636', '1a1d28', '8fe0ff')),
     ('lqpizza', 'diner', 'FIREBRICK PIZZA', 'Pizza', 'pizza', (178, -318.1, 1), 39.8, 9.2, ('d6c8aa', '9a2f22', 'ffe9c4')),
     ('lqstripe', 'klader', 'STRIPE SUPPLY CO', 'Clothing', None, (136, -305.1, -1), 26.7, 8.8, ('8f4a38', '23272b', 'ffcf6a')),
     ('lqtatuering', 'tatuering', 'DESERT INK', 'Tattoo studio', None, (161, -305.1, -1), 24, 11, ('b9a382', '201c1e', 'ff6a4a')),
     ('lqgodis', 'diner', 'SUGAR DEPOT', 'Bakery', 'bageri', (190, -305.1, -1), 30, 8, ('dfe4e0', 'd8568a', 'fff4f0')),
     ('lqburgare', 'diner', 'GRIND HOUSE BURGERS', 'Burgers', 'burgare', (302, -319.6, 1), 51.1, 9.8, ('8c5440', '2a2a2c', 'ffc24a'))]
TRAD = [(30, -296), (70, -296.4), (98, -297.2), (124.5, -312.5), (153.5, -312.2), (169.5, -311.9), (212, -317), (236, -317.2), (258, -317), (284, -313.8), (313, -314), (332, -314.6), (350, -316)]
def butiker(): return [dict(id=i, kind=k, name=n, sub=s, w=round(min(16, b - 2.4), 1), h=h, col=list(c), street='The LINQ Promenade', y=round(mark(x), 2), door=[x, z, 0, nz, round(min(16, b - 2.4) + .5, 1)], **({'like': l} if l else {})) for i, k, n, s, l, (x, z, nz), b, h, c in S]


if __name__ == '__main__':
    import numpy as np
    from efterbygg import las, skriv, OUT
    J = json.load(open(f'{OUT}/shops.json')); J['shops'] = [s for s in J['shops'] if not s['id'].startswith('lq')] + butiker(); json.dump(J, open(f'{OUT}/shops.json', 'w'), separators=(',', ':'), ensure_ascii=False)
    p = f'{OUT}/c/0_-1.bin'; h, d = las(p); d = bytearray(d); _, o, n = h['a']['tr']; tr = np.frombuffer(bytes(d), '<i4', n, o).reshape(-1, 5); S_ = 50; x, z = tr[:, 1] / S_, tr[:, 2] / S_ - 500; tr = tr[~((x > 11) & (x < 380) & (z > -348) & (z < -286))]
    ny = [[2 if i % 3 else 10, round(a * S_), round((b + 500) * S_), 92 + i * 7 % 26, i * 4711 % 65536] for i, (a, b) in enumerate(TRAD)] + [[4, round((a + u) * S_), round((b + w + 500) * S_), 24 + (i * 5 + j * 7) % 12, (i * 37 + j * 911) % 65536] for i, (a, b) in enumerate(TRAD) for j, (u, w) in enumerate(((-.72, -.7), (.7, -.72), (-.7, .7), (.72, .7), (0, .8), (0, -.8)))]; tr = np.vstack([tr, np.array(ny, '<i4')]).astype('<i4')
    while len(d) % 4: d += b'\0'
    h['a']['tr'] = ['i4', len(d), int(tr.size)]; d += tr.tobytes(); skriv(p, h, bytes(d)); print(len(J['shops']), 'butiker', len(ny), 'träd')
