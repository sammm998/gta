# Källor och licenser
| Resurs | Källa | Licens | Används till |
|---|---|---|---|
| Vägar, byggnader, vatten, spår, gatunamn | OpenStreetMap via Daylight v1.58 och Overture Maps 2026-12-16.0 (AWS Open Data) | ODbL – "© OpenStreetMap contributors" visas i spelet | `public/world/c`, `nav.bin`, `hotels.json`, `lamps.bin`, `auto.bin` |
| Terräng | USGS 3DEP 1/3" | Public domain | `terrain.bin`, blockens höjder |
| Satellitbild (fjärrterräng) | Sentinel-2 L2A 2024-06-28 (AWS Open Data) | "Contains modified Copernicus Sentinel data 2024" | `public/world/sat` |
| Material (asfalt, betong, puts, mattor …) | Poly Haven, namnen finns i `tools/assets/layers.json` | CC0 | `public/tex` |
| Modeller (möbler, växter, gatusaker …) | Poly Haven, namnen finns i `tools/assets/fetch_models.py` | CC0 | `public/models` |
| Lejon, frihetsgudinna, sfinx | Egna, skulpterade av `tools/assets/sculpt.py` | Eget arbete | `public/models` |
| Människokropp, hår, kläder, hud | MakeHuman/MPFB2 grundpaket | CC0 | `public/models/human` |
| Samma hud, hår, ögon och tyger i full storlek (2048) | MakeHuman, ur npm-paketet `ara3d-data` 1.4.0 | CC0 | `public/models/human` |
| Skjortor, västar, byxor, kjolar, mönster på kläder | Egna, sydda av `tools/assets/garment.py`, `garment2.py` | Eget arbete | `public/models/human` |
| Ljud och musik | Egna, räknas fram i spelet av `src/audio` | Eget arbete | motorer, steg, väder, radio, uppdragsljud |
| Bilar, båtar, flygplan, helikopter, jetpack | Egna, byggda av `tools/assets` | Eget arbete | `public/models` |
| Superbilar och lyxbilar | Egna, byggda av `tools/assets/car_lux.py` (egna märken och former) | Eget arbete | `public/models/car` |
| Varubilder i shoppen | Foton tagna i spelet av `tools/test/varubilder.cjs` | Eget arbete | `public/shop` |
| Tecken för mat och prylar | Egna teckningar i `src/ui/glyphs.ts` | Eget arbete | shoppen |
| Kortfilmerna på bion, affischer | Egna, ritade av `src/ui/film.ts` och `src/world/shops3.ts` | Eget arbete | biografer |
| Reklambilder på hotellens skärmar | Egna, ritade av `src/gfx/adart.ts` | Eget arbete | hotellens skyltpelare |
| Tatueringsmotiv | Egna, `src/gfx/inkart.ts` | Eget arbete | tatuerare, figurens armar |
| Palmer och träd | Egna, `src/world/plants.ts` | Eget arbete | gator, parker, öken |
| Typsnitt i spelet | Barlow Condensed (Jeremy Tribby), via @fontsource | SIL OFL 1.1 | `node_modules`, byggs in |
| KTX2-avkodare | Basis Universal (Binomial) | Apache 2.0 | `public/basis` |
| Bibliotek | three (MIT), Rapier (Apache 2.0), earcut (ISC), clipper2-ts (BSL-1.0), ws (MIT, onlinespelets server) | | |

ambientCG gick inte att nå från byggmiljön; alla material kommer därför från Poly Haven. Hotellnamn tillhör sina ägare och används för platsernas verkliga namn; inga logotyper har kopierats.
