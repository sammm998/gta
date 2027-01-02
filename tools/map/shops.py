"""Väljer riktiga hus i kartan till spelets butiker och skriver public/world/shops.json.

Varje butik får ett hus med en rak fasad mot en gata, fri väg framför dörren och inget hotell i närheten av dörren.
  python tools/map/shops.py
"""
import json, math, os, pickle
import numpy as np, shapely
from shapely import LineString, Point, STRtree
from shapely.geometry.polygon import orient
from config import *
from build import CACHE, polys

OUT = os.path.join(ROOT, 'public', 'world')
XZ = lambda x, z: ('xz', x, z)
# typ, namn, underrubrik, mittpunkt för sökningen (lon, lat), bredd inne, färg (vägg, skylt, bokstäver)
S = [
    ('klader', 'CRIMSON THREAD', 'Clothing', (-115.1697, 36.1075), 15, ('2a2426', '8c1f2c', 'ffe9d6')),
    ('klader', 'MARLOW & FINCH', 'Clothing', (-115.1420, 36.1690), 15, ('e6dccb', '24332c', 'f2d9a0')),
    ('klader', 'SAINT IVORY', 'Clothing', (-115.2090, 36.1260), 15, ('efe9dd', '1f2430', 'ffffff')),
    ('klader', 'WILDCARD TEES', 'Clothing', (-115.1630, 36.1290), 15, ('d9a441', '1d1f26', 'ffcf50')),
    ('mat', 'PALM ROW GROCER', 'Food and drinks', (-115.1660, 36.1155), 18, ('e9e2d2', '1f5a3a', 'fff6dc')),
    ('mat', 'MESA MARKET', 'Food and drinks', (-115.1480, 36.1640), 18, ('dcc7a4', '9c3d1c', 'fff0d8')),
    ('mat', 'BIG SKY MARKET', 'Food and drinks', (-115.2950, 36.1590), 18, ('e4ded0', '1d4a72', 'ffffff')),
    ('mat', 'OASIS MARKET', 'Food and drinks', (-115.0650, 36.0300), 18, ('e6dcc6', '14605a', 'fff6dc')),
    ('diner', "DUSTY'S DINER", 'Restaurant', (-115.1668, 36.1035), 16, ('d8d4cc', 'b3242c', 'fff3dc')),
    ('diner', 'LUCKY LANTERN NOODLE', 'Restaurant', (-115.1950, 36.1262), 16, ('3a1a16', 'b3261c', 'ffd27a')),
    ('diner', 'MIDNIGHT DONUTS', 'Café', (-115.1560, 36.1500), 16, ('f0d7d9', '7a2a5a', 'ffd9ea')),
    ('elektronik', 'VERTEX ELECTRONICS', 'Electronics', (-115.1720, 36.1240), 16, ('24282e', '0f3a5c', 'bfe6ff')),
    ('elektronik', 'SPARROW MOBILE', 'Electronics', (-115.1400, 36.1160), 16, ('dfe3e4', '1c5f7a', 'ffffff')),
    ('elektronik', 'NOVA WATT', 'Electronics', (-115.2430, 36.1440), 16, ('d5d2ca', '3a2c6a', 'e6dcff')),
    ('inredning', 'CASA VERDE', 'Home decor', (-115.1590, 36.1210), 17, ('dcd2bd', '2c4a2c', 'f0ead0')),
    ('inredning', 'HARROW & SONS', 'Home decor', (-115.1540, 36.1585), 17, ('8c5a42', '23262b', 'f2dfb8')),
    ('frisor', 'HIGH NOON BARBER', 'Hair salon', (-115.1625, 36.1100), 12, ('e8e2d6', '7c1d24', 'fff3dc')),
    ('frisor', 'LUMEN BEAUTY', 'Hair salon', (-115.1390, 36.1665), 12, ('ead9d6', '4a2440', 'ffd9ea')),
    ('bil', 'VOLTERRA AUTO', 'Car dealer', (-115.1830, 36.1180), 27, ('20242a', '101317', 'ffffff')),
    ('bil', 'KINGSNAKE MOTORS', 'Car dealer', (-115.2430, 36.1590), 27, ('e2ddd2', '7a1a14', 'ffe9c9')),
    ('verkstad', 'DRY CREEK GARAGE', 'Repairs and paint', (-115.1810, 36.1110), 15, ('b9b1a1', '23425a', 'fff0d0')),
    ('verkstad', 'EL CAMINO TIRES', 'Repairs and paint', (-115.1300, 36.1700), 15, ('c9a86a', '7c2a16', 'fff0d0')),
    ('garage', 'VOSS GARAGE', 'Your garage', (-115.1775, 36.1130), 24, ('9b9489', '2a3a3c', 'e8c27a')),
    ('vapen', 'IRON MESA GUNS', 'Guns and shooting range', (-115.1830, 36.1080), 17, ('3a342c', '14130f', 'f0c26a')),
    ('vapen', 'SILVER SPUR ARMORY', 'Guns and shooting range', (-115.1610, 36.1420), 17, ('b7a487', '2b2f33', 'f4e6c4')),
    ('vapen', 'LONGHORN RANGE', 'Guns and shooting range', (-115.1330, 36.1720), 17, ('6e3b26', '1c1a18', 'ffd9a0')),
    # --- längs the Strip: mitt = (x, z) i meter i spelets kartmått. Sista rutan: utseende och meny (src/game/goods.ts)
    ('juvel', 'AURUM & ASH', 'Jewelry', XZ(-33, -105), 13, ('1c1a1e', '2a2228', 'f0cf8a')),
    ('klader', 'OBSIDIAN ROW', 'Clothing', XZ(-33, -105), 14, ('26262a', '101014', 'f4f0ea')),
    ('diner', 'COPPER KETTLE COFFEE', 'Café', XZ(-59, -105), 14, ('d9c7ae', '6b3a1e', 'ffe9c9'), 'kaffe'),
    ('diner', 'SLICE OF SIN PIZZA', 'Restaurant', XZ(22, 1330), 16, ('e4d6bf', 'a3201c', 'fff3dc'), 'pizza'),
    ('arkad', 'PIXEL PALACE', 'Arcade', XZ(22, 1330), 16, ('1a1b2e', '3a1f6a', '8ff0ff')),
    ('klader', 'DESERT SOLE', 'Clothing and shoes', XZ(22, 1330), 14, ('d8cbb4', 'b5532a', 'fff3dc')),
    ('mat', 'STRIP STOP MARKET', 'Food and drinks', XZ(22, 1330), 17, ('e8e4da', '16538a', 'ffffff')),
    ('elektronik', 'GIGAVOLT', 'Electronics', XZ(22, 1330), 15, ('22262c', '5a7a10', 'eaffb0')),
    ('klubb', 'VELVET ECLIPSE', 'Nightclub', XZ(50, 691), 22, ('15121c', '3a0f3a', 'ff7ad9')),
    ('diner', 'BLUE AGAVE TACOS', 'Restaurant', XZ(50, 691), 16, ('e9d3a8', '1c6f78', 'fff0c9'), 'taco'),
    ('klader', 'LAST CALL TEES', 'Clothing', XZ(96, 649), 14, ('d2a24a', '1d1f26', 'ffcf50')),
    ('bil', 'APEX EXOTICS', 'Supercar dealer', XZ(40, 1376), 27, ('17181c', '0c0d10', 'ffffff'), 'lux'),
    ('vapen', 'SIX SHOOTER SUPPLY', 'Guns and shooting range', XZ(42, 1215), 17, ('4a3a2a', '191512', 'f0c26a')),
    ('diner', 'KOI GARDEN SUSHI', 'Restaurant', XZ(-80, 925), 16, ('26221f', '7a1c1c', 'ffe2b0'), 'sushi'),
    ('juvel', 'NORTHERN STAR JEWELERS', 'Jewelry', XZ(18, 1119), 13, ('e6e0d6', '1f2b4a', 'f4e2b0')),
    ('klader', 'NEON & LACE', 'Clothing', XZ(18, 1119), 14, ('2c2430', '8a1f5c', 'ffd9ef')),
    ('mat', 'SOUTH STRIP DRUGS', 'Pharmacy and food', XZ(42, 2724), 17, ('ece8de', '9c1f1f', 'ffffff')),
    ('diner', 'SMOKE & EMBER BBQ', 'Restaurant', XZ(42, 2724), 16, ('6a3a24', '221814', 'ffc27a'), 'bbq'),
    ('klader', 'RODEO ROSE WESTERN', 'Clothing', XZ(42, 2724), 14, ('b98a56', '4a1c1c', 'ffe2b0')),
    ('frisor', 'RAZOR & RYE', 'Hair salon', XZ(66, 2702), 12, ('dcd6ca', '23303a', 'f4e6c4')),
    ('pant', 'LUCKY HORSE PAWN', 'Pawn shop', XZ(-52, 3271), 14, ('c9a86a', '1f5a3a', 'fff0a8')),
    ('vapen', 'WELCOME GUNS & AMMO', 'Guns and shooting range', XZ(45, 3373), 17, ('8a7a62', '2a2f2a', 'f4e6c4')),
    ('diner', 'FROSTY PEAK ICE CREAM', 'Ice cream', XZ(737, -1927), 15, ('f0e2e6', '2c7a9a', 'ffffff'), 'glass'),
    ('klader', 'PARADISE THREADS', 'Clothing', XZ(737, -1927), 14, ('e4d4be', '1c6a5a', 'fff3dc')),
    ('elektronik', 'ORBIT ELECTRONICS', 'Electronics', XZ(1024, -2595), 15, ('2a2c34', '1f3f8a', 'cfe2ff')),
    ('diner', 'NEON SKILLET BURGERS', 'Restaurant', XZ(906, -2336), 16, ('dcd8ce', 'a81f24', 'fff3dc'), 'burgare'),
    ('mat', 'NIGHT OWL MARKET', 'Food and drinks', XZ(1415, -3289), 17, ('e2dcc8', '2a2a5a', 'ffe27a')),
    ('vapen', 'NORTH STRIP ARMS', 'Guns and shooting range', XZ(1363, -3303), 17, ('5a4a3a', '1a1c1e', 'f4e6c4')),
    ('gym', 'IRON PALM GYM', 'Gym', XZ(1363, -3303), 18, ('3a3d42', '8a1a14', 'ffffff')),
    ('frisor', 'NEON FADE', 'Hair salon', XZ(1303, -3269), 12, ('23242a', '1c5f7a', 'a8f0ff')),
    ('bank', 'SAGEBRUSH BANK', 'Bank', XZ(1471, -3332), 16, ('c9c0ae', '23422f', 'f4e8c0')),
    ('kapell', 'LITTLE ROSE CHAPEL', 'Wedding chapel', XZ(1654, -3650), 14, ('f2ece2', '8a4a5a', 'fff6f0')),
    ('kapell', 'DESERT MOON CHAPEL', 'Wedding chapel', XZ(2117, -4556), 14, ('ece6da', '4a5a7a', 'fff6e0')),
    ('pant', 'GOLD RUSH PAWN', 'Pawn shop', XZ(2058, -4440), 14, ('b98f4a', '7a1f14', 'ffe27a')),
    ('diner', 'BONNEVILLE GRILL', 'Restaurant', XZ(2468, -5218), 15, ('d0c4ae', '22403a', 'ffeec8'), 'burgare'),
    # --- centrum
    ('klader', 'CASINO CENTER VINTAGE', 'Clothing', (-115.1420, 36.1685), 14, ('c2a88a', '5a2a4a', 'ffe2b0')),
    ('juvel', 'SILVER LODE JEWELRY', 'Jewelry', (-115.1435, 36.1690), 13, ('d6d0c4', '3a2c4a', 'f4e2b0')),
    ('diner', 'EAST SIDE PIZZA', 'Restaurant', (-115.1385, 36.1675), 16, ('d8c8ae', '1f5a3a', 'fff3dc'), 'pizza'),
    ('klubb', 'THE UNDERTOW', 'Nightclub', (-115.1395, 36.1680), 22, ('14161c', '0f3a5a', '7ae0ff')),
    ('arkad', 'TOKEN TEMPLE', 'Arcade', (-115.1405, 36.1665), 16, ('2a1c2e', '7a2a1a', 'ffcf6a')),
    ('vapen', 'OLD TOWN FIREARMS', 'Guns and shooting range', (-115.1450, 36.1660), 17, ('7a5a42', '1f1a16', 'ffd9a0')),
    ('mat', 'NEON CORNER STORE', 'Food and drinks', (-115.1410, 36.1695), 17, ('e2d6c0', 'a3301c', 'fff0d8')),
    ('bank', 'SAGEBRUSH BANK DOWNTOWN', 'Bank', (-115.1460, 36.1670), 16, ('bfb6a4', '23422f', 'f4e8c0')),
    ('pant', 'THIRD STREET PAWN', 'Pawn shop', (-115.1450, 36.1650), 14, ('a88a5a', '1f3a5a', 'fff0a8')),
    ('gym', 'DOWNTOWN BARBELL', 'Gym', (-115.1490, 36.1640), 18, ('6a3a2a', '17181b', 'ffd27a')),
    # --- Arts District
    ('klader', 'MAIN STREET MERCANTILE', 'Clothing', (-115.1530, 36.1575), 14, ('8a5a42', '26303a', 'f2dfb8')),
    ('inredning', 'RELIC & ROSE', 'Home decor', (-115.1530, 36.1590), 17, ('b9a58a', '5a2a2a', 'f6e8d0')),
    ('diner', 'DUSTY ROSE COFFEE', 'Café', (-115.1520, 36.1565), 14, ('d8b8b0', '4a2a2a', 'ffe9e0'), 'kaffe'),
    ('diner', 'ANTLER & OAK', 'Restaurant', (-115.1540, 36.1560), 16, ('5a4030', '1f1814', 'ffd9a0'), 'bbq'),
    ('frisor', 'THE PARLOR ON MAIN', 'Hair salon', (-115.1525, 36.1555), 12, ('e4dccb', '2f4a3a', 'fff3dc')),
    # --- Chinatown
    ('diner', 'GOLDEN CRANE DIM SUM', 'Restaurant', (-115.1930, 36.1262), 16, ('7a1f16', '3a1210', 'ffd27a'), 'asien'),
    ('diner', 'TIDEPOOL SUSHI', 'Restaurant', (-115.2010, 36.1262), 16, ('24302f', '14605a', 'e6fff6'), 'sushi'),
    ('mat', 'JADE HARBOR MARKET', 'Food and drinks', (-115.2040, 36.1262), 17, ('e2dcc4', '1f6a4a', 'fff6dc')),
    ('elektronik', 'PANDA PIXEL', 'Electronics', (-115.1980, 36.1255), 15, ('e8e6e0', '1d1f24', 'ffffff')),
    ('juvel', 'PEARL RIVER GOLD', 'Jewelry', (-115.1965, 36.1268), 13, ('8a1f1a', '2a1210', 'ffd76a')),
    ('diner', 'BOBA CLOUD', 'Tea and desserts', (-115.1945, 36.1255), 14, ('f0dfe8', '6a4a8a', 'ffffff'), 'glass'),
    # --- Maryland Parkway och österut
    ('diner', 'CAMPUS GRILL', 'Restaurant', (-115.1370, 36.1090), 16, ('d4cfc4', '8a1f24', 'ffffff'), 'burgare'),
    ('klader', 'SECOND SEMESTER', 'Clothing', (-115.1370, 36.1120), 14, ('d8d2c4', '1d3a6a', 'ffffff')),
    ('gym', 'PEAK HOUR FITNESS', 'Gym', (-115.1370, 36.1180), 18, ('d2cec4', '1c5f3a', 'ffffff')),
    ('elektronik', 'BYTE BARN', 'Electronics', (-115.1370, 36.1210), 15, ('9a3a2a', '23262b', 'ffe9c9')),
    ('mat', 'DESERT FRESH', 'Food and drinks', (-115.1365, 36.1050), 17, ('e6e0cc', '3a7a2a', 'ffffff')),
    ('vapen', 'EAST SAHARA SHOOTERS', 'Guns and shooting range', (-115.1200, 36.1440), 17, ('a89a82', '3a1a14', 'ffe2b0')),
    ('pant', 'DOUBLE DOWN PAWN', 'Pawn shop', (-115.1290, 36.1440), 14, ('c2a26a', '3a1f5a', 'ffe27a')),
    # --- väster om motorvägen, söder, Henderson och Summerlin
    ('bil', 'LONGHORN CYCLES', 'Motorcycle dealer', (-115.1880, 36.1180), 27, ('3a2f28', '14110f', 'ffb45a'), 'hoj'),
    ('bil', 'VAULT MOTORCARS', 'Supercar dealer', (-115.1860, 36.1290), 27, ('d8d4cc', '1a1c20', 'ffffff'), 'lux2'),
    ('klader', 'SILVER PINE OUTFITTERS', 'Clothing', (-115.1740, 36.0690), 14, ('c9b896', '2c4a36', 'fff3dc')),
    ('diner', 'CACTUS JANE TACOS', 'Restaurant', (-115.1700, 36.0700), 16, ('e0c088', '2a6a3a', 'fff0c9'), 'taco'),
    ('inredning', 'HEARTH & HAVEN', 'Home decor', (-115.1760, 36.0710), 17, ('d9d0bc', '3a4a5a', 'ffffff')),
    ('arkad', 'GAME THEORY', 'Arcade', (-115.1720, 36.0660), 16, ('1f2430', '0f6a6a', 'aaffef')),
    ('vapen', 'BLACK MOUNTAIN ARMS', 'Guns and shooting range', (-115.0250, 36.0350), 17, ('6a6258', '1c1c1c', 'f4e6c4')),
    ('klader', 'WATER STREET CLOTHIERS', 'Clothing', (-114.9820, 36.0320), 14, ('cdbfa6', '4a2a1c', 'ffe9c9')),
    ('vapen', 'CANYON RIFLES', 'Guns and shooting range', (-115.2900, 36.1600), 17, ('8a5a42', '23201c', 'ffd9a0')),
    ('gym', 'SUMMIT STRENGTH', 'Gym', (-115.2950, 36.1620), 18, ('b9b2a4', '1f3a5a', 'ffffff')),
    ('diner', 'SAGE & STEAM COFFEE', 'Café', (-115.2980, 36.1580), 14, ('d6d0be', '3f5a3a', 'fff6dc'), 'kaffe'),
    # --- läkare, tatuerare och biografer
    ('klinik', 'STRIP SIDE URGENT CARE', 'Walk-in clinic', (-115.1665, 36.1130), 15, ('e6ebea', '14606a', 'ffffff')),
    ('klinik', 'ARROYO CLINIC', 'Walk-in clinic', (-115.1370, 36.1300), 15, ('dfe4e0', '2a4a8a', 'ffffff')),
    ('klinik', 'FIRST CREEK MEDICAL', 'Walk-in clinic', (-115.1480, 36.1600), 15, ('e4ded0', '1f6a4a', 'ffffff')),
    ('klinik', 'WESTERN SKY URGENT CARE', 'Walk-in clinic', (-115.2800, 36.1590), 15, ('ddd6c6', '8a2f2a', 'ffffff')),
    ('tatuering', 'BLACK LANTERN TATTOO', 'Tattoo studio', (-115.1690, 36.1000), 13, ('2a2426', '17120f', 'ff5a4a')),
    ('tatuering', 'STEADY HAND INK', 'Tattoo studio', (-115.1530, 36.1580), 13, ('6a4a3a', '1a1c22', 'ffb45a')),
    ('tatuering', 'NEEDLE & CACTUS', 'Tattoo studio', (-115.1400, 36.1690), 13, ('3a3a34', '1f3a2a', 'd8ff9a')),
    ('bio', 'THE LONG REEL', 'Movie theater', (-115.1650, 36.1270), 18, ('3a1a1e', '5a0f16', 'ffcf7a')),
    ('bio', 'EL CORTADO PICTURE HOUSE', 'Movie theater', (-115.1430, 36.1650), 18, ('c2a27a', '3a1210', 'ffe2a0')),
    ('bio', 'STARLITE SIX', 'Movie theater', (-115.1370, 36.1120), 18, ('2a2c3a', '1a1c40', '9ad0ff')),
    ('bio', 'CANYON VIEW CINEMA', 'Movie theater', (-115.2950, 36.1590), 18, ('b8a48a', '5a2a1a', 'ffe2b0')),
    ('cirkus', 'THE VELVET TENT', 'Circus', ('xz', -108.4, -73.6), 28, ('7a1420', '4a0c14', 'ffd98a')),
]
AREA = dict(klinik=(230, 20000), tatuering=(170, 9000), bio=(500, 20000), juvel=(150, 20000), klubb=(500, 20000), gym=(320, 20000), arkad=(260, 20000), kapell=(200, 9000), pant=(180, 9000), bank=(240, 9000), klader=(250, 9000), mat=(500, 9000), diner=(220, 5000), elektronik=(280, 9000), inredning=(350, 9000), frisor=(150, 9000), bil=(700, 9000), verkstad=(260, 6000), garage=(700, 9000), vapen=(800, 12000))


