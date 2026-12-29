# PLAN – NEON MIRAGE
Senast uppdaterad: fas A–F klara, fas G och H byggda och i slutprov.

## Läge
- [x] **A** Projekt, kartimport, testverktyg
- [x] **B** Strip-sträcka: gator, hotell, ljus, figur, bil, HUD
- [x] **C** Komplett hotell. Alla går att gå in i, nästan alla har rum
- [x] **D** Butiker, pengar, väska, karta med GPS och taxi, sparning
- [x] **E** Trafik i filer med signaler, folk på trottoarerna, polis
- [x] **F** Motorcyklar, båtar, vattenskoter, flygplan, helikopter, jetpack, fallskärm, polishelikopter
- [ ] **G** Resten av staden: byggd, slutkontroll pågår
- [ ] **H** Tio uppdrag, sex tävlingar, telefon, ljud, väder, menyer: byggt, slutkontroll pågår
- [ ] **I** Slutpass

## Byggt och testat
- Kartdata: 13 230 block à 500 m (hela dalen, Lake Mead, Red Rock), vägnät `nav.bin`, 42 hotell + 5 landmärken i `hotels.json`. Kontrollerat mot satellitbild med `tools/map/satview.py`.
- `src/world/chunkBuild.ts` bygger mark, kantsten, märkning, broar, hus i arbetartrådar. Tester: `tests/chunk.test.ts` (area, riktning på trianglar), `tests/atmosphere.test.ts` (solens läge m.m.).
- `src/world/hotels.ts` + `hotelfeatures.ts` + `landmarks.ts`: yttre för alla hotell och landmärken (~0,4 s att bygga).
- Huvudpersonen är nu en kille, **Cole Voss** (`tools/assets/human_list.py`, namn `cole*`): linne, camoshorts, bakvänd keps, skägg och klocka. Fyra ombyten: t-shirt, jacka, kostym, träningskläder. Gamla sparningar flyttas över av `cole()` i `store.ts`.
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

- Farkoster: `src/game/craft.ts` (fysik för mc, båt, plan, helikopter), `rider.ts`/`src/anim/ride.ts` (hur man sitter), `fleet.ts` (hyra, köpa, stjäla, tanka vid baser), `effects.ts` + `src/gfx/fx.ts` (rök, eld, stänk, spår, explosion), `airunit.ts` (polishelikopter från nivå 4), `src/world/aero.ts` (flygplatser, plattor, bryggor; data från `tools/map/aero.py`).
- Testat genom att spela: `DEL=mc,bat,plan,heli,hopp,jet,polis,kop node tools/test/play.cjs "q=medium&still" tools/test/fordon.cjs`. Allt OK.
- `game.goto` laddar bara kvarteren vid målet och lämnar huset man var i. Två `goto` samtidigt: den senaste gäller.
- 78 hotell går att gå in i (42 på Strip-listan + 36 i Downtown, vid Strip och i förorterna, `tools/map/hotels.py`). Efter ändring: `python hotels.py; python build.py hotell id1,id2` (bygger om blocken där husen står).

- Platser (fas G): `src/world/places.ts` (Fremont-taket, skyltar, portaler, dammen m.m.), `airport.ts` (Harry Reid: banor, gater, flyg som landar och startar), `trains.ts` (monorail och spårvagnar som går att åka), `wires.ts` (kraftledningar), `names.ts` (husnamn). Data: `tools/map/extra.py` (platser och gatuskyltar), `airport.py`, `rail.py`, `streets.py`. `src/game/rides.ts` = helikopterturer, tåg, linor. Prov: `tools/test/turer.cjs`.
- Ljud (fas H): `src/audio/*` räknar fram allt ljud och all musik själv (32 kHz), `src/game/sound.ts` kopplar ihop det med spelet. Prov: `tools/test/ljud.cjs` (mäter nivåer; ingen har lyssnat). Väder: `src/game/weather.ts` (klart, moln, regn, sandstorm), `src/gfx/rain.ts`.
- Uppdrag: `src/game/missions.ts` (motorn: `Run` med `until`, `fail`, `lines`, `talk`, `shot`, `use`, `rings`, `enemy` …), `story.ts` (rollista och tio uppdrag), `wheelman.ts` (förare som följer en väg), `src/gfx/marker.ts` (ljuspelare, ringar, saker). Prov: `UPPDRAG=spar,leverans node tools/test/play.cjs "q=low&still" tools/test/uppdrag.cjs`.
- Tävlingar: `src/game/races.ts` (listan `RACES`, samma motor med `side: true`). Telefon, vinka och siren: `src/game/phone.ts`. Prov: `DEL=telefon,vinka,siren,strip,mead,damm,tak node tools/test/play.cjs "q=low&still" tools/test/lopp.cjs`.

