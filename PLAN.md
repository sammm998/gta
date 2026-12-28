# PLAN – NEON MIRAGE
Senast uppdaterad: fas A klar, fas B pågår.

## Läge
- [x] **A** Projekt, kartimport, testverktyg
- [ ] **B** Strip-sträcka: ~~gator~~, ~~hotellens yttre~~, ~~natt/dag-ljus~~, figur, bil, bildtest
- [ ] C Komplett hotell · [ ] D Butiker, pengar, karta, sparning · [ ] E Trafik, folk, polis · [ ] F Alla färdsätt · [ ] G Resten av staden · [ ] H Uppdrag, ljud, väder, menyer · [ ] I Slutpass

## Byggt och testat
- Kartdata: 13 230 block à 500 m (hela dalen, Lake Mead, Red Rock), vägnät `nav.bin`, 42 hotell + 5 landmärken i `hotels.json`. Kontrollerat mot satellitbild med `tools/map/satview.py`.
- `src/world/chunkBuild.ts` bygger mark, kantsten, märkning, broar, hus i arbetartrådar. Tester: `tests/chunk.test.ts` (area, riktning på trianglar), `tests/atmosphere.test.ts` (solens läge m.m.).
- `src/world/hotels.ts` + `hotelfeatures.ts` + `landmarks.ts`: yttre för alla hotell och landmärken (~0,4 s att bygga).
- Grafikkedja i WebGPU och WebGL2 (`src/gfx/renderer.ts`): förpass → AO/SSR → bild → TRAA → glöd → filmisk ton.

## Bygga om kartdata (behövs normalt inte, resultatet ligger i public/world)
`cd tools/map; python fetch_osm.py; fetch_dem.py; fetch_sat.py; build.py; hotels.py` (behöver duckdb, shapely, numpy, scipy, rasterio, pillow). Rådata hamnar i `data/raw` (ej i Git).

## Beslut och begränsningar
- Ägaren vill att hotellen ser ut som de verkliga; bilar, butiker, figurer är egna.
- Ansikten och hud når inte film-/AAA-nivå i en webbläsare. Målet är naturligt på spelavstånd.
- fps på riktig grafikprocessor är **inte mätt** (byggmiljön saknar GPU).
- Tunnlar är utelämnade. ambientCG och Poly Havens API nås inte från byggmiljön.
