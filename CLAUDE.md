# NEON MIRAGE – regler och arkitektur

Öppet 3D-spel i webbläsaren, i ett Las Vegas byggt på verklig kartdata. Ägaren är nybörjare: **skriv till ägaren på enkel svenska**, arbeta självständigt, fråga bara om något kostar pengar, kräver konto eller raderar ägarens filer. Läs `PLAN.md` först: den säger vad som är klart, vad som är testat och vad som är nästa steg. Hela kravlistan finns i `docs/KRAV.md`, bildriktmärken i `docs/ref/RIKTMARKEN.md`.

## Fasta regler
- **Hotellen ska se ut som de verkliga** (ägarens beslut, ersätter det ursprungliga kravet på påhittade hotell). Inga kopierade logotyper: namn skrivs med egen typografi och finns i `tools/map/hotels.py`. Om spelet publiceras eller säljs är namnen varumärken – de kan bytas i den filen.
- **All text i spelet är på engelska** (ägarens beslut). Till ägaren, i `PLAN.md` och i kommentarer skrivs enkel svenska.
- Allt annat är eget: figurer, bilmärken, butiker, HUD, radio, uppdrag, musik. Kopiera inget från andra spel. Inget spel om riktiga pengar.
- "© OpenStreetMap contributors" ska synas i spelet. Varje ny resurs skrivs in i `ASSETS.md` med källa och licens (helst CC0).
- Säg aldrig att något fungerar utan att ha testat det. Inga döda knappar, dörrar eller platshållare i områden som kallas klara.
- Efter varje fas: `npm run typecheck`, `npm test`, `npm run build`, spela i riktig webbläsare med Playwright, bilder i gyllene timme/middag/natt/regn, lista fem värsta realismfel, rätta, uppdatera `PLAN.md`, commit.

## Kommandon
- `npm install`, sedan `npm run dev` (utveckling, port 5173) eller `npm run build && npm start`. `npm start` är vår egen server (`server/index.mjs`): packar filerna, sätter cache-regler, lyssnar på `PORT` eller 5173.
- `node tools/test/lab.cjs "x=-20&z=150&y=2&yaw=200&pitch=2&h=18&q=medium" ut.png 960 540 5` – bild från kontrollvyn `view.html`. Lägg till `&gl` för WebGL2, `&bias=1.4` för ögats anpassning i skugga (spelet gör det självt). `JS="kod"` körs i sidan före bilden. Env: `PAGE`, `WAIT`.
- `node tools/test/ev.cjs "<query>" "<js>"` – kör JS i kontrollvyn och skriver ut svaret.
- Kartdata byggs om med `tools/map/*.py` (se `PLAN.md`). Modeller: `tools/assets/*`.

- Fas E-prov (trafik, folk, polis): `tools/test/gata.cjs`, välj delar med `DEL=`.
- Polisbilar som måste vända i smala gator: `tools/test/polisvand.cjs` (`PLATS="x,z;x,z"`, `N=6`, `SPAR=8` skriver ut spåret för bilar som står still).
- Fas F-prov (farkoster): `tools/test/fordon.cjs`, `DEL=mc,bat,plan,heli,hopp,jet,polis,kop`.
- Fas G och H: `tools/test/turer.cjs` (turer, tåg), `ljud.cjs` (ljudnivåer), `uppdrag.cjs` (`UPPDRAG=id,id`), `lopp.cjs` (`DEL=telefon,vinka,siren,strip,centrum,redrock,mead,damm,tak`).
- Starta aldrig om dev-servern medan ett prov kör. Tunga delar körs var för sig, högst två webbläsare åt gången.
- Spela ett manus: `node tools/test/play.cjs "q=low&still" tools/test/hotell.cjs` (se `PLAN.md`).

