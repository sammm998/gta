"""Vilken stil, färg och takform varje hus i New York och Los Angeles får. Används av build.py när STAD=nyc eller la.
Kartan säger var huset står, dess form och höjd, ibland färg, material och våningar. Resten avgörs av stadsdelen: huset får en stil som är vanlig just där.
Finns RAW/lotter.parquet (byggår och hustyp per tomt, se fetch_lotter.py) används den i stället för gissningen."""
import hashlib, json, math, os
import numpy as np, shapely
from shapely import Polygon, Point
from shapely.geometry.polygon import orient
from config import *

from kanda import tabell; KAND = tabell(STAD)
J = json.load(open(os.path.join(ROOT, 'src', 'data', 'stilar.json'))); KUL = J['kulor']; STIL = J.get(STAD, []); SI = {s['id']: i for i, s in enumerate(STIL)}
RGB = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in KUL], float)
NAMN = dict(white='f2f0ea', black='1c1c1e', gray='8a8a88', grey='8a8a88', silver='b8bcc0', darkgray='6a6a6a', darkgrey='6a6a6a', lightgray='c8c8c6', lightgrey='c8c8c6', dimgray='606060', brown='6e4a34', red='8f3a2a', maroon='6a2a22', beige='d8c8a8', tan='c8ae88', yellow='d8bc6a', orange='b8703a', green='4a6a52', blue='4a6a8a', navy='28344e', pink='d8a898', gold='b89a50', bronze='7a5e3e', cream='e8dcc0', ivory='ece4d0', sandybrown='c89a68', sienna='94573a', saddlebrown='6e4426', wheat='dccaa0', lightblue='9ab4c4', darkblue='26344e', darkred='6e2a22', firebrick='8a3428', rosybrown='b08a82', teal='4a7472', darkgreen='34503e', lightgreen='a8c0a0', olive='6e6a3e', purple='5e466e')


def farg(s):
    """Kartans färg (namn eller #rrggbb) -> närmaste i vår färgkarta, annars None."""
    if not s: return None
    s = s.strip().lower().replace(' ', '').replace('_', ''); s = NAMN.get(s, s.lstrip('#'))
    if len(s) == 3: s = ''.join(c * 2 for c in s)
    try: v = np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)
    except ValueError: return None
    d = (RGB - v)[1:]; m = (RGB[1:, 0] + v[0]) / 2; return 1 + int(np.argmin((2 + m / 256) * d[:, 0] ** 2 + 4 * d[:, 1] ** 2 + (2 + (255 - m) / 256) * d[:, 2] ** 2))