# rum i byggnader vi själva ritat (inget hus ur kartan söks): dörr x, z, normal, bredd och markens höjd
FAST = {'cirkus': dict(h=16, street='Roman Plaza', y=13.74, door=[-108.4, -73.6, 0, -1, 5.4])}
DJUP = {'bil': 20, 'garage': 19, 'vapen': 32, 'klubb': 21, 'gym': 17, 'kapell': 17, 'bio': 21}


def lite():
    """Det av kartan som behövs här (prep.pkl är stor och tar tid att läsa)."""
    f = f'{CACHE}/shops.pkl'
    if os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(f'{CACHE}/prep.pkl'): return pickle.load(open(f, 'rb'))
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb')); xs = [ll2xz(*s[3]) if s[3][0] != 'xz' else s[3][1:] for s in S]; T = STRtree([Point(p) for p in xs])
    B = [b for b in bl if T.query(b[10].centroid.buffer(3100)).size and Point(xs[T.nearest(b[10].centroid)]).distance(b[10].centroid) < 3000]; E = [(np.asarray(e['q']), n.ways[e['w']]['cid'], n.ways[e['w']]['nm']) for e in n.edges if 3 <= n.ways[e['w']]['cid'] <= 13]
    d = (dem, B, E); pickle.dump(d, open(f, 'wb'), protocol=5); return d