- Shoppen (P), köp och teleport: `tools/test/shop.cjs` (`DEL=shop,kop,karta,flytt`). Vardagslivet: `tools/test/liv.cjs` (`DEL=klubb,gym,kapell,arkad,juvel,klinik,tatuering,bio,cirkus,pant,bank,ran`). Jobben: `tools/test/jobb.cjs` (`DEL=taxi,mat`, `N=2`). Minne: `tools/test/minne.cjs`. Dåligt nät: `tools/test/startfel.cjs` (starten), `natfel.cjs` (kartan, körs med `play.cjs`).
- Nya varor i shoppen: lägg till i `src/game/stock.ts` (fordon) eller `goods.ts`, ta foto med `node tools/test/varubilder.cjs bil|flyg|bat|klader [id]`. Titta på en bilmodell utan webbläsare: `python tools/assets/look_car.py`.
- Parkeringsrutor på tomma asfaltplaner: `python tools/map/rutor.py [x0 z0 x1 z1 i km]` (3 min för allt), körs om efter `build.py` eller `extra.py`. Starta om dev-servern om nya filer tillkom i `public/world/x`.
- Hotellens fasader i gatuplan: `src/world/podskin.ts` (`BY` = hotell → fasad). Trädgårdar och trottoarlampor: `tools/map/efterbygg.py`, sedan `lampspill.py`; körs efter `build.py`. Sist av allt `node tools/map/entretak.mjs` (hur djupa entrétaken får vara). Prov: `npx vitest run tests/gatan.test.ts tests/flyt.test.ts`.
- Nya butiker: en rad i listan `S` i `tools/map/shops.py`; `insida.cjs` tar också butiker (`insida.cjs utmapp klubb34,gym54 lobby`). Kör `npx vitest run tests/shops.test.ts`.
- Stadens vanliga butiker (22 555): kedjorna i `tools/map/chains.py`, byggs om med `python tools/map/autoshops.py` (2 min). Efter ändring: prova varje dörr med `SKRIV=0/3`, `1/3`, `2/3` `npx vitest run tests/auto.test.ts -t "hela kartan"` samtidigt, bygg om igen. I webbläsare: `tools/test/autobutik.cjs` (`PLATS=x,z`, `KEDJA=`, `BILD=1`).
- Panik vid skott: `tools/test/panik.cjs` (`DEL=folk,bil,skott,sikta,inne`). Ta polisbil, ambulans, brandbil: `tools/test/larm.cjs` (`DEL=tom,drag,trafik,station,siren`).
- Hur trafiken flyter (fart, köer, krockar på fem platser, 20 s): `tools/test/flode.cjs` (`PANIK=1`, `T=40`, `PLATSER=`). Kör före och efter varje ändring i `traffic.ts`. Provet stänger av polisen i den öppna sidan: ladda om med `/om` före polisprov.
- **Snabba prov:** `tools/test/oppen.cjs` håller en webbläsare med spelet öppen; kör manus och ta bilder med `curl localhost:5300/kor?f=…&ut=…` på några sekunder i stället för en minut.
- Livet på gatan (bänk, bankomat, tidning, buss, barer på Roman Plaza): `node tools/test/play.cjs "q=low&still" tools/test/ute.cjs 640 360` (`DEL=bank,atm,tidning,buss,bar,stol`, `BILD=1`). Körs mot dev-servern.
- Försvinner någons överkropp? `tools/test/kropp.cjs` (`DEL=resa,vild,bil`) kontrollerar benen hos alla i bild, varje bildruta. Dela aldrig med `dt` utan att pröva `dt > 0`: rutan efter en resa har tiden 0.
- Butiksgatorna i hotellen (tavla, handla, beställa, sitta vid bord, gondoltur): `tools/test/hotellgata.cjs` (`HOTELL=venetian`, `DEL=tavla,butik,mat,bord,gondol,folk`, `BILD=1`), körs med `play.cjs` eller `oppen.cjs`.
- Bilhall och superbilar: `tools/test/bilhall.cjs`, `superbil.cjs`.
- **Städer:** karta per stad i `public/nyc`, `public/la` (Las Vegas ligger i `public/world`). Bygg med `cd tools/map; STAD=nyc NP=2 python build.py chunks lista.json` (lista = `[[cx, cz], …]`), sedan `STAD=nyc python stadsdata.py`, `lampspill.py`, `streets.py`, `walk.py`, `aero.py`, `larm.py`, `siluett.py`. Kända hus: `kanda.py` (namn → fasad), `marken.py` (landmärken: skriver `hotels.json`, tar bort kartans egna hus, säger vilka block som ska byggas om). Prov: `STAD=nyc npx vitest run tests/stad.test.ts`.
- Husen läses ur ett sparat mellansteg: ändras `husrader()` (vilka hus som finns, höjder, delar) måste `STAD=nyc python build.py prep` köras före `chunks` (90 s; hela New York sedan 12 min med `NP=3`). Tunnelbanans stationer under mark finns i kartan som hus och sorteras bort där.
- Upphöjda tunnelbanan i New York: `tools/map/hogbana.py` räknar ut höjder, stålportaler, stationer och trappor (hamnar i blocken: `vb`, `te`, `sb`, `sv`, trappor = slag 4 i `fb`) och skriver tågens linjer med `STAD=nyc python hogbana.py` → `x/bana.json`. Ritas i `src/world/hogbana.ts`, tågen i `subway.ts` (läget räknas ur klockan, lika för alla online), åka i `src/game/tunnelbana.ts`. Prov: `node tools/test/play.cjs "city=nyc&q=low&still" tools/test/tunnelbana.cjs` (`STN="69 St"`, `BILD=1`).
- Motorvägar i dike: `dika()` i `tools/map/gator.py` gräver ur höjddatan där korta gatubroar korsar en motorväg (körs i `prep`). Trottoarer på vägbroar: `brotrottoar()`/`foty()` i `build.py`. Byggarbetsplatser: `tools/map/byggplats.py` → `xb`, `xv` → `src/world/byggplats.ts`. Prov: `npx vitest run tests/byggplats.test.ts`.
- `build.py chunks` skriver `MISSLYCKADES` och ger felkod om något kvarter kraschade: läs alltid sista raden.
- Smådelar i `K` (kortare än 4 m) ritas bara nära. Det som bär något stort (ben, pelare) måste ha en kant över 4 m, annars svävar det stora på håll.
- Gatsten: markslag 22 (`SETT`), läggs där kartan säger `surface=sett`; raderna ligger tvärs över gatan (riktningen i `at.y`). Målat stål = 23 (`STAL`). Nya hustyper läggs sist i `stilar.py`, blocken sparar numret.
- Butiker i en stad: `STAD=nyc python autoshops.py`, prova dörrarna med `STAD=nyc SKRIV=i/3 npx vitest run tests/auto.test.ts`, ta bort dåliga med `STAD=nyc BARA=bort python autoshops.py` (räknar inte om allt). Kedjornas namn per stad: `NAMN` i `chains.py`.
- Hus i städerna: grundformen i `stadshus.ts`, allt som sticker ut (balkonger, utskott, bilplatser, uppfarter, buskar) i `husdetaljer.ts`. Funktioner där anropas innan filens egna `let` hunnit köras: lägg sådana före `H.forEach`. Bostäder att köpa: `STAD=la python homes.py`, bygg sedan om blocken. Extra hus som hör till ett landmärke: `TILL` i `marken.py`.
- Träd och palmer: bladkort och bark byggs med `python tools/assets/trad.py hamta|bygg [namn]` och `node tools/assets/pack_trad.mjs [namn]` (korten sparas upp och ner: kvistens fot = rad 0), formerna i `src/world/plants.ts` (`HAR` = vilka som laddas per stad, `Blad` = ljus genom bladen).
- **Titta på ett landmärke på 2 sekunder, utan webbläsare:** `tools/form/form.sh la griffith ut.png [väderstreck | x y z yaw pitch fov] [bredd höjd]` (utan namn: lista; `FORM_FARDIG=1` hoppar över ombyggnaden; kräver Python med numpy). Gäller `nyc`, `la` och `vegas` (hotell och landmärken). Väggar som är vända inåt syns direkt: då ser man insidan av baksidan. Prov av alla landmärken: `npx vitest run tests/landmarken.test.ts`.
- Uppdragen i New York och Los Angeles: `src/game/stories.ts` (delar i `storykit.ts`). En robot spelar dem: `tools/test/stadsuppdrag.cjs` (`UPPDRAG=ny_tak,ny_final`, `BILD=1`), körs med `oppen.cjs`. Uppdragens `hour` och `sky` ställer klockan och vädret, `person()` klär folk med `setLook`.
- Ramper från kajen till flytbryggorna: `landgang()` i `tools/map/aero.py` (`gang` i `aero.json`), ritas i `ramps()` i `src/world/aero.ts`. Gångvägar över vatten och helikopterplattor på pålar: `dack()` i `gator.py`.
- Utsikten från luften: `STAD=la NP=3 python tools/map/fjarrhus.py` (körs från `tools/map`, efter varje `build.py chunks`; enkla hus och träd i rutor om 2 km, `h/` och `h.json`, ritas i `src/world/fjarrhus.ts` bara när kameran är över taken) och `horisont.py` (berg och hav utanför kartan, bara om terrängen ändras). Gatlyktor på håll ritas av `src/world/citylights.ts` i spelet, inte i kontrollvyn. Fönster på håll: `gnistra()` i `worldmat.ts`. Prov: `npx vitest run tests/utsikt.test.ts`.
- Los Angeles River och de andra betongrännorna: `tools/map/flod.py` (markslag 24 `KANAL`, 25 `RANN`, riktningen räknas i `surface()` i `chunkBuild.ts`), utseendet i blocket `flod` i `worldmat.ts`.
- Allt fast som sticker över en kvartersgräns (broar, räcken, väggar) registreras också på andra sidan (`spill` i `physics/collide.ts`). Prov: `npx vitest run tests/grans.test.ts`.
- `userData.must`: `true` = ritas alltid direkt, `1` = direkt men skuggan får vänta. Mark, hus och vatten har 1, annars blir det hål när man flyger fort.
- Arenor: `src/world/arena.ts` (`arena()` = läktare runt en plan, `baseboll()` + `ritaBas()`). Plan mark utan träd under ett landmärke: `FRI` i `marken.py`, kvarteren måste byggas om efteråt.
- Bilder i en stad: `node tools/test/stadvy.cjs 800 450` håller en vy öppen på port 5301 (`curl "localhost:5301/bild?ut=…&x=…"`, `/om`, `/slut`). Resan mellan städer: `tools/test/resa.cjs` (`DEL=ut,ny,hem`, `TILL=la`).
- I New York och Los Angeles är husens fasad en annan (`cityFacade`, `src/data/stilar.json`). `ST()` fungerar bara i `facadeMaterial()`, som landmärkena får i `city.ts`.
- Hål i en skiva (`skiva()` i `nyc.ts`): portar som når marken blir en del av ytterkonturen, annars fylls hålet igen.
- F3 i spelet visar bilder/s och vad som orsakade senaste hacken. Samma siffror skickas anonymt till `/perf` på vår server och syns i Railways logg som rader med `PERF` (kan stängas av i menyn).
- Vapenaffär och skjutbana: `tools/test/vapen.cjs` (`DEL=affar,bana,kop,ute`).
- Online med två webbläsare: `npm run build`, `PORT=5188 npm start`, `URL=http://localhost:5188 node tools/test/online.cjs utmapp` (`DEL=chatt,rum,bil,tom,skott`). Ändras vapnens siffror i `gundefs.ts` ska `server/arms.mjs` ändras likadant (testas).
- Bilder inne i många hotell: `node tools/test/insida.cjs utmapp luxor,paris lobby,standard` (`W=640`, `VY=`, `RUM=hall,cas`, `BAK=1` = även bakåt).
- Gå genom hotellen: `HOTELL=venetian,luxor node tools/test/play.cjs "q=low&still" tools/test/inne.cjs 480 270` (`BILD=1`).
- Figurer: `node tools/test/figur.cjs utmapp namn 'fig=m1:g1.3,w1:idle4,m5:work-deal&fd=4'`; utan webbläsare: `python tools/assets/look_human.py ut.png hel|halv|ansikte m1 w1`. Byggs med `human.py` och `pack_humans.mjs` (två–tre åt gången, ca 1 min var). Miner utan webbläsare: `MIN="blink=1,jaw=.5,smile=1,brow=1,yaw=.3" python tools/assets/look_human.py ut.png nara w1` (`brost` = halsringning och sömmar). Prov: `npx vitest run tests/ansikte.test.ts` och i spelet `tools/test/ansikte.cjs`.
- Hattar, kepsar, glasögon: passas in efter `src/gfx/heads.ts` (`python tools/assets/heads.py` när en figur byggts om). Titta: `tools/test/hattar.cjs` (`RAD="m1:keps,m5:stetson+solglas;w1,w7"`, `NAMN=`). Hud under tröjan tas bort av `tools/assets/trim.py`; packa bara formen: `BARA=form node tools/assets/pack_humans.mjs`.
- Gå in genom dörrar: `tools/test/dorr.cjs` (`HOTELL=venetian,luxor`, `INIT=tools/test/pipehook.js` visar vilka grafikprogram som byggs under spel, `BILD=1`).
- Fart: `tools/test/prestanda.cjs` (`DEL=still,kor,profil,hack,resa`), `skrivet.cjs` (vad som skickas till grafikkortet per bild), `pass.cjs` (ritanrop per pass). `game.blind = true` (i `step`) hoppar över ritningen.

