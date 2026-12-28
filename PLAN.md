# PLAN – NEON MIRAGE
Senast uppdaterad: fas A–E klara, fas F (alla färdsätt) är nästa steg.

## Läge
- [x] **A** Projekt, kartimport, testverktyg
- [x] **B** Strip-sträcka: gator, hotell, ljus, figur, bil, HUD
- [x] **C** Komplett hotell. Alla 42 går att gå in i, 39 har rum
- [x] **D** Butiker, pengar, väska, karta med GPS och taxi, sparning
- [x] **E** Trafik i filer med signaler, folk på trottoarerna, polis
- [ ] F Alla färdsätt · [ ] G Resten av staden · [ ] H Uppdrag, ljud, väder, menyer · [ ] I Slutpass

## Byggt och testat
- Kartdata: 13 230 block à 500 m (hela dalen, Lake Mead, Red Rock), vägnät `nav.bin`, 42 hotell + 5 landmärken i `hotels.json`. Kontrollerat mot satellitbild med `tools/map/satview.py`.
- `src/world/chunkBuild.ts` bygger mark, kantsten, märkning, broar, hus i arbetartrådar. Tester: `tests/chunk.test.ts` (area, riktning på trianglar), `tests/atmosphere.test.ts` (solens läge m.m.).
- `src/world/hotels.ts` + `hotelfeatures.ts` + `landmarks.ts`: yttre för alla hotell och landmärken (~0,4 s att bygga).
- Figurer (`src/gfx/figures.ts`, `src/anim`), bilar (`tools/assets`, `src/gfx/vehicles.ts`), körning, kamera, HUD, meny.
- Hotellens insida: `src/world/lobby.ts` (lobby, kasino, hissar), `suite.ts` (korridor, tre rumstyper, tak), `space.ts` (ett rum i taget, dörrar, speglar), `ib.ts` (byggsats), `src/gfx/roommat.ts` (inomhusljus och portal: insidan syns bara genom dörrhålet).
- Spelet inne: `src/game/inside.ts` (gå in, boka, nyckelkort, hiss, rum, sova, tak), `store.ts` (pengar, saker, sparning), `src/ui/panel.ts` (valruta), `games.ts` (kasinospel med gratis lekmarker).
- Testat genom att spela: `HOTELL=bellagio node tools/test/play.cjs "q=low&still" tools/test/hotell.cjs` (22 kontroller: in, boka, hiss, dörr, tv, gardin, sova, spara, tak, ut). Körd på 39 hotell utan fel. Luxor och New York-New York har inget platt tak och därför ingen takknapp.
- Butiker: 23 st (`tools/map/shops.py` väljer lokaler, `public/world/shops.json`). `src/world/shops.ts` bygger fasad och inredning. Handel: `src/game/shop.ts` (korg, kassa, provrum, frisör, bilhandel, verkstad, stöldlarm), `goods.ts` (alla varor och priser), `wear.ts` (kläder och prylar på figuren), `owned.ts` (egna bilar, garage), `bag.ts` (väska, kikare, kamera, ficklampa), `src/ui/arcade.ts` (arkadspelet Dammstorm).
- Karta och GPS: `src/ui/map.ts`, `src/game/gps.ts`, taxi i `game.ts`. `src/world/front.ts` ritar ett upplyst rum i varje dörrhål tills det riktiga rummet byggts.
- Testat genom att spela: `node tools/test/play.cjs "q=low&still&h=16" tools/test/butik.cjs` (kläder, stöld, mat, teknik, frisör, bilköp, garage, verkstad, karta, sparning; välj delar med `DEL=klader,mat`). Allt OK.
- Trafik: `src/game/lanes.ts` (filer, avfarter, svängfiler), `traffic.ts` (`Driver` följer ett spår; riktig fysik bara för högst 15 bilar inom 50 m). `chunkBuild.ts` flyttar stolpar som hamnat i körbanan.
- Folk: gångnätet i `public/world/walk/*.bin` byggs av `tools/map/walk.py` (1 km-rutor), `src/game/walk.ts` laddar och hittar vägar, `people.ts` sköter folket (rött ljus, sällskap, ärenden till dörrar, flykt, slagsmål, vittnen), `src/gfx/pedgear.ts` det de bär.
- Polis: `src/game/police.ts`. Brott (`police.crime`) ses av polis eller av vittnen som ringer. Nivå 1 = böter, 2 = jakt och elpistol, 3+ = knuffar och vägspärrar. De letar där hon sist syntes; byter man bil eller kläder osedd blir man svårare att känna igen. Gripen → närmaste verkliga polisstation, utslagen → närmaste verkliga sjukhus.
- Testat genom att spela: `OUT=/tmp/bild DEL=trafik,slag,kor,lobby,sjukhus,polis node tools/test/play.cjs "q=low&still" tools/test/gata.cjs` (kör delarna var för sig, två åt gången). Allt OK. Trafiken mätt på fem platser i 60 s: inga krockar, 34 bilar, hela spelloopen 1–2 ms CPU per ruta utan ritning.
- `game.eye = [x, y, z, målx, måly, målz]` ger fast testkamera i spelet. `game.wait(s)` väntar i speltid.
- Ljus: `game.meter()` öppnar bländaren i skugga. Himlen som belyser marken = `envSky` i `globals.ts`; speglingar i `probe.ts` måste dra bort exakt samma himmel.
- Grafikkedja i WebGPU och WebGL2 (`src/gfx/renderer.ts`): förpass → AO/SSR → bild → TRAA → glöd → filmisk ton.

## Bygga om kartdata (behövs normalt inte, resultatet ligger i public/world)
`cd tools/map; python fetch_osm.py; fetch_dem.py; fetch_sat.py; build.py; hotels.py` (behöver duckdb, shapely, numpy, scipy, rasterio, pillow). Rådata hamnar i `data/raw` (ej i Git).

## Testa på bygget
`npm run build`, `npx vite preview --port 5174`, sedan `URL=http://localhost:5174`. Högst två testwebbläsare samtidigt (minne). Starta dev-servern med `NOHMR=1 npm run dev` när kod ändras medan tester går. För bilder med speglingar (`q=medium` och upp): `RUTOR=9`, annars är spegelkuben inte klar. Kontrollvyn `view.html` tar `inn=<hotell>&rum=lobby|standard|svit|penthouse|tak&ix=&iz=&iyaw=&tom`.

## Kvar att förbättra (realism), tas i fas I
Palmkronor klumpiga på avstånd, buskar med för stora blad, tunna bokstäver i dagsljus på Resorts World och Planet Hollywood, luftledningar och gatunamnsskyltar saknas, Luxors ljusstråle, tjocka asfaltsprickor. Vanliga butiksfönster visar platta färgrutor på nära håll. Palmstammar kantiga och svävar lite vid foten. Polisbilar kan fastna mot stolpar när de vänder i trånga gator (ersätts då av en ny bil).

## Beslut och begränsningar
- Ägaren vill att hotellen ser ut som de verkliga; bilar, butiker, figurer är egna.
- Ansikten och hud når inte film-/AAA-nivå i en webbläsare. Målet är naturligt på spelavstånd.
- fps på riktig grafikprocessor är **inte mätt** (byggmiljön saknar GPU).
- Tunnlar är utelämnade. ambientCG och Poly Havens API nås inte från byggmiljön.