# stadsdelar: namn -> hörn i (lat, lon). Första träffen gäller.
def Z(*p): return Polygon([ll2xz(b, a) for a, b in p])
OMR = dict(nyc=[
    ('fidi', Z((40.7000, -74.0190), (40.7000, -74.0050), (40.7085, -73.9985), (40.7130, -74.0030), (40.7150, -74.0140), (40.7110, -74.0190))),
    ('tribeca', Z((40.7130, -74.0170), (40.7110, -74.0055), (40.7185, -74.0015), (40.7260, -74.0070), (40.7260, -74.0115))),
    ('soho', Z((40.7185, -74.0060), (40.7185, -73.9975), (40.7290, -73.9905), (40.7290, -73.9980), (40.7265, -74.0060))),
    ('les', Z((40.7090, -74.0020), (40.7075, -73.9770), (40.7300, -73.9710), (40.7320, -73.9880), (40.7185, -73.9995))),
    ('village', Z((40.7260, -74.0115), (40.7285, -73.9920), (40.7345, -73.9905), (40.7420, -74.0090))),
    ('flatiron', Z((40.7345, -73.9990), (40.7345, -73.9870), (40.7480, -73.9830), (40.7500, -73.9905), (40.7440, -73.9990))),
    ('chelsea', Z((40.7400, -74.0100), (40.7420, -73.9970), (40.7500, -73.9905), (40.7580, -74.0040))),
    ('garment', Z((40.7485, -73.9960), (40.7480, -73.9850), (40.7560, -73.9850), (40.7590, -73.9925))),
    ('gramercy', Z((40.7300, -73.9880), (40.7270, -73.9720), (40.7480, -73.9680), (40.7510, -73.9800))),
    ('hudson', Z((40.7495, -74.0070), (40.7510, -73.9970), (40.7570, -73.9965), (40.7580, -74.0035))),
    ('midtown', Z((40.7480, -73.9870), (40.7480, -73.9740), (40.7530, -73.9665), (40.7625, -73.9615), (40.7690, -73.9810), (40.7630, -73.9885), (40.7560, -73.9905))),
    ('hells', Z((40.7560, -74.0030), (40.7570, -73.9905), (40.7690, -73.9830), (40.7730, -73.9930))),
    ('ues', Z((40.7600, -73.9600), (40.7640, -73.9730), (40.7980, -73.9490), (40.7850, -73.9380))),
    ('uws', Z((40.7690, -73.9820), (40.7730, -73.9950), (40.8110, -73.9680), (40.8000, -73.9580))),
    ('harlem', Z((40.7980, -73.9500), (40.7850, -73.9360), (40.8080, -73.9290), (40.8800, -73.9060), (40.8850, -73.9250), (40.8500, -73.9480), (40.8110, -73.9690), (40.8000, -73.9580))),
    ('roosevelt', Z((40.7490, -73.9620), (40.7480, -73.9590), (40.7730, -73.9400), (40.7735, -73.9430))),
    ('bkheights', Z((40.6880, -74.0070), (40.6850, -73.9890), (40.7000, -73.9860), (40.7060, -73.9920), (40.7010, -73.9990))),
    ('dtbk', Z((40.6860, -73.9900), (40.6830, -73.9760), (40.7000, -73.9790), (40.7000, -73.9880))),
    ('brownstone', Z((40.6550, -74.0100), (40.6550, -73.9200), (40.6900, -73.9200), (40.6970, -73.9600), (40.6900, -74.0050))),
    ('wburg', Z((40.6980, -73.9720), (40.7000, -73.9330), (40.7390, -73.9340), (40.7390, -73.9640), (40.7190, -73.9680))),
    ('lic', Z((40.7390, -73.9640), (40.7390, -73.9380), (40.7560, -73.9330), (40.7600, -73.9520))),
    ('astoria', Z((40.7560, -73.9500), (40.7480, -73.9100), (40.7900, -73.8900), (40.7930, -73.9200))),
    ('nj', Z((40.6400, -74.0700), (40.6900, -74.0310), (40.7600, -74.0170), (40.8900, -73.9500), (40.8900, -74.1000), (40.6400, -74.1000))),
    ('bronx', Z((40.7950, -73.9290), (40.8080, -73.9320), (40.8850, -73.9080), (40.8900, -73.8400), (40.8000, -73.8400))),
    ('queens', Z((40.6400, -73.9200), (40.7560, -73.9330), (40.7900, -73.8900), (40.8000, -73.8300), (40.6400, -73.8300))),
], la=[
    ('bunker', Z((34.0610, -118.2570), (34.0540, -118.2450), (34.0440, -118.2560), (34.0400, -118.2700), (34.0520, -118.2660))),
    ('historic', Z((34.0540, -118.2470), (34.0500, -118.2400), (34.0340, -118.2540), (34.0390, -118.2620), (34.0440, -118.2560))),
    ('arts', Z((34.0540, -118.2400), (34.0500, -118.2260), (34.0200, -118.2280), (34.0260, -118.2520), (34.0400, -118.2480))),
    ('southpark', Z((34.0480, -118.2720), (34.0390, -118.2590), (34.0330, -118.2680), (34.0400, -118.2800))),
    ('hollywood', Z((34.1060, -118.3500), (34.1060, -118.3050), (34.0930, -118.3050), (34.0930, -118.3500))),
    ('hills', Z((34.1700, -118.4900), (34.1700, -118.2850), (34.1070, -118.2850), (34.1060, -118.3500), (34.0980, -118.3900), (34.0800, -118.4200), (34.0750, -118.4900))),
    ('weho', Z((34.0980, -118.3950), (34.0980, -118.3440), (34.0760, -118.3440), (34.0760, -118.3950))),
    ('beverly', Z((34.0950, -118.4150), (34.0800, -118.3900), (34.0560, -118.3900), (34.0560, -118.4180), (34.0750, -118.4250))),
    ('century', Z((34.0640, -118.4220), (34.0640, -118.4080), (34.0500, -118.4080), (34.0500, -118.4220))),
    ('wilshire', Z((34.0680, -118.3700), (34.0680, -118.2750), (34.0550, -118.2750), (34.0550, -118.3700))),
    ('ktown', Z((34.0760, -118.3150), (34.0760, -118.2750), (34.0450, -118.2750), (34.0450, -118.3150))),
    ('samo', Z((34.0500, -118.5200), (34.0350, -118.4600), (33.9950, -118.4750), (34.0150, -118.5050))),
    ('venice', Z((34.0050, -118.4900), (34.0000, -118.4500), (33.9700, -118.4400), (33.9700, -118.4700))),
    ('lax', Z((33.9620, -118.4400), (33.9620, -118.3650), (33.9250, -118.3650), (33.9250, -118.4400))),
    ('vernon', Z((34.0200, -118.2500), (34.0200, -118.1900), (33.9750, -118.1900), (33.9750, -118.2500))),
    ('silver', Z((34.1100, -118.3000), (34.1100, -118.2200), (34.0620, -118.2400), (34.0760, -118.2900))),
    ('south', Z((34.0350, -118.3500), (34.0350, -118.2300), (33.9000, -118.2300), (33.9000, -118.3500))),
])[STAD] if STAD != 'vegas' else []
_T = shapely.STRtree([p for _, p in OMR]) if OMR else None