## Teknik att känna till
- Grafikkortet tillåter 16 värden mellan hörn och bildpunkt (varyings). Läs instansdata med `textureLoad` i bildpunkten i stället för att lägga till fler.
- `DynamicDrawUsage` skickas om vid varje ritning: använd aldrig den, sätt `needsUpdate` i stället. Tabeller som sällan ändras ligger i gruppen `TABS` (`gfx/globals.ts`) och kräver `TABS.needsUpdate = true`.
- `gfx/slim.ts` hoppar över föremål som inte ändrats. Därför måste varje eget `uniform()` i ett MeshStandardNodeMaterial ligga i `renderGroup` (`.setGroup(renderGroup)`) eller i `TABS`; annars syns ändringen inte. Undantag: `material.userData.live = true`.
- Rum byggs i `world/roomWorker.ts` (ritning i `roomplan.ts`, packning i `roombake.ts`). Ritningen körs två gånger, i tråden och "torrt" på huvudtråden (`DRY.on`): den måste ge samma svar varje gång (inget `Math.random`, inget som läser sidan). Halvflyttal: använd `asHalf`, aldrig `Float16BufferAttribute`.
- `gfx/heal.ts`: ett fel mitt i en ritning gav svart skärm för alltid (three blir halvfärdigt). `safe()` lägger tillbaka läget, `live.ts` hoppar över trasiga föremål. Rita aldrig utanför `safe()`. Byts formen (`mesh.geometry = …`) på något som står still måste `slim.ts` märka det. Prov: `tools/test/hel.cjs`.
- `gfx/live.ts`: grafikprogram byggs asynkront, nya former skickas i portioner (`stage`, `feed`). Engångsbilder (speglar, PMREM) måste köras med `now()` eller `whole()`. Bakom svart skärm: `sendAll` + `LIVE.limit = false`.
- Rummens mönster (`gfx/art.ts`, nummer i `gfx/pat.ts`) ligger i äkta if-grenar med fyra färger per rad (`ib.art`, högst 15 rader per rum, `setPals`). Hotellens utseende ändras i `inrelook.ts` eller i `tools/assets/inre_gen.py` (skapar `inrerest.ts`). Ytor skrivs `"mönster:färger:råhet:ljus:skala:metall"`.
- Hotellens planlösning: `inreplaner.ts` (en per hotell) byggs av `inreplan.ts`. Allt som bara ritas får hoppas över i torrkörningen, men väggar, folk, saker, ljuszoner måste bli lika (testas). Rummets färglista (`ib.pals`) tas alltid från tråden.
- Planprov: `npx vitest run tests/plan.test.ts tests/torr tests/sikt.test.ts` (30 s).
- Studsat ljus inne: `world/roomglow.ts` (räknas i rummets tråd, tabellen `ROOM.glow`, `ZN` = 11 ljuszoner i `roommat.ts`). Titta utan webbläsare: `tools/test/glow.py`. Inomhusljusets styrka styrs av lampornas värden, exponeringen räknas bort.
- Listverk, pilastrar, ramar: `world/listverk.ts` (bara utseende, hoppar över torrkörningen). Snidade eller smala mönster måste tonas bort på håll (`fwidth`), annars flimrar de.
- Målningar: `tools/assets/konst.json` (lager → filnamn på Commons), `konst.py hamta|bygg`, `node tools/assets/pack_konst.mjs [lager]`, `konst_lista.py` (skriver `ASSETS.md`), vilka som hänger var i `world/konst.ts`. Välj inga nakna motiv, bara konstnärer döda för mer än 70 år sedan. Prov: `npx vitest run tests/konst.test.ts`.
- Spelautomater: 16 egna spel ritas av `node tools/assets/automater.cjs` + `pack_konst.mjs spel,spel2,spel3` (lager 4–6 i tavlornas fält), mönstret `PAT.slot` i `roommat.ts` (`at.w` = spel + slump, råheten = vilken skärm), formerna `slot` och `slotTall` i `lobby.ts`.
- Bilder av rum måste vänta tills `game.inside.cur.rt` finns (rummets spegling), annars ser speglar svarta och golv matta ut.
- Statyer: `tools/assets/staty.py` (`dam krus kejsare farao`), sätts ut med `statue()` i `inrebits.ts`. `b.model('namn#1', …)` tar den enklare formen (nivå 1).
- Hotelltornens fönster: `Style.pier` i `gfx/facade.ts`, per hotell i `TOWER` i `hotelkit.ts`.
- Butiksgator i hotell: `inrestreet.ts` (sevärdheter `grandcanal`, `marco`, `rue`, `nystreet`, `forumstreet`, `mall`, `foodhall`, `dining`), lokalerna i `butik.ts` (`strip` lägger dem på rad, `TENANTS` = namn). Slump för logik och slump för dekor är två olika (`r` och `v`), annars skiljer sig torrkörningen. Saker som rör sig i ett rum: `ib.movers` (egna delar i `Space.parts`), rörelsen i `gondol.ts`.
- Rum som inte syns ritas inte (`world/sight.ts`). Varje bit i ett entréplan vet sitt rum (`userData.rum`), därför måste ljuszoner skapas medan just det rummet byggs (`zof` i `inreplan.ts`). `Space.sees(x, y, z)` svarar om en plats syns.
- `Kit.lathe` och `turn`: skriv punkterna nerifrån och upp på utsidan, annars vänds ytan inåt och man ser igenom den (`tests/svarv.test.ts`).
- `sheet()` i `inrebits.ts`: framsidan är du × dv, `flip` vänder. En vägg som börjar på y ≤ 0 går av sig själv ner till lägsta marken (`HB.low`), en som börjar på podietaket (`onPod`) gör det där den hänger utanför podiet.
- Ansikten: `M0..M2` i figurfilen = fyra rörelser (ögonlock, käke, leende, bryn) à tre tal; ögonens egna hörn använder plats 1 och 2 till blickens vridning. Styrkorna ligger i figurens rad i tabellen (`NB*3+5`, `NB*3+6`). Ny figurfil måste ha dem. Hudbildens alfa = brynens mask på folk som färgas om. Full storlek på bilderna läses ur `HI` i `human.py` (npm-paketet i `ASSETS.md`), annars de små.
- Ogiltiga tal (NaN) måste stoppas med `clean()` i `gfx/clean.ts` (läser bitarna; vanliga jämförelser räknas bort på Apple).
- SwiftShader (testmiljön) räknar alla grenar i en if-sats; därför lindar `branch()` dem i slingor när `SOFT.on`.
- Laddade KTX2-bilder släpper sin kopia i datorns minne efter uppladdning (`lean()` i `gfx/textures.ts`): de går inte att klona eller skicka om efteråt.
- Byt aldrig ut `scene.environment` mot en ny textur (alla program byggs om, flera sekunders stopp): återanvänd samma.
- Tungt arbete per kvarter görs i `chunkWorker.ts`, inte på huvudtråden. `Engine.warm()` bygger grafikprogrammen bakom laddningsbilden.
- Slumpfrön i shaders måste avrundas (`round(at.y * 16) / 16`): interpolerade tal skiljer sig mellan pixlar och ger flimmer.
- Hotellens rum-låda kan gå ut under gatan. Bilar inne (bilhallar, garage) måste ha `veh.place = 1`, annars klipps de bort i rummet; på taket och i egna hus är `ROOM.own` 1 och alla bilar syns.
- Bara ett inomhusrum (`Space`) är aktivt åt gången. Yttre material klipps med `cutInside`, inre med `throughDoor`.
- Koordinater: origo LV Blvd/Flamingo (36.11478, −115.17279). x = öster, z = **söder**, y = upp, 1 enhet = 1 m, y0 = 630 m. Block om 500 m. `src/core/geo.ts`.
- Ljusenheter: 1 = 1 klux / 1 knit. Självlysande ytor på natten skalas med `G.lamp` (1 = vitt på skärmen vid nattexponering), på dagen med verkliga knit. Reflekterat stadsljus kommer från ljusfältet (`cityLight`, 2×2 km fönster runt spelaren).
- Ytor: `at = (stil, frö, höjd, del)` för fasader, `at = (råhet, metall, natt-ljus, dag-ljus)` för `Kit`. Väggars uv.x räknas från A till E så att T = (n.z, 0, −n.x).
- TSL: skriv delade uttryck, inte `Fn` med `assign`, så att färg/råhet/normal/ljus delar beräkning. `N = any` i `gfx/worldmat.ts`.
- Vite cachar listan över filer i `public/` vid start: **starta om dev-servern när nya filer läggs där.**
- I testmiljön finns ingen riktig grafikprocessor. fps kan inte mätas där; mät ritanrop, trianglar och CPU-tid och säg det ärligt. `tools/test/gpu-canvas.js` gör att WebGPU-bilder kan läsas ut.
- Husens smådetaljer delas i 4×4 rutor per kvarter (`rutor()` i `meshbuild.ts`) och ritas bara nära kameran (`World.trim`). Stora ytor ligger i en egen bit som alltid ritas. Prov: `tests/rutor.test.ts`.
- Molnen räknas om i 24 steg när ljuset ändras. Hoppar klockan mer än 0,4 h görs allt direkt (`Sky.jump`), annars syns gamla moln.
- Skriv inga e-postadresser eller andra personuppgifter i kod, commit eller nätanrop.