def main():
    dem, bl, E = lite(); used = {i for u in json.load(open(f'{ROOT}/tools/map/hotels.json')) for i in u['ids']}
    H = json.load(open(f'{OUT}/hotels.json')); hp = [shapely.Polygon(p) for h in H['hotels'] for p in h['pod'] + [t['p'] for t in h['tow']]]; hu = shapely.unary_union([p.buffer(3) for p in hp if p.is_valid]); shapely.prepare(hu)
    B = [b for b in bl if b[0] not in used and b[3] not in ('roof', 'canopy', 'carport', 'house', 'garage', 'garages', 'apartments', 'church', 'school', 'hospital', 'hotel', 'parking', 'fire_station') and not (b[6] or 0) and 120 < b[10].area < 20000]
    T = STRtree([b[10] for b in B]); allt = STRtree([b[10] for b in bl]); EL = [LineString(q) for q, _, _ in E]; ET = STRtree(EL); out = []; rum_ = []; gamla = {s['id']: s for s in json.load(open(f'{OUT}/shops.json'))['shops']} if os.path.exists(f'{OUT}/shops.json') else {}
    def ytor(m, nn, W, D): tv = np.array([nn[1], -nn[0]]); m = np.asarray(m); nn = np.asarray(nn); return shapely.Polygon([m + tv * W / 2, m - tv * W / 2, m - tv * W / 2 - nn * D, m + tv * W / 2 - nn * D]), shapely.Polygon([m + tv * 5 + nn * .4, m - tv * 5 + nn * .4, m - tv * 5 + nn * 12, m + tv * 5 + nn * 12])
    for s in gamla.values(): rum_ += ytor(s['door'][:2], s['door'][2:4], s['w'] + 1.6, DJUP.get(s['kind'], 15))
    homes = json.load(open(f'{OUT}/homes.json')) if os.path.exists(f'{OUT}/homes.json') else {}; hem = [Point(h['door'][:2]) for h in (homes.get('homes') or [])] if isinstance(homes, dict) else []
    for i, (typ, namn, sub, ll, W, col, *like) in enumerate(S):
        if f'{typ}{i}' in gamla: out.append(gamla[f'{typ}{i}']); continue  # butiker som redan finns står kvar i sitt hus
        if typ in FAST: out.append(dict(id=f'{typ}{i}', kind=typ, name=namn, sub=sub, w=W, col=col, **FAST[typ])); continue
        x, z = ll[1:] if ll[0] == 'xz' else ll2xz(*ll); P = Point(x, z); best = None; amin, amax = AREA[typ]; amax = max(amax, 20000 if ll[0] == 'xz' else 0); D = DJUP.get(typ, 15)
        for r in ((90, 260, 700, 2600) if ll[0] == 'xz' else (500, 1200, 2600)):
            for k in T.query(P.buffer(r)):
                b = B[k]
                if not (amin < b[10].area < amax): continue
                h = float(b[4] or (b[5] or 1) * 3.6)
                if h < 4.4 or h > (14 if typ == 'vapen' else 26): continue
                pol = b[10] if b[10].geom_type == 'Polygon' else max(b[10].geoms, key=lambda p: p.area)
                q = np.asarray(orient(pol.simplify(.4), 1.0).exterior.coords); pb = pol.buffer(.3); full = None
                for a, c in zip(q[:-1], q[1:]):
                    L = math.hypot(*(c - a))
                    if L < W + 1.5: continue
                    nn = np.array([(c - a)[1], -(c - a)[0]]) / L; antal = max(1, int((L - .5) / (W + 2)))
                    for t in [(.5 + j) / antal for j in range(antal)]:
                        m = a + (c - a) * t; pd = P.distance(Point(m))
                        if best is not None and pd * .5 > best[0]: continue
                        f = Point(m + nn * 3); j = ET.nearest(f); d = EL[j].distance(f)
                        if d > 55 or EL[j].distance(Point(m)) - d < 1.2: continue
                        rum, ute = ytor(m, nn, W, D); vid, _ = ytor(m, nn, W + 1.6, D)
                        if rum.intersection(pb).area / rum.area < .93 or any(bl[o][10].intersection(ute).area > .5 for o in allt.query(ute)) or hu.intersects(ute) or hu.intersects(rum) or any(v.intersects(vid) or v.intersects(ute) for v in rum_) or any(v.distance(Point(m)) < 20 for v in hem): continue
                        tv = np.array([nn[1], -nn[0]]); g = [float(dem(*(m + nn * s + tv * u))) for s in (0, 2, 5, 8) for u in (-4, 0, 4)]; lut = max(g) - min(g)
                        if lut > .45: continue
                        if full is None: full = max(float(dem(*v)) for v in np.asarray(pol.exterior.coords))
                        if full - g[1] > .5: continue
                        s = pd * .5 + d * 2 + lut * 120 + (0 if E[j][2] else 25) + (0 if E[j][1] <= 9 else 12)
                        if best is None or s < best[0]: best = (s, k, m, nn, min(L, W + 1.4) if antal > 1 else L, g[1], h, E[j][2], d, pol)
            if best: break
        if not best: print('INGET HUS', namn); continue
        s, k, m, nn, L, gy, h, nm, d, pol = best; rum_ += ytor(m, nn, W + 1.6, D)
        out.append(dict(id=f'{typ}{i}', kind=typ, name=namn, sub=sub, w=W, h=round(h, 1), col=col, street=nm, y=round(gy, 2), door=[round(float(m[0]), 2), round(float(m[1]), 2), round(float(nn[0]), 4), round(float(nn[1]), 4), round(float(L), 1)], **({'like': like[0]} if like else {})))
        print(f'{namn:24s} {typ:10s} {(nm or "")[:24]:24s} {m.round()} hus {pol.area:.0f} m2 h {h:.1f} fasad {L:.0f} väg {d:.0f} m, {P.distance(Point(m)):.0f} m från mål')
    from linq import butiker; out = [s for s in out if not s['id'].startswith('lq')] + butiker()  # LINQ Promenade: dörrarna sitter i landmärkets väggar
    json.dump(dict(shops=out), open(f'{OUT}/shops.json', 'w'), separators=(',', ':'), ensure_ascii=False)


if __name__ == '__main__': main()
