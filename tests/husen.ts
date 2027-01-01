/** Alla hus med en lobby: hotellen i Las Vegas och bostadshusen i New York och Los Angeles. */
import { readFileSync } from 'node:fs'; import type { HotelDef } from '../src/world/hotelkit';
export const ALLA: HotelDef[] = ['world', 'nyc', 'la'].flatMap(s => (JSON.parse(readFileSync(`public/${s}/hotels.json`, 'utf8')) as { hotels: HotelDef[] }).hotels);
