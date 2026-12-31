"""Huvudmått till hattar, kepsar och glasögon: python tools/assets/heads.py  ->  src/gfx/heads.ts. Kör om när en figur har byggts om."""
import gzip, json, glob, os, numpy as np
T = dict(f4=np.float32, u1=np.uint8, u2=np.uint16, u4=np.uint32, i1=np.int8); rows = []
for f in sorted(glob.glob('data/cache/human/*.bin')):
    b = gzip.open(f).read(); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); a = {k: np.frombuffer(b, T[t], c, 4 + n + q) for k, (t, q, c) in h['a'].items()}
    J = a['B'].reshape(-1, 3); q = a['P'].reshape(-1, 3) - J[h['bones'].index('head')]; s = q[abs(q[:, 1] - .108) < .012]; e = q[a['R'] == 5]
    z0, z1 = np.quantile(s[:, 2], [.012, .988]); v = [np.quantile(abs(s[:, 0]), .988), (z0 + z1) / 2, (z1 - z0) / 2, q[:, 1].max(), (e[:, 1].min() + e[:, 1].max()) / 2, e[:, 2].max(), abs(e[:, 0]).mean()]
    rows.append(f"  {os.path.basename(f)[:-4]}: [{', '.join(str(round(float(x), 4)) for x in v)}],")
open('src/gfx/heads.ts', 'w').write('''/** Huvudmått per figur, räknat från huvudbenet: halv bredd, mitt och halvt djup vid pannan (med hår), hjässans höjd, ögonens höjd, framkant och halva avstånd. Skapad av tools/assets/heads.py. */
export type Head = [number, number, number, number, number, number, number];
export const HEAD: Record<string, Head> = {
''' + '\n'.join(rows) + '''
};
''')
