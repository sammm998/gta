# PLAN – NEON MIRAGE
Senast uppdaterad: fas A, B och C klara, fas D pågår.

## Läge
- [x] **A** Projekt, kartimport, testverktyg
- [x] **B** Strip-sträcka: gator, hotell, ljus, figur, bil, HUD
- [x] **C** Komplett hotell. Alla 42 går att gå in i, 39 har rum
- [ ] D Butiker, pengar, karta, sparning · [ ] E Trafik, folk, polis · [ ] F Alla färdsätt · [ ] G Resten av staden · [ ] H Uppdrag, ljud, väder, menyer · [ ] I Slutpass

## Byggt och testat
- Kartdata: 13 230 block à 500 m (hela dalen, Lake Mead, Red Rock), vägnät `nav.bin`, 42 hotell + 5 landmärken i `hotels.json`. Kontrollerat mot satellitbild med `tools/map/satview.py`.
- `src/world/chunkBuild.ts` bygger mark, kantsten, märkning, broar, hus i arbetartrådar. Tester: `tests/chunk.test.ts` (area, riktning på trianglar), `tests/atmosphere.test.ts` (solens läge m.m.).
- `src/world/hotels.ts` + `hotelfeatures.ts` + `landmarks.ts`: yttre för alla hotell och landmärken (~0,4 s att bygga).
- Figurer (`src/gfx/figures.ts`, `src/anim`), bilar (`tools/assets`, `src/gfx/vehicles.ts`), körning, kamera, HUD, meny.
- Hotellens insida: `src/world/lobby.ts` (lobby, kasino, hissar), `suite.ts` (korridor, tre rumstyper, tak), `space.ts` (ett rum i taget, dörrar, speglar), `ib.ts` (byggsats), `src/gfx/roommat.ts` (inomhusljus och portal: insidan syns bara genom dörrhålet).
- Spelet inne: `src/game/inside.ts` (gå in, boka, nyckelkort, hiss, rum, sova, tak), `store.ts` (pengar, saker, sparning), `src/ui/panel.ts` (valruta), `games.ts` (kasinospel med gratis lekmarker).
- Testat genom att spela: `HOTELL=bellagio node tools/test/play.cjs "q=low&still" tools/test/hotell.cjs` (22 kontroller: in, boka, hiss, dörr, tv, gardin, sova, spara, tak, ut). Körd på 39 hotell utan fel. Luxor och New York-New York har inget platt tak och därför ingen takknapp.
- Grafikkedja i WebGPU och WebGL2 (`src/gfx/renderer.ts`): förpass → AO/SSR → bild → TRAA → glöd → filmisk ton.

## Bygga om kartdata (behövs normalt inte, resultatet ligger i public/world)
`cd tools/map; python fetch_osm.py; fetch_dem.py; fetch_sat.py; build.py; hotels.py` (behöver duckdb, shapely, numpy, scipy, rasterio, pillow). Rådata hamnar i `data/raw` (ej i Git).

## Testa på bygget
`npm run build`, `npx vite preview --port 5174`, sedan `URL=http://localhost:5174`. Högst två testwebbläsare samtidigt (minne). Kontrollvyn `view.html` tar `inn=<hotell>&rum=lobby|standard|svit|penthouse|tak&ix=&iz=&iyaw=&tom`.

## Beslut och begränsningar
- Ägaren vill att hotellen ser ut som de verkliga; bilar, butiker, figurer är egna.
- Ansikten och hud når inte film-/AAA-nivå i en webbläsare. Målet är naturligt på spelavstånd.
- fps på riktig grafikprocessor är **inte mätt** (byggmiljön saknar GPU).
- Tunnlar är utelämnade. ambientCG och Poly Havens API nås inte från byggmiljön.