- Fart (efter ägarens rapport om lagg): himlens speglingar byggde om alla grafikprogram var 20:e sekund (2,4 s stopp, nu 0,06 s), rum byggs i en bakgrundstråd (stopp i lobbyn 430 → 5–17 ms), stillastående saker skickas inte om till grafikkortet (`gfx/slim.ts`: 1 600 → 300 skrivningar per bild), 191 grafikprogram byggs bakom laddningsbilden och bara 4 små i spelet. Autokvaliteten prövar en sänkning i 3 s och tar tillbaka den om den inte hjälper, så bilden blir inte dålig i onödan. Mätt utan riktig grafikprocessor: verklig fps hos spelaren läses i `PERF`-raderna i Railways logg.
- Fart, omgång 2: `src/gfx/live.ts` bygger grafikprogram vid sidan av spelet och skickar nya kvarter och rum i små portioner per bildruta (högst 2,5 MB). Efter en snabbresa skickas allt medan skärmen är svart. Autokvaliteten höjs igen vid nästa start om datorn hade tid över. F3 visar grafikkortets tid. Prov: gå in i Venetian (`dorr.cjs`), inga nya program under gången.
- **Vapenaffärer:** tre stycken (Aldebaran Avenue vid the Strip, West Sahara, North 11th Street), ritade i `world/shops.ts` (`armory`), handel och skjutbana i `game/range.ts`, mått i `game/rangedefs.ts`. Låna pistol, fri träning på tre avstånd, övning på tid (160 poäng ger en ask 9 mm). Prov: `tools/test/vapen.cjs` (`AFFAR=vapen23`, `DEL=affar,bana,kop,ute`). Butiker som redan finns ligger kvar när `tools/map/shops.py` körs om.
- **Rättat:** staden saknades en stund efter taxi och snabbresa (`gfx/live.ts` räknade det som ritats bakom svart skärm som nytt); rum saknade golv de första rutorna efter laddning; hus med en knyck i väggen vid butiksdörren försvann (Big Sky Market).
- **Online (K):** `server/net.mjs` (vem som är inne, lägen 12 gånger i sekunden, passagerare, skott, chatt), `accounts.mjs` (namn + lösenord som scrypt-avtryck, ingen e-post), `arms.mjs` (servern avgör skadan). I spelet: `src/game/online.ts` (de andra spelarna), `ghost.ts` (deras bilar), kontosidan i `ui/menu.ts`. Prov: `tests/net.test.ts` och `tools/test/online.cjs` (två webbläsare: konto, se varandra, chatt, lobby, åka med, ta en tom bil, skjuta, återanslutning).
  - Klockan och vädret är samma för alla. Trafik, fotgängare och polis är egna för varje spelare (syns inte likadant hos den andre). Pengar, kläder och bilar sparas som förut i spelarens webbläsare.
  - Kontona ligger i en fil på servern. Utan fast disk på Railway försvinner filen vid varje ny version; då läggs kontot tillbaka från ett signerat kvitto i spelarens webbläsare (`NET_SECRET` på Railway). Från en annan dator går det inte att logga in efter en ny version förrän en fast disk finns (kostar lite, ägaren bestämmer; sätts med `RAILWAY_VOLUME_MOUNT_PATH`).
- Hotellens insidor efter de verkliga: `src/world/inre.ts` (byggaren: lobby, reception, hisshall, kasino), `inrelook.ts` (34 hotell mitt på the Strip, skrivna för hand), `inrerest.ts` (47 till, skapas av `python3 tools/assets/inre_gen.py` ur `docs/ref/inre/<id>.json`), `inresee.ts` + `inresee2.ts` (sevärdheter), `inrebits.ts` (tak, pelare, lampor, träd), mönstren i `src/gfx/art.ts`. Korridorer och rum läser samma lista (`hall`, `room`). Prov: `tests/inre.test.ts` bygger alla 100 hotell; bilder: `node tools/test/insida.cjs utmapp luxor,paris lobby,standard`.