def omrade(x, z):
    k = _T.query(Point(x, z), predicate='intersects') if _T is not None else []
    return OMR[min(k)][0] if len(k) else ''


_BR = None
def kulle(dem, x, z):
    """Står huset på en kulle? Antingen lutar marken under det, eller så lutar det åt nästan alla håll runt om (åsens krön är plant men omgivet av branter)."""
    return brant(dem, x, z) > .12 or sum(brant(dem, x + 65 * math.cos(a * math.pi / 4), z + 65 * math.sin(a * math.pi / 4)) > .12 for a in range(8)) >= 5
def brant(dem, x, z):
    """Hur mycket marken lutar här, utjämnat över 50 m (0,12 = 12 %)."""
    global _BR
    while hasattr(dem, 'd'): dem = dem.d   # LotDem ligger utanpå höjddatan
    if _BR is None:
        from scipy.ndimage import uniform_filter; gz, gx = np.gradient(dem.g.astype(np.float32), 10.0); _BR = uniform_filter(np.hypot(gx, gz), 5)
    return float(_BR[min(max(int((z - dem.z0) / 10), 0), _BR.shape[0] - 1), min(max(int((x - dem.x0) / 10), 0), _BR.shape[1] - 1)])


def pick(r, L):
    """Väljer ur [(vikt, stil), …] med slumptalet r (0–1)."""
    s = sum(w for w, _ in L) * r
    for w, v in L:
        s -= w
        if s <= 0: return v
    return L[-1][1]


GAMMAL = ('fidi', 'tribeca', 'soho', 'les', 'village', 'flatiron', 'chelsea', 'garment', 'gramercy', 'hells', 'ues', 'uws', 'harlem', 'midtown', 'hudson')
SKOLA = ('school', 'university', 'college', 'hospital', 'library', 'kindergarten', 'fire_station', 'police', 'public', 'post_office', 'dormitory')
KYRKA = ('church', 'cathedral', 'synagogue', 'mosque', 'chapel', 'temple', 'monastery', 'convent', 'religious')
PAMPIG = ('government', 'civic', 'museum', 'courthouse', 'train_station', 'transportation', 'theatre', 'monument', 'triumphal_arch')
LAGER = ('industrial', 'warehouse', 'factory', 'manufacture', 'hangar', 'storage_tank', 'brewery')


