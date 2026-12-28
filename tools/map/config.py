"""Gemensamma konstanter för kartimporten (NEON MIRAGE)."""
import math, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
RAW = os.path.join(ROOT, 'data', 'raw')
OUT = os.path.join(ROOT, 'public', 'world')

# Hela spelområdet: Red Rock Canyon i väster till Lake Mead / Hoover-dammen i öster
W, S, E, N = -115.520, 35.930, -114.700, 36.340

# Lokal origo: mitt på the Strip (korsningen Las Vegas Blvd / Flamingo Rd)
LAT0, LON0 = 36.11478, -115.17279
ELEV0 = 630.0          # meter över havet som motsvarar y = 0 i spelet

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
