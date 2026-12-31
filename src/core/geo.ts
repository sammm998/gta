/** Projektion och solbana. Samma konstanter som tools/map/config.py. */
import { CITY } from './cities';
export const LAT0 = CITY.lat, LON0 = CITY.lon, ELEV0 = CITY.elev, CHUNK = 500;
const a = 6378137, f = 1 / 298.257223563, e2 = f * (2 - f), D = Math.PI / 180;
const s = Math.sin(LAT0 * D);
export const MX = D * (a / Math.sqrt(1 - e2 * s * s)) * Math.cos(LAT0 * D);
export const MZ = D * (a * (1 - e2)) / (1 - e2 * s * s) ** 1.5;
export const ll2xz = (lat: number, lon: number): [number, number] => [(lon - LON0) * MX, -(lat - LAT0) * MZ];
export const xz2ll = (x: number, z: number): [number, number] => [-z / MZ + LAT0, x / MX + LON0];

/** Las Vegas: 36.17 N, 115.14 W. */
export const SUN_LAT = CITY.sun[0], SUN_LON = CITY.sun[1];

/** Är det sommartid? Andra söndagen i mars - första söndagen i november. */
export function isPDT(y: number, m: number, d: number): boolean {
  const dow = (yy: number, mm: number, dd: number) => new Date(Date.UTC(yy, mm - 1, dd)).getUTCDay();
  const start = 8 + ((7 - dow(y, 3, 8)) % 7), end = 1 + ((7 - dow(y, 11, 1)) % 7);
  if (m < 3 || m > 11) return false;
  if (m > 3 && m < 11) return true;
  return m === 3 ? d >= start : d < end;
}

/** Solens höjd och azimut (radianer, azimut medurs från norr) enligt NOAA:s formler. hour = lokal klocktid. */
export function sunPosition(y: number, m: number, d: number, hour: number): { elevation: number; azimuth: number; declination: number } {
  const utc = hour + (isPDT(y, m, d) ? CITY.utc - 1 : CITY.utc);
  const jd = Date.UTC(y, m - 1, d) / 86400000 + 2440587.5 + utc / 24;
  const T = (jd - 2451545) / 36525;
  const L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360;
  const M = 357.52911 + T * (35999.05029 - 0.0001537 * T);
  const e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T);
  const C = Math.sin(M * D) * (1.914602 - T * (0.004817 + 0.000014 * T)) + Math.sin(2 * M * D) * (0.019993 - 0.000101 * T) + Math.sin(3 * M * D) * 0.000289;
  const lam = L0 + C - 0.00569 - 0.00478 * Math.sin((125.04 - 1934.136 * T) * D);
  const eps = 23.439291 - T * 0.0130042 + 0.00256 * Math.cos((125.04 - 1934.136 * T) * D);
  const dec = Math.asin(Math.sin(eps * D) * Math.sin(lam * D));
  const yy = Math.tan(eps * D / 2) ** 2;
  const eq = 4 / D * (yy * Math.sin(2 * L0 * D) - 2 * e * Math.sin(M * D) + 4 * e * yy * Math.sin(M * D) * Math.cos(2 * L0 * D)
    - 0.5 * yy * yy * Math.sin(4 * L0 * D) - 1.25 * e * e * Math.sin(2 * M * D));
  const tst = (((utc * 60 + eq + 4 * SUN_LON) % 1440) + 1440) % 1440;
  const ha = (tst / 4 - 180) * D, la = SUN_LAT * D;
  const el = Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(ha));
  const az = Math.atan2(-Math.sin(ha), Math.tan(dec) * Math.cos(la) - Math.sin(la) * Math.cos(ha));
  return { elevation: el, azimuth: (az + 2 * Math.PI) % (2 * Math.PI), declination: dec };
}
/** Riktning mot solen i spelets koordinater (x öster, y upp, z söder). */
export function sunVector(el: number, az: number): [number, number, number] {
  return [Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)];
}