def nyc(b, a, h, q, om, r, fri, ar, kl):
    """b = kartans rad, a = yta, h = höjd, q = hur mycket av sin omslutande form huset fyller, om = stadsdel, r = slump, fri = står fritt, ar = byggår eller 0, kl = tomtens hustyp eller ''."""
    c = b[3]; mat = (b[12] or '').lower() if len(b) > 12 else ''; mh = om in GAMMAL; R = r()
    if c in ('garage', 'garages', 'shed', 'carport') or a < 32: return 'laghus'
    if c == 'parking' or kl[:1] == 'G' and h > 9 and a > 500: return 'pdack'
    if c in KYRKA or kl[:1] == 'M': return 'kyrka' if a > 180 else 'radhus'
    if c in PAMPIG or kl[:1] in ('P', 'Y') and a > 900: return 'monument'
    if h > 150: return 'terrass' if ar and ar < 1945 else 'glas' if ar > 1990 or mat == 'glass' else pick(R, [(26, 'terrass'), (30, 'stalglas'), (34, 'glas'), (10, 'granit')]) if not ar else pick(R, [(6, 'stalglas'), (3, 'granit')])
    if mat == 'glass': return 'glas' if R < .6 else 'stalglas'
    if c in SKOLA or kl[:1] in ('W', 'I'): return 'institution' if h < 50 else 'efterkrig'
    if c in LAGER or kl[:1] in ('E', 'F'): return 'magasin' if h > 7.5 or a < 2500 else 'plat'
    if ar and kl:
        k = kl[0]; bost = k in 'ABCDRS' and kl not in ('RB', 'RC', 'RK')
        if k in 'AB' or bost and h < 13 and a < 260: return ('brunsten' if ar < 1915 and om in ('brownstone', 'bkheights', 'harlem', 'uws', 'ues', 'village', 'gramercy', 'dtbk') and R < .72 else 'trahus' if om in ('wburg', 'queens', 'astoria', 'bronx', 'nj', 'lic', '') and R < .55 else 'radhus') if ar < 1990 else 'nybygge'
        if k == 'C': return 'hyreshus' if ar < 1940 else 'laghus' if h < 11 else 'efterkrig'
        if bost and kl != 'RM': return 'nybygge' if ar > 1995 and h < 60 else 'glas' if ar > 1995 else ('kommunal' if q < .74 and fri else 'efterkrig') if ar > 1945 else 'lagenhet20' if h > 19 else 'hyreshus'
        if k == 'L' or k == 'O' and ar < 1920 and om in ('soho', 'tribeca', 'flatiron', 'garment', 'chelsea'): return 'loft'
        if k in 'OH' or kl in ('RB', 'RC'): return ('palats' if om == 'fidi' and h < 90 else 'terrass' if h > 30 else 'loft') if ar < 1945 else pick(R, [(5, 'stalglas'), (2, 'granit'), (2, 'efterkrig')]) if ar < 1988 else 'glas' if h > 20 else 'nybygge'
        if k in 'KJ': return 'laghus' if h < 13 else 'loft'
    if h > 75:
        if om in ('fidi', 'midtown', 'garment', 'hudson', 'flatiron', 'dtbk', 'lic'): return pick(R, {'fidi': [(40, 'terrass'), (28, 'stalglas'), (22, 'glas'), (10, 'granit')], 'midtown': [(30, 'terrass'), (34, 'stalglas'), (22, 'glas'), (14, 'granit')], 'garment': [(62, 'terrass'), (14, 'stalglas'), (24, 'glas')], 'hudson': [(80, 'glas'), (20, 'nybygge')], 'flatiron': [(60, 'terrass'), (40, 'glas')], 'dtbk': [(70, 'glas'), (30, 'nybygge')], 'lic': [(75, 'glas'), (25, 'nybygge')]}[om])
        return pick(R, [(34, 'efterkrig'), (22, 'lagenhet20'), (30, 'glas'), (14, 'nybygge')])
    if q < .72 and fri and 17 < h < 75 and om not in ('midtown', 'fidi', 'garment', 'soho', 'tribeca', 'flatiron') and a > 350: return 'kommunal'
    if h > 30:
        if om in ('soho', 'tribeca'): return pick(R, [(40, 'gjutjarn'), (26, 'loft'), (20, 'palats'), (14, 'nybygge')])
        if om in ('flatiron', 'garment', 'chelsea'): return pick(R, [(34, 'loft'), (26, 'terrass'), (26, 'palats'), (14, 'nybygge')])
        if om == 'fidi': return pick(R, [(52, 'palats'), (24, 'terrass'), (14, 'stalglas'), (10, 'granit')])
        if om == 'midtown': return pick(R, [(36, 'terrass'), (28, 'palats'), (16, 'stalglas'), (8, 'granit'), (12, 'lagenhet20')])
        if om in ('lic', 'dtbk', 'wburg', 'hudson', 'nj'): return pick(R, [(40, 'nybygge'), (26, 'glas'), (20, 'magasin'), (14, 'efterkrig')])
        return pick(R, [(60, 'lagenhet20'), (28, 'efterkrig'), (12, 'nybygge')])
    if om in ('soho', 'tribeca') and h > 11: return pick(R, [(56, 'gjutjarn'), (24, 'loft'), (14, 'hyreshus'), (6, 'nybygge')])
    if om == 'fidi' and h > 11 and a > 170: return pick(R, [(58, 'palats'), (16, 'loft'), (14, 'hyreshus'), (12, 'terrass')])
    if om == 'midtown' and h > 11 and a > 170: return pick(R, [(40, 'palats'), (24, 'loft'), (24, 'hyreshus'), (12, 'nybygge')])
    if om in ('flatiron', 'garment', 'chelsea') and h > 11 and a > 170: return pick(R, [(44, 'loft'), (28, 'hyreshus'), (18, 'palats'), (10, 'nybygge')])
    if not mh and a < 170 and h < 12.5 and (fri or om in ('wburg', 'queens', 'nj', 'astoria', 'bronx', '')): return pick(R, [(62, 'trahus'), (38, 'radhus')] if fri else [(40, 'trahus'), (60, 'radhus')])
    if h <= 17 and a < 260:
        if om in ('brownstone', 'bkheights', 'harlem', 'uws', 'ues', 'village', 'gramercy', 'dtbk', 'chelsea', 'hells', 'nj'): return pick(R, [(58, 'brunsten'), (30, 'radhus'), (12, 'hyreshus')] if om not in ('village', 'hells', 'nj', 'chelsea') else [(24, 'brunsten'), (50, 'radhus'), (26, 'hyreshus')])
        return 'radhus' if h < 11.5 else 'hyreshus'
    if h > 13: return pick(R, [(82, 'hyreshus'), (18, 'lagenhet20')] if a < 900 else [(34, 'hyreshus'), (52, 'lagenhet20'), (14, 'nybygge')])
    if a > 1800: return 'magasin' if h > 7 else 'plat' if R < .3 else 'laghus'
    return 'laghus'