- **Svart skärm (löst, orsaken hittad):** när marken bytte till en ny form långt bort hoppade `gfx/slim.ts` över att skicka den nya formen till grafikkortet. Då avbröts ritningen mitt i, och three ritade sedan slutbilden till fel ställe resten av spelet. Rättat: `slim.ts` märker ny form, `gfx/heal.ts` (`safe`) lägger tillbaka läget efter ett ritfel, `live.ts` hoppar över trasiga föremål, spelloopen överlever fel. Prov: `tools/test/hel.cjs` framkallar felet och kontrollerar att bilden finns kvar. Äldre skydd som finns kvar: `gfx/clean.ts` (ogiltiga tal), `game/guard.ts` (känner igen svart bild, sparar och startar om; rapporteras som `why` i `PERF`). Prov: `vakt.cjs`, `svart.cjs`, `lang.cjs`, `nan.cjs`.
- **Hus som svävade:** 58 av 100 hotell hade tornväggar som slutade i luften (sockeln var mindre än tornet, eller marken lägre än dörren). `hotels.py` skriver nu `lo` (lägsta marken runt hotellet) och `wall()` i `hotelkit.ts` drar ner väggarna dit. Vanliga hus: väggen går ner till lägsta marken längs hela kanten (`chunkBuild.ts`). Prov: `tests/flyt.test.ts` (`SKRIV=1` skriver detaljer).
- 100 hotell går att gå in i. `tests/hal.test.ts` letar hål i väggar och tak inne.
- **Hotellens arkitektur inne:** varje hotell har en egen planlösning i `src/world/inreplaner.ts` (rummens form, läge, takhöjd, våningar), byggd av `inreplan.ts`. Exempel: Wynns trädallé, Bellagios blomtak och trädgård, Venetians kanal, Luxors pyramid, Circus tält. Rulltrappor och räcken: `inresteps.ts`. Fler sevärdheter: `inresee4.ts`. Källor: bilder på Wikimedia Commons och allmän kunskap. Exakta ritningar gick inte att hämta, så måtten är uppskattade. Prov: `tests/plan.test.ts` (inga rum i varandra, allt går att gå till, inga två lika), `tools/test/inne.cjs` (går in, genom rummen och upp för rulltrapporna), bilder med `insida.cjs`.
  - Rättat: rummets färglista räknades fram på två ställen och blev olika i 13 hotell (Wynn, Bellagio, Planet Hollywood med flera), så ytor fick fel färg. Listan från bakgrundstråden gäller nu.
  - Kasinona har upp till 400 automater och gångar emellan. Barstolen hade 1 940 trianglar och finns i hundratals exemplar; nu 292 (Bellagio: 1 196 000 → omkring 700 000 trianglar inne).
  - Hela kedjan spelad i de nya planerna (`hotell.cjs`: boka, hiss, rum, sova, tak, ut): Bellagio, Caesars, Sahara och Luxor (Luxor har inget tak att gå ut på). Receptionen går att använda längs hela disken i alla 100 hotell (räkneprov). In genom dörren och genom rummen (`inne.cjs`): 20 hotell. Bilder granskade på omkring 35 hotell; resten är bara provade med räkneprov.
- **Figurer, omgång 2:** 16 sorters folk (`src/gfx/folk.ts`), egna sydda kläder (`tools/assets/garment.py`, `garment2.py`), skuggor i veck (`ao.py`), 2048-bilder. Gången räknas fram i `src/anim/gait.ts` (olika takt, tyngd och armar per person), arbete och sätt att stå i `src/anim/work.ts` (ge kort, disk, moppa, bricka, vakt, armarna i kors, telefon). Gästerna inne går mellan alla rum, disken och hissarna med `src/game/roam.ts`. Fler fotgängare ute och tätare runt spelaren (hög kvalitet: 125 inom 132 m, förut 95 inom 160 m). Prov: `tests/gait|work|roam.test.ts`; bilder: `tools/test/figur.cjs` i spelets ljus, `tools/assets/look_human.py` snabbt utan webbläsare.

## Bygga om kartdata (behövs normalt inte, resultatet ligger i public/world)
`cd tools/map; python fetch_osm.py; fetch_dem.py; fetch_sat.py; build.py; hotels.py; rail.py; extra.py stad; streets.py; airport.py` (behöver duckdb, shapely, numpy, scipy, rasterio, pillow). Rådata hamnar i `data/raw` (ej i Git).

## Testa på bygget
`npm run build`, `npx vite preview --port 5174`, sedan `URL=http://localhost:5174`. Högst två testwebbläsare samtidigt (minne). Starta dev-servern med `NOHMR=1 npm run dev` när kod ändras medan tester går. För bilder med speglingar (`q=medium` och upp): `RUTOR=9`, annars är spegelkuben inte klar. Kontrollvyn `view.html` tar `inn=<hotell>&rum=lobby|standard|svit|penthouse|tak&ix=&iz=&iyaw=&tom`.

## Kvar att förbättra (realism), tas i fas I
Palmkronor klumpiga på avstånd, buskar med för stora blad, tunna bokstäver i dagsljus på Resorts World och Planet Hollywood, luftledningar och gatunamnsskyltar saknas, Luxors ljusstråle, tjocka asfaltsprickor. Vanliga butiksfönster visar platta färgrutor på nära håll. Palmstammar kantiga och svävar lite vid foten. Polisbilar kan fastna mot stolpar när de vänder i trånga gator (ersätts då av en ny bil).

## Beslut och begränsningar
- Ägaren vill att hotellen ser ut som de verkliga; bilar, butiker, figurer är egna.
- Ansikten och hud når inte film-/AAA-nivå i en webbläsare. Målet är naturligt på spelavstånd.
- fps på riktig grafikprocessor är **inte mätt** (byggmiljön saknar GPU).
- Tunnlar är utelämnade. ambientCG och Poly Havens API nås inte från byggmiljön.
