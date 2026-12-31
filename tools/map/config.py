"""Gemensamma konstanter för kartimporten (NEON MIRAGE)."""
import math, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
# Vilken stad som byggs: STAD=vegas (standard), nyc eller la. Samma siffror finns i src/core/cities.ts.
STAD = os.environ.get('STAD', 'vegas')
STADER = {  # kartans kanter W, S, E, N; origo (lat, lon); höjd över havet vid y = 0
    # Red Rock Canyon i väster till Lake Mead / Hoover-dammen i öster. Origo: Las Vegas Blvd / Flamingo Rd
    'vegas': ((-115.520, 35.930, -114.700, 36.340), (36.11478, -115.17279), 630.0),
    # Manhattan, Frihetsgudinnan, Jersey City, LaGuardia, västra Brooklyn och Queens, södra Bronx. Origo: Times Square
    'nyc': ((-74.060, 40.655, -73.850, 40.885), (40.75800, -73.98550), 0.0),
    # Santa Monica och LAX i väster till Downtown i öster, Hollywoodskylten i norr. Origo: Hollywood Blvd / Highland Ave
    'la': ((-118.540, 33.920, -118.200, 34.160), (34.10160, -118.33870), 0.0),
}
(W, S, E, N), (LAT0, LON0), ELEV0 = STADER[STAD]
RAW = os.path.join(ROOT, 'data', 'raw') if STAD == 'vegas' else os.path.join(ROOT, 'data', 'raw', STAD)
OUT = os.path.join(ROOT, 'public', 'world') if STAD == 'vegas' else os.path.join(ROOT, 'public', STAD)

# Ekvirektangulär projektion med WGS84-radier i origo: 1 enhet = 1 meter
_a, _f = 6378137.0, 1 / 298.257223563
_e2 = _f * (2 - _f)
_s = math.sin(math.radians(LAT0))
_Rn = _a / math.sqrt(1 - _e2 * _s * _s)
_Rm = _a * (1 - _e2) / (1 - _e2 * _s * _s) ** 1.5
MX = math.radians(1) * _Rn * math.cos(math.radians(LAT0))   # meter per grad longitud
MZ = math.radians(1) * _Rm                                   # meter per grad latitud

CHUNK = 500.0          # blockstorlek i meter


def ll2xz(lon, lat):
    """lon/lat -> spelkoordinater. x = öster, z = söder."""
    return (lon - LON0) * MX, -(lat - LAT0) * MZ


def xz2ll(x, z):
    return x / MX + LON0, -z / MZ + LAT0