def la(b, a, h, q, om, r, fri, ar, kl):
    c = b[3]; mat = (b[12] or '').lower() if len(b) > 12 else ''; R = r(); hus = c in ('house', 'detached', 'bungalow', 'semidetached_house', 'residential') or not c and (a < 330 and h < 9 or om == 'hills' and a < 650 and h < 12)
    if c == 'parking': return 'pdack'
    if c in KYRKA: return 'kyrka'
    if c in PAMPIG: return 'monument'
    if h > 60: return ('gammalt' if om == 'historic' else pick(R, [(46, 'glas'), (30, 'granit'), (24, 'wilshire')])) if mat != 'glass' else 'glas'
    if c in SKOLA: return 'institution'
    if c in LAGER: return 'magasin' if h > 7 or R < .6 else 'plat'
    if c in ('garage', 'garages', 'shed', 'carport') or a < 34: return 'bungalow'
    if ar:
        if hus and a < 700: return 'nybygge' if ar > 2005 and h > 6 else 'spansk' if 1918 < ar < 1942 and R < .62 else 'bungalow'
        if h > 24: return 'gammalt' if ar < 1942 else 'wilshire' if ar < 1988 else 'glas' if h > 40 else 'nybygge'
        if ar > 1998 and c in ('apartments', 'residential', 'commercial', 'office', 'retail', None): return 'nybygge'
        if ar < 1935 and om in ('historic', 'arts', 'hollywood', 'ktown', 'wilshire', 'southpark'): return 'gammalt' if h > 12 else 'tegelhus'
    if om == 'historic' and h > 11: return pick(R, [(78, 'gammalt'), (12, 'tegelhus'), (10, 'nybygge')])
    if om == 'arts': return pick(R, [(50, 'magasin'), (34, 'tegelhus'), (16, 'plat')]) if h < 16 else pick(R, [(50, 'gammalt'), (50, 'nybygge')])
    if om == 'vernon' and a > 300: return pick(R, [(62, 'magasin'), (38, 'plat')])
    if hus and a < 900: return pick(R, {'hills': [(40, 'spansk'), (30, 'bungalow'), (30, 'nybygge')], 'beverly': [(52, 'spansk'), (28, 'bungalow'), (20, 'nybygge')], 'venice': [(56, 'bungalow'), (32, 'nybygge'), (12, 'spansk')], 'samo': [(46, 'bungalow'), (30, 'spansk'), (24, 'nybygge')], 'silver': [(56, 'bungalow'), (38, 'spansk'), (6, 'nybygge')]}.get(om, [(66, 'bungalow'), (32, 'spansk'), (2, 'nybygge')]))
    if c == 'hotel' or h > 24: return pick(R, [(36, 'hyreshotell'), (34, 'wilshire'), (18, 'gammalt'), (12, 'nybygge')])
    if c == 'office' or h > 15: return pick(R, [(44, 'wilshire'), (30, 'nybygge'), (26, 'hyreshotell')])
    if c in ('apartments', 'dormitory') or (not c and h > 6.5 and 260 < a < 2200): return pick(R, [(62, 'stuckatur'), (20, 'spansk'), (18, 'nybygge')] if om not in ('ktown', 'hollywood', 'wilshire') else [(48, 'stuckatur'), (18, 'spansk'), (14, 'tegelhus'), (20, 'nybygge')])
    if a > 2600: return 'magasin' if R < .5 else 'stuckatur'
    return pick(R, [(60, 'stuckatur'), (22, 'tegelhus'), (18, 'magasin')])


