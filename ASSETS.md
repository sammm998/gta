# Källor och licenser
| Resurs | Källa | Licens | Används till |
|---|---|---|---|
| Vägar, byggnader, vatten, spår, gatunamn | OpenStreetMap via Daylight v1.58 och Overture Maps 2026-12-16.0 (AWS Open Data) | ODbL – "© OpenStreetMap contributors" visas i spelet | `public/world/c`, `nav.bin`, `hotels.json`, `lamps.bin`, `auto.bin` |
| Terräng | USGS 3DEP 1/3" | Public domain | `terrain.bin`, blockens höjder |
| Satellitbild (fjärrterräng) | Sentinel-2 L2A 2024-06-28 (AWS Open Data) | "Contains modified Copernicus Sentinel data 2024" | `public/world/sat` |
| Berg och land utanför kartan, alla tre städerna | Höjder: USGS 3DEP 1" (bucket `prd-tnm`). Färg: Sentinel-2 L2A, maj–september 2024 (AWS Open Data, `sentinel-cogs`), rutorna står i `SCEN` i `tools/map/horisont.py` | Public domain / "Contains modified Copernicus Sentinel data 2024" | `horisont.bin`, `sat/horisont.webp` i `public/world`, `public/nyc`, `public/la` |
| New York och Los Angeles: vägar, hus, vatten, spår, höjder | samma tre källor som ovan (OpenStreetMap via Overture Maps, USGS 3DEP, Sentinel-2) | samma villkor | `public/nyc`, `public/la` |
| Reklambilder på Times Square | egna, ritade av `tools/assets/storads.cjs` | egna | `public/tex/reklam.ktx2`, `reklam2.ktx2` |
| Material (asfalt, betong, puts, mattor …) | Poly Haven, namnen finns i `tools/assets/layers.json` | CC0 | `public/tex` |
| Modeller (möbler, växter, gatusaker …) | Poly Haven, namnen finns i `tools/assets/fetch_models.py` | CC0 | `public/models` |
| Trädens blad och bark i de tre städerna | Poly Haven: bladbilder ur modellerna `jacaranda_tree` och `island_tree_01`, bark `japanese_sycamore`, `bark_brown_01`, `bark_brown_02`, `palm_tree_bark`. Kvistarna och palmbladen är egna, satta ihop av `tools/assets/trad.py` | CC0 | `public/tex/trad` |
| Lejon, frihetsgudinna, sfinx | Egna, skulpterade av `tools/assets/sculpt.py` | Eget arbete | `public/models` |
| Människokropp, hår, kläder, hud | MakeHuman/MPFB2 grundpaket | CC0 | `public/models/human` |
| Spelautomaternas bilder (`spel`, `spel2`, `spel3`): 16 påhittade spel, 64 symboler, jackpottavlor | Egna, ritas av `tools/assets/automater.cjs` | eget | `public/tex/konst/spel*.ktx2` |
| Marmorstatyer (`staty_dam`, `staty_kejsare`, `staty_krus`, `staty_farao`) | Egna, `tools/assets/staty.py`; ansikten och händer formas ur MakeHumans CC0-figurer, kläder och hår är egna | CC0 / eget | `public/models/staty_*.glb` |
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

## Målningar på hotellens väggar och tak
Bilder av gamla målningar, hämtade från Wikimedia Commons (`commons.wikimedia.org/wiki/File:<namn>`). Alla konstnärer är döda sedan länge, verken är fria (public domain). Hämtas av `tools/assets/konst.py`, packas av `pack_konst.mjs`, ligger i `public/tex/konst`.