TAK = {'flat': 0, 'hipped': 1, 'pyramidal': 1, 'gabled': 2, 'saltbox': 2, 'gambrel': 2, 'dome': 3, 'onion': 3, 'round': 3, 'cone': 1, 'skillion': 4, 'half-hipped': 1, 'half_hipped': 1, 'mansard': 5}
STD_H = dict(garage=2.9, garages=2.9, shed=2.6, house=5.2, detached=5.2, residential=7.5, apartments=9.5, terrace=9, retail=5.4, commercial=5.6, office=12, industrial=7.5, warehouse=8, school=9, church=11, hotel=18, roof=4.2, parking=10)


def hus(D, bg, bi, R, rel, lo, dem, over):
    """Skriver hb (15 heltal per hus) och hv (hörn). Se world/stadshus.ts för fälten."""
    hb, hv = [], []; G = [b[10] for b in bg]; T = shapely.STRtree(G) if G else None
    for b, k in zip(bg, bi):
        if b[0] in D.hot or (b[13] if len(b) > 13 else None) in D.hot: continue
        g = b[10]; part = len(b) > 13 and bool(b[13])
        if not part and b[8]: continue   # ritas av sina delar
        for p in ([g] if g.geom_type == 'Polygon' else list(getattr(g, 'geoms', []))):
            if p.geom_type != 'Polygon': continue
            c = p.centroid
            if not R.contains(c) or p.area < 7: continue
            s = int(hashlib.md5((b[13] if part else b[0]).encode()).hexdigest()[:8], 16); rr = np.random.default_rng(s); r = lambda: float(rr.random())
            p = orient(p.simplify(.12 if p.area < 900 else .09), 1.0); a = p.area
            if p.is_empty or not p.is_valid or p.geom_type != 'Polygon': continue
            fl = b[5] or 0; mh = b[6] or 0; h = b[4] or 0
            if not h: h = fl * 3.25 + 1 if fl else STD_H.get(b[3], 0) or ((9.5 if a < 260 else 8) if STAD == 'nyc' else 4.8 if a < 330 else 6.2)
            form, _, vad = (b[7] or '').partition('@'); tak = TAK.get(form, 0); lut = (int(float(vad)) % 360 + 1) * 8 if vad else 0; rh = b[14] if len(b) > 14 and b[14] else 0
            lg = 0
            if not part and h < 40:   # kartans höjd är räknad från medelhöjden runt huset, men i spelet från den högsta marken: på en slänt blev husen annars flera våningar för höga
                m = [float(dem(q.x, q.y)) for q in (p.exterior.interpolate(t, normalized=True) for t in np.arange(0, 1, 1 / 16))]; lg = max(m) - min(m); d_ = max(m) - sum(m) / len(m)
                if d_ > .5: h = max(min(h, 3.1), h - d_)
            if h - mh < .4 or h > 600: continue
            if mh > 0 and not part: mh = 0        # lösa hus med lägsta höjd skulle sväva
            om = omrade(c.x, c.y)
            if STAD == 'la' and om in ('', 'silver', 'weho', 'hollywood', 'samo') and kulle(dem, c.x, c.y): om = 'hills'   # villorna på kullarna
            if om == 'hills' and not part and a < 620 and h > 9.6: h = 6.1 + 3.4 * (s % 997) / 997; fl = 0   # kartans höjd är mätt från dalens botten: villor på 230 m² blev torn på 28 m. Reglerna i Los Angeles tillåter högst ungefär tre våningar på en slänt
            if STAD == 'nyc' and not part and a < 42 and not b[4] and not fl and om in GAMMAL: continue   # vaktkurer och kiosker på Manhattan: blir annars små tegelhus mitt på gatan
            q = a / max(p.minimum_rotated_rectangle.area, 1); hx = h
            if part: hx, a2 = b[15]                # stilen väljs efter hela huset, inte delen
            else: a2 = a
            fri = part or not len(T.query(p.buffer(1.2), predicate='intersects')) > 1
            ar, kl = D.lott(c.x, c.y, b) if getattr(D, 'lott', None) else (0, '')
            st = globals()[STAD](b, a2, hx, q, om, r, fri, ar, kl)
            if b[3] in ('roof', 'canopy', 'carport', 'shelter') and not part: st = 'laghus' if 'laghus' in SI else 'stuckatur'; mh = max(mh, h - .5) if h > 2.6 else 0
            kd = KAND.get(b[1] or '') if h > 12 or a > 900 else None   # kända hus: rätt material och färg
            if kd: st = kd[0]
            S = STIL[SI[st]]; K = S['kul']; f = farg(b[11] if len(b) > 11 else None); fv = K[int(r() * r() * len(K) * .999)] if K and r() > .12 else K[int(r() * len(K))] if K else 0
            if kd: f = farg(kd[1])
            if f is not None: fv = f
            if st in ('trahus', 'bungalow', 'spansk') and not b[7] and (fri or STAD == 'la'): tak = (1 if r() < .45 else 2) if q > .55 and (STAD == 'la' or a < 150) and a < 900 else 0
            tf = farg(b[16] if len(b) > 16 else None)
            if tak in (3, 5) and a > 6000: tak = 0
            rs = [np.asarray(x.coords)[:-1] for x in [p.exterior, *p.interiors]][:5]; rs = [x for x in rs if len(x) > 2]
            fla = (1 if part else 0) | (2 if over(c, p) else 0) | (4 if fri else 0) | (8 if part and len(b) > 17 and mh > 2 else 0)
            hb.append([SI[st], fv, s & 255, round(h * 10), round(mh * 10), tak + (lut if tak == 4 else 0), round(rh * 10), 255 if tf is None else tf, fla, len(rs), *[len(x) for x in rs], *([0] * (5 - len(rs)))])
            for x in rs: hv.append(rel(x))
    return hb, hv