| Fil | Målningar (filnamn på Commons) |
|---|---|
| `tak_himmel` | Giovanni Battista Tiepolo - Allegory of Virtue and Nobility - Google Art Project |
| `tak_venedig` | Trionfo dell'Aurora - Affresco soffitto salone nobile Villa Baglioni Massanzago |
| `rom` | Lawrence Alma-Tadema - The vintage festival - Google Art Project; Sir Lawrence Alma-Tadema, R.A., O.M. - Sappho and Alcaeus - Google Art Project; Albert Bierstadt - Roman Fish Market. Arch of Octavius - Google Art Project; Lawrence Alma-Tadema - A Roman studio (1874) |
| `paris` | Pierre-Auguste Renoir - Luncheon of the Boating Party - Google Art Project; Auguste Renoir - Dance at Le Moulin de la Galette - Google Art Project; Auguste Renoir - Pont Neuf, Paris - Google Art Project; Pierre-Auguste Renoir, French - The Grands Boulevards - Google Art Project |
| `nackros` | Claude Monet - Water Lilies - Google Art Project; Claude Monet - The Water Lilies - Morning - Google Art Project; Claude Monet - The Water-lily Pond - Google Art Project; Claude Monet - Water Lilies and Japanese Bridge - Google Art Project |
| `egypten` | David Roberts (1796-1864) - A Street in Cairo, Egypt - THC0064 - Royal Holloway, University of London; David Roberts (1796-1864) - A View in Cairo - RCIN 403602 - Royal Collection |
| `vast` | Albert Bierstadt - Among the Sierra Nevada, California - Google Art Project; Albert Bierstadt - A Storm in the Rocky Mountains, Mt. Rosalie - Google Art Project; Albert Bierstadt - Emigrants Crossing the Plains (1867); Albert Bierstadt - Rocky Mountains, Lander's Peak (1863) |
| `japan` | Katsushika Hokusai - Fine Wind, Clear Morning (Gaifū kaisei) - Google Art Project; Katsushika Hokusai - Shower Below the Summit (Sanka hakuu), from the series Thirty-six Views of Mount Fuji (Fugaku sanjur... - Google Art Project; Mt Fuji from Lake Ashi in Hakone (CBL J 2179) |
| `modern` | Composition VII - Wassily Kandinsky, GAC; Gelb-Rot-Blau, by Wassily Kandinsky; Franz Marc - The Bewitched Mill - Google Art Project |
| `newyork` | Childe Hassam - Washington Arch, Spring - Google Art Project; Frederick Childe Hassam - Late Afternoon, New York, Winter - Google Art Project; Childe Hassam - Rainy Day, Boston - Google Art Project |
| `saga` | Edmund Blair Leighton - In Time of Peril - Google Art Project; J.M.W. Turner - Alnwick Castle - Google Art Project; Joseph Mallord William Turner - Harlech Castle, from Twgwyn Ferry, Summer's Evening Twilight - Google Art Project |
| `cowboy` | Frederic Remington - The Herd Boy - Google Art Project; Charles M. Russell 'Round-Up on the Musselshell, 1919; Russell - carson-s-men-1913 |
| `djungel` | Henri Rousseau - La Bohémienne endormie - Google Art Project; Henri Rousseau - The Waterfall - Google Art Project |
| `rom2` | David Roberts (1796-1864) - Ruins of the Roman Forum - OP212 - Wolverhampton Art Gallery; David Roberts (1796-1864) - The Forum, Rome, Italy - 719 - Guildhall Art Gallery; 1735 Panini Fantasielandschaft mit römischen Monumenten Gemäldegalerie Berlin anagoria |
| `venedig2` | Canaletto (1697-1768) (studio of) - Venice, Entrance to the Cannaregio - NG1058 - National Gallery; Pierre Auguste Renoir - The Piazza San Marco, Venice - Google Art Project |
| `paris2` | Claude Monet - Poppy Field - Google Art Project; Claude Monet - The Luncheon - Google Art Project; Claude Monet - Regattas at Argenteuil - Google Art Project; Georges Seurat - A Sunday on La Grande Jatte -- 1884 - Google Art Project |
| `modern2` | Black Spot - Wassily Kandinsky; Franz Marc - The Bewitched Mill - Google Art Project; Gustav Klimt - Attersee - Google Art Project |
| `japan2` | Vincent van Gogh - Almond blossom - Google Art Project; Vincent van Gogh - Bloeiende pruimenboomgaard- naar Hiroshige - Google Art Project; Vincent van Gogh - Brug in de regen- naar Hiroshige - Google Art Project |
| `slott` | Joseph Mallord William Turner - Crichton Castle (Mountainous Landscape with a Rainbow) - Google Art Project; David Roberts (1796-1864) - Edinburgh Castle from the Grassmarket - TWCMS , B8114 - Laing Art Gallery; David Roberts (1796-1864) - The Château at Chambord, France - CP-TR 159 - Cooper Gallery |
| `venedig` | Canal, Giovanni Antonio - Venice- A Regatta on the Grand Canal - NG; Canaletto (1697-1768) - Venice, The Doge's Palace and the Riva degli Schiavoni - NG940 - National Gallery; Canaletto (1697-1768) (studio of) - Venice, S. Pietro in Castello - NG1059 - National Gallery; Canaletto - The Grand Canal with S. Simeone Piccolo - National Gallery (2) |
| `tak_gudar` | PalazzoSandi ceiling by Tiepolo |
| `blommor` | Vincent van Gogh - Irises - Google Art Project; Pierre-Auguste Renoir - Mixed Flowers in an Earthenware Pot - Google Art Project; Claude Monet - Flower Beds at Vétheuil - Google Art Project; Claude Monet - Peony Garden - Google Art Project |
| `hav` | Joseph Mallord William Turner - Fishermen at Sea - Google Art Project; Joseph Mallord William Turner (British - Van Tromp, Going About to Please His Masters - Google Art Project; Winslow Homer - Breezing Up (A Fair Wind) - Google Art Project; Hovhannes Aivazovsky - The Ninth Wave - Google Art Project |
| `tak_venedig2` | Tiepolo - Virtue and Nobility, Palazzo Gallarati Scotti |

## Målningar i konstmuseerna
Foton av verken i museerna (`src/world/museum.ts`), samma källa och samma fria status som ovan. Beskärs av `tools/assets/museum.py`, ligger i `public/tex/museum`, texterna är egna (`src/data/tavlor.ts`).

| Bild | Filnamn på Commons |
|---|---|
| `vintage` | Lawrence Alma-Tadema - The vintage festival - Google Art Project |
| `sappho` | Sir Lawrence Alma-Tadema, R.A., O.M. - Sappho and Alcaeus - Google Art Project |
| `fiskmarknad` | Albert Bierstadt - Roman Fish Market. Arch of Octavius - Google Art Project |
| `ateljen` | Lawrence Alma-Tadema - A Roman studio (1874) |
| `roddarna` | Pierre-Auguste Renoir - Luncheon of the Boating Party - Google Art Project |
| `galette` | Auguste Renoir - Dance at Le Moulin de la Galette - Google Art Project |
| `pontneuf` | Auguste Renoir - Pont Neuf, Paris - Google Art Project |
| `boulevard` | Pierre-Auguste Renoir, French - The Grands Boulevards - Google Art Project |
| `nackros` | Claude Monet - Water Lilies - Google Art Project |
| `bron` | Claude Monet - Water Lilies and Japanese Bridge - Google Art Project |
| `kairo` | David Roberts (1796-1864) - A Street in Cairo, Egypt - THC0064 - Royal Holloway, University of London |
| `kairo2` | David Roberts (1796-1864) - A View in Cairo - RCIN 403602 - Royal Collection |
| `komombo` | David Roberts (1796-1864) - Ruins of the Temple, Kom Ombos, Upper Nile, Egypt - 52 - Touchstones Rochdale |
| `kolosser` | David Roberts - Colossi, Thebes, Egypt - 1953P309 - Birmingham Museums Trust |
| `sierra` | Albert Bierstadt - Among the Sierra Nevada, California - Google Art Project |
| `storm` | Albert Bierstadt - A Storm in the Rocky Mountains, Mt. Rosalie - Google Art Project |
| `emigranter` | Albert Bierstadt - Emigrants Crossing the Plains (1867) |
| `lander` | Albert Bierstadt - Rocky Mountains, Lander's Peak (1863) |
| `vagen` | Katsushika Hokusai - Thirty-Six Views of Mount Fuji- The Great Wave Off the Coast of Kanagawa - Google Art Project |
| `rodafuji` | Katsushika Hokusai - Fine Wind, Clear Morning (Gaifū kaisei) - Google Art Project |
| `regnfuji` | Katsushika Hokusai - Shower Below the Summit (Sanka hakuu), from the series Thirty-six Views of Mount Fuji (Fugaku sanju |
| `komp7` | Composition VII - Wassily Kandinsky, GAC |
| `gulrodbla` | Gelb-Rot-Blau, by Wassily Kandinsky |
| `kvarnen` | Franz Marc - The Bewitched Mill - Google Art Project |
| `ravarna` | Franz Marc - The Foxes - Google Art Project |
| `bagen` | Childe Hassam - Washington Arch, Spring - Google Art Project |
| `vinter` | Frederick Childe Hassam - Late Afternoon, New York, Winter - Google Art Project |
| `regnboston` | Childe Hassam - Rainy Day, Boston - Google Art Project |
| `fara` | Edmund Blair Leighton - In Time of Peril - Google Art Project |
| `shalott` | John William Waterhouse - The Lady of Shalott - Google Art Project |
| `alnwick` | J.M.W. Turner - Alnwick Castle - Google Art Project |
| `herde` | Frederic Remington - The Herd Boy - Google Art Project |
| `roundup` | Charles M. Russell 'Round-Up on the Musselshell, 1919 |
| `carson` | Russell - carson-s-men-1913 |
| `gorilla` | Henri Rousseau - Tropical Landscape, American Indian Struggling with a Gorilla Google Art Project |
| `zigenerska` | Henri Rousseau - La Bohémienne endormie - Google Art Project |
| `vattenfall` | Henri Rousseau - The Waterfall - Google Art Project |
| `karneval` | Henri-Julien-Félix Rousseau, French - Carnival Evening - Google Art Project |
| `forum` | David Roberts (1796-1864) - Ruins of the Roman Forum - OP212 - Wolverhampton Art Gallery |
| `forum2` | David Roberts (1796-1864) - The Forum, Rome, Italy - 719 - Guildhall Art Gallery |
| `panini` | 1735 Panini Fantasielandschaft mit römischen Monumenten Gemäldegalerie Berlin anagoria |
| `petersk` | David Roberts (1796-1864) - Rome, St Peter's and Castel St Angelo - LEEAG.PA.1939.0012.0002 - Temple Newsam |
| `himmelsfard` | Venice The Basin of San Marco on Ascension Day |
| `cannaregio` | Canaletto (1697-1768) (studio of) - Venice, Entrance to the Cannaregio - NG1058 - National Gallery |
| `sanmarco` | Pierre Auguste Renoir - The Piazza San Marco, Venice - Google Art Project |
| `kanalen` | Claude Monet - Grand Canal, Venise (1908) - Fine Arts Museums of San Francisco |
| `vallmo` | Claude Monet - Poppy Field - Google Art Project |
| `lunchen` | Claude Monet - The Luncheon - Google Art Project |
| `segel` | Claude Monet - Regattas at Argenteuil - Google Art Project |
| `jatte` | Georges Seurat - A Sunday on La Grande Jatte -- 1884 - Google Art Project |
| `improv` | Improvisation 14 - Wassily Kandinsky, GAC |
| `flacken` | Black Spot - Wassily Kandinsky |
| `attersee` | Gustav Klimt - Attersee - Google Art Project |
| `mandel` | Vincent van Gogh - Almond blossom - Google Art Project |
| `plommon` | Vincent van Gogh - Bloeiende pruimenboomgaard- naar Hiroshige - Google Art Project |
| `bronregn` | Vincent van Gogh - Brug in de regen- naar Hiroshige - Google Art Project |
| `blaregn` | Claude Monet - Wisteria - Google Art Project |
| `barnard` | Joseph Mallord William Turner - Barnard Castle - Google Art Project |
| `crichton` | Joseph Mallord William Turner - Crichton Castle (Mountainous Landscape with a Rainbow) - Google Art Project |
| `edinburgh` | David Roberts (1796-1864) - Edinburgh Castle from the Grassmarket - TWCMS , B8114 - Laing Art Gallery |
| `regatta` | Canal, Giovanni Antonio - Venice- A Regatta on the Grand Canal - NG |
| `castello` | Canaletto (1697-1768) (studio of) - Venice, S. Pietro in Castello - NG1059 - National Gallery |
| `simeone` | Canaletto - The Grand Canal with S. Simeone Piccolo - National Gallery (2) |
| `irisar` | Vincent van Gogh - Irises - Google Art Project |
| `bukett` | Pierre-Auguste Renoir - Mixed Flowers in an Earthenware Pot - Google Art Project |
| `vetheuil` | Claude Monet - Flower Beds at Vétheuil - Google Art Project |
| `pioner` | Claude Monet - Peony Garden - Google Art Project |
| `fiskare` | Joseph Mallord William Turner - Fishermen at Sea - Google Art Project |
| `vantromp` | Joseph Mallord William Turner (British - Van Tromp, Going About to Please His Masters - Google Art Project |
| `brisen` | Winslow Homer - Breezing Up (A Fair Wind) - Google Art Project |
| `vagen9` | Hovhannes Aivazovsky - The Ninth Wave - Google Art Project |
