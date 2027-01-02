"""Las Vegas hotell på sina verkliga tomter, byggda efter hur de ser ut i verkligheten.
Skriver tools/map/hotels.json (vilka OSM-byggnader som ersätts) och public/world/hotels.json (geometri).
"""
import json, math, pickle, sys
import numpy as np, shapely, shapely.ops
from shapely.geometry import Point, Polygon, LineString, box
from shapely.geometry.polygon import orient
from shapely import affinity
from build import CACHE, OUT, ROOT, polys, ll2xz
import build

# ANVÄNDARENS BESLUT 2026-12-28: hotellen ska se ut som de verkliga (inte påhittade). Arkitekturen byggs efter hur husen ser ut
# från gatan; namnen skrivs i egen typografi (inga kopierade logotyper) och kan bytas här om spelet ska publiceras.
# facade: glass | grid | bands | fins | terrace | deco | arch | classic | screen     crown: flat | step | domes | slope | cornice | pediment | mansard
# id, namn, undertitel, beskrivning, facade, krona, [vägg, glas, accent, neon], podie-id, torn-id, extra
H = [
 ('strat', 'THE STRAT', 'Hotel, Casino & Tower', 'vitt betongtorn på tre ben, 350 m', 'grid', 'flat', ['e6ddd0', '4a5a66', 'b8322c', 'ff3a30'], ['976119cd'], [], dict(feature='strat', at=[1555, -3621], skip=['d7a1dd64'], gen=[[1582, -3712, 26, 100, .45, 78]], hp=16)),
 ('sahara', 'SAHARA', 'Las Vegas', 'vitt med mässing', 'grid', 'flat', ['ece6da', '4b5a62', 'b48a4a', 'ffb45a'], ['c3977965'], ['baee950b'], dict(gen=[[1555, -3085, 74, 22, 0, 88], [1420, -2990, 22, 62, 0, 78]], hp=14)),
 ('fontainebleau', 'FONTAINEBLEAU', 'Las Vegas', 'svept blått glas', 'glass', 'flat', ['c9d6e2', '3f6d94', 'e8eef4', '6fb4ff'], ['cd8d2ed7'], ['38e5430e'], dict(hp=26)),
 ('circus', 'CIRCUS CIRCUS', 'Hotel & Casino', 'rosavitt cirkustält', 'grid', 'flat', ['f1e3e2', '6b6f78', 'e2487f', 'ff5aa0'], ['78cbdc76'], [], dict(feature='circus', at=[816, -2462], dome=[563, -2572], skip=['8083e454'], gen=[[724, -2652, 88, 21, .43, 88], [694, -2568, 21, 74, .43, 62]], hp=13)),
 ('resorts', 'RESORTS WORLD', 'Las Vegas', 'rött glas och LED-fasad', 'glass', 'flat', ['5a1d20', '6e2a2a', 'd4483c', 'ff4a3c'], ['76835a4e'], [], dict(feature='led', star=[582, -2282, 27, 206, [(-152, 28), (104, 130)]], hp=20)),
 ('trump', 'TRUMP', 'International Hotel', 'guldglas', 'glass', 'cornice', ['b48a3e', 'a37a30', 'e2bd6a', 'ffcf6b'], [], ['67cafaa0'], dict(ht=190, hp=12)),
 ('encore', 'ENCORE', 'Las Vegas', 'svept bronsglas', 'bands', 'slope', ['e9dcc6', '6b3f26', 'e9dcc6', 'ffb873'], ['ccf87370'], ['516e1050'], dict(hp=16)),
 ('wynn', 'WYNN', 'Las Vegas', 'svept bronsglas', 'bands', 'slope', ['e9dcc6', '6b3f26', 'e9dcc6', 'ffb873'], ['d2c10c70', '722c8442'], ['15c05719'], dict(hp=16, feature='wynn')),
 ('fashion', 'FASHION SHOW', 'Shopping', 'molnet av stål', 'screen', 'flat', ['d6d6d4', '4a5660', 'c8ccd0', 'ffffff'], ['d8a2af03'], [], dict(feature='cloud', at=[330, -1375], hp=17, shop=1)),
 ('ti', 'TREASURE ISLAND', 'TI', 'terrakotta och lagun med skepp', 'grid', 'cornice', ['e2a184', '5a5a60', 'f3dcc6', 'ff7d4a'], ['c2c92b08'], [], dict(feature='ships', at=[205, -1075], star=[98, -1112, 23, 108, [(52, -58), (22, 74), (-74, -18)]], hp=15)),
 ('palazzo', 'THE PALAZZO', 'at The Venetian', 'italiensk kalksten', 'classic', 'cornice', ['e6d6b6', '5a6468', 'cdb88e', 'ffd48a'], ['29f4c55c'], ['91f655d5'], dict(hp=22)),
 ('venetian', 'THE VENETIAN', 'Las Vegas', 'Dogepalatset, klocktornet, Rialtobron och kanalerna', 'classic', 'cornice', ['ead9ba', '5a6468', 'd9b98c', 'ffcf86'], ['5edcd1bd'], ['cd5d96a1', '3820bc28'], dict(feature='venice', at=[225, -790], hp=18, skip=['181a8cb8'])),
 ('expo', 'VENETIAN EXPO', 'Convention', 'mässhallar', 'grid', 'flat', ['d9cbb0', '4c565c', 'c0ac86', 'ffd48a'], ['0a0ea620'], [], dict(hp=16, shop=2)),
 ('mirage', 'THE MIRAGE', 'Las Vegas', 'vitt och guld, tre vingar, vulkan', 'bands', 'flat', ['f4f1ea', 'a9843c', 'd9b257', 'ffc24d'], ['080cfc4c'], [], dict(feature='volcano', at=[12, -745], star=[-226, -737, 24, 112, [(-122, 8), (76, -66), (66, 88)]], hp=12)),
 ('harrahs', "HARRAH'S", 'Las Vegas', 'beige med karnevalslila', 'grid', 'cornice', ['e6d7bd', '55606a', '7a3f9a', 'b06bff'], ['b5d5e425'], ['8e0bd4a0', 'a0e9b6ef'], dict(hp=15)),
 ('linq', 'THE LINQ', 'Hotel + Experience', 'vitt och färgat ljus', 'grid', 'flat', ['ededec', '3c4654', 'ff4f9a', 'ff4f9a'], ['672dbc1f'], ['3047a565'], dict(hp=14, th=60)),
 ('flamingo', 'FLAMINGO', 'Las Vegas', 'rosa neonfjädrar', 'bands', 'flat', ['efe6e2', '8a5560', 'ff5f9e', 'ff4f8f'], ['5ffdf798', '4d4c3b23'], ['806e178e', '27ef9622'], dict(feature='feathers', hp=11)),
 ('caesars', 'CAESARS PALACE', 'Las Vegas', 'romerska kolonner och frontoner', 'classic', 'pediment', ['efe8d8', '55707e', 'f6f1e4', 'ffbf4a'], ['5fb05de4', 'fdc351e5'], ['0e46b94e', 'db9b4937', 'cd2609aa', '7a758c27', 'a4d609e9', 'e8e044cb', '7d94cb45'], dict(hp=17, feature='caesars', at=[-60, -205], pyl=[-35.5, -177, 1.577])),
 ('horseshoe', 'HORSESHOE', 'Las Vegas', 'ljusgrått med blått', 'grid', 'flat', ['cfd0ce', '3c4a5a', '3a5fa8', '5a9bff'], ['b2944a12'], ['38e29ccf'], dict(hp=14, gen=[[420, 60, 86, 22, 0, 82]])),
 ('bellagio', 'BELLAGIO', 'Las Vegas', 'svept krämfärgat torn, toskansk by och fontänsjö', 'classic', 'cornice', ['e8d5b0', '64685f', 'c98f5e', 'ffd08a'], ['77b75bba'], ['8c869b37', 'bc559cff'], dict(hp=15, feature='bellagio')),
 ('paris', 'PARIS', 'Las Vegas', 'Eiffeltornet, ballongen och mansardtak', 'classic', 'mansard', ['dcd3bf', '4f5c6a', '3f5a72', 'ffd07a'], ['0e6b08f3'], ['b7954735'], dict(feature='eiffel', at=[59, 257], hp=17, skip=['c10ba3b7', '957dbe52', 'be0bb166', 'a581dc4f', '3dd28485'], pyl=[23, 375, -1.581])),
 ('planet', 'PLANET HOLLYWOOD', 'Resort & Casino', 'grå kurva med LED-ringar', 'grid', 'slope', ['b9b4ad', '46525e', '7f86c8', 'a06bff'], ['4dc76c99'], ['3a77254a'], dict(hp=20)),
 ('elara', 'ELARA', 'Las Vegas', 'blått glas', 'glass', 'slope', ['9fb4c4', '32506b', 'c6dcf0', '9ad0ff'], [], ['2c0fe11e'], dict(hp=10)),
 ('cosmo', 'THE COSMOPOLITAN', 'of Las Vegas', 'två glasskivor', 'terrace', 'flat', ['c9d2d8', '3e5a70', 'e8eef2', 'd9b8ff'], ['2983bd11', '46b46369'], ['ff0bc90c', '0ea8a893'], dict(hp=24, feature='led')),
 ('aria', 'ARIA', 'Resort & Casino', 'svept stål och glas', 'glass', 'slope', ['aeb8be', '4a6272', 'dfe6ea', 'bfe4ff'], ['ab6f9402'], ['a37eefff', 'd7b83b1d', '77697833', '4a3072ad', '63a30aeb'], dict(hp=22)),
 ('waldorf', 'WALDORF ASTORIA', 'Las Vegas', 'blågrå glasskiva', 'fins', 'flat', ['8f9aa4', '3b5062', 'd8dcdf', 'e8f0ff'], [], ['cdfaece5'], dict(hp=12)),
 ('crystals', 'THE SHOPS AT CRYSTALS', 'CityCenter', 'brutna stålkristaller', 'glass', 'flat', ['c7ccd2', '6a7f90', 'e8eef3', 'e6f2ff'], ['ce31902e'], [], dict(feature='shards', hp=24, shop=1)),
 ('parkmgm', 'PARK MGM', 'Las Vegas', 'krämvitt klassiskt torn', 'classic', 'cornice', ['e7decb', '50606a', 'cfc3a8', 'b8ffb0'], ['096bf4b3'], ['c4ccb6d9'], dict(hp=14)),
 ('nyny', 'NEW YORK-NEW YORK', 'Hotel & Casino', 'Manhattans silhuett, frihetsgudinnan och berg-och-dalbana', 'deco', 'step', ['b9a68c', '3b4650', '7c8f86', 'ffcf6b'], ['ba6e71e0'], [], dict(feature='nyny', at=[-66, 1486], hp=16)),
 ('mgm', 'MGM GRAND', 'Las Vegas', 'smaragdgrönt glas och guldlejon', 'glass', 'flat', ['1f6b52', '0f7a58', '7fd8b0', '2dff9a'], ['534f957f'], [], dict(feature='lion', at=[24, 1476], star=[299, 1367, 23, 90, [(0, -122), (0, 116), (-86, 0), (116, 0)]], hp=18)),
 ('excalibur', 'EXCALIBUR', 'Hotel & Casino', 'sagoslott med färgade tornspiror', 'grid', 'flat', ['efe7da', '55606a', 'c0392f', 'ff5a4a'], ['df4d0b90'], [], dict(feature='castle', at=[-235, 1770], star=[-324, 1668, 23, 80, [(0, 118), (96, 0)]], star2=[-162, 1838, 23, 80, [(0, -96), (-106, 0)]], hp=14)),
 ('luxor', 'LUXOR', 'Las Vegas', 'svart glaspyramid, sfinx, obelisk och ljusstråle', 'glass', 'flat', ['15171b', '0e1116', 'c9a25a', 'ffd58a'], [], [], dict(feature='luxor', at=[-271, 2143], skip=['26ef39a6'], hp=12)),
 ('mandalay', 'MANDALAY BAY', 'Resort & Casino', 'guldglas i tre vingar', 'bands', 'flat', ['e9dfc8', 'b8862f', 'd9ab4e', 'ffc24d'], ['25e238a0'], ['ccbb8f18'], dict(hp=15, minus=['a6e7ec1b'])),
 ('wlv', 'W LAS VEGAS', '', 'guldglas', 'bands', 'flat', ['e9dfc8', 'b8862f', 'd9ab4e', 'ffc24d'], [], ['439611b0'], dict(hp=12)),
 ('rio', 'RIO', 'Hotel & Casino', 'rött och blått glas i kurvor', 'bands', 'flat', ['a8324a', '2f3f86', '7a3fb0', 'c04aff'], ['7dd3c451'], ['6302f588', '54fa4a49'], dict(hp=12, skip=['4aa5cf62', '2ce5a7ac'])),
 ('palms', 'PALMS', 'Casino Resort', 'ljus kurva', 'bands', 'flat', ['dfe1e0', '46566a', '8f9aa8', '8f6bff'], ['0f11276d'], [], dict(minus=['5427f86d'], gen=[[2040 - 4100, 40, 62, 24, .3, 128], [-2010, 95, 56, 22, -.2, 104]], hp=12)),
 ('goldcoast', 'GOLD COAST', 'Hotel & Casino', 'beige och guld', 'grid', 'flat', ['e0cfa8', '4c565c', 'c79a3c', 'ffc24d'], ['31e695b7'], [], dict(gen=[[-1840, -240, 84, 20, 0, 34]], hp=9)),
 ('oyo', 'OYO', 'Hotel & Casino', 'vitt motell', 'bands', 'flat', ['ebe7df', '4c565c', 'd8322b', 'ff4038'], ['75ba2858'], [], dict(hp=9)),
 ('circa', 'CIRCA', 'Resort & Casino', 'svart glas i Downtown', 'glass', 'flat', ['1f2126', '1c2430', 'c79a4b', '4aa8ff'], [], ['2e2c96aa'], dict(hp=16, ht=140)),
 ('plaza', 'PLAZA', 'Hotel & Casino', 'välvd ljusport vid Main Street', 'grid', 'flat', ['e8dfcc', '46525a', 'd8a63c', 'ffcf5a'], ['49fbff88'], [], dict(feature='plaza', at=[2360, -6275], gen=[[2290, -6330, 24, 84, .5, 76]], hp=11)),
 ('nugget', 'GOLDEN NUGGET', 'Las Vegas', 'vitt och guld', 'classic', 'cornice', ['f0ebe0', '5a5a4a', 'd1a443', 'ffcf40'], ['f43918ec'], [], dict(gen=[[2430, -6100, 70, 20, .6, 82], [2510, -6165, 20, 56, .6, 68]], hp=12)),
 ('fremont', 'FREMONT', 'Hotel & Casino', '50-tal', 'grid', 'flat', ['d9d2c4', '3c4a56', 'c2362f', 'ff4a3a'], ['c748c3d2'], [], dict(gen=[[2680, -6250, 60, 20, .6, 58]], hp=12)),
 # --- Downtown
 ('fourq', 'FOUR QUEENS', 'Hotel & Casino', 'guldgul fasad med ljusband längs Fremont', 'grid', 'flat', ['dcc48e', '4c4a44', 'b03a3a', 'ffcf4a'], ['d6aafcdc'], [], dict(parts=[('3f8c26', 52)], hp=12, fre=1)),
 ('binions', "BINION'S", 'Gambling Hall', 'neonklädd kasinofasad från 50-talet', 'grid', 'flat', ['d8c9a8', '4a4a4a', 'c8902c', 'ffb52e'], ['1637d5c6', 'fe2ed949', 'b4e96c2f', 'e76226f5'], [], dict(gen=[[2553, -6330, 22, 46, .5, 84]], hp=12, fre=1)),
 ('ggate', 'GOLDEN GATE', 'Hotel & Casino', 'stadens äldsta hotell, 1906', 'classic', 'cornice', ['e4d8bf', '4e5458', 'c49a3e', 'ffcf5a'], ['36e06d77'], [], dict(gen=[[2388, -6262, 26, 40, .5, 19]], hp=9, fre=1)),
 ('thed', 'THE D', 'Las Vegas', 'brunrött torn, 34 våningar', 'bands', 'flat', ['cbb9a0', '4a4440', 'c8202a', 'ff3038'], ['0b94f536'], [], dict(parts=[('9585e5', 104), ('24a462', 40)], hp=11, fre=1)),
 ('mainst', 'MAIN STREET STATION', 'Casino, Brewery & Hotel', 'tegel i viktoriansk stil', 'classic', 'cornice', ['b98562', '4c5458', 'e6d6b4', 'ffcf86'], ['2aff6cda'], [], dict(parts=[('d13e7b', 51)], hp=10)),
 ('calif', 'THE CALIFORNIA', 'Hotel & Casino', 'vitt med orange, Hawaiis andra hem', 'bands', 'flat', ['ece4d4', '4c5a62', 'e07a2c', 'ff9a3a'], ['9dc738f6'], [], dict(parts=[('b18a25', 47), ('fb163e', 38)], hp=9)),
 ('dtgrand', 'DOWNTOWN GRAND', 'Hotel & Casino', 'tegel och svart stål', 'grid', 'flat', ['a9745a', '3a4650', '26282c', 'ffd9a0'], ['b3dd01e0'], [], dict(parts=[('71cbab', 48), ('fa0273', 27)], hp=9)),
 ('elcortez', 'EL CORTEZ', 'Hotel & Casino', 'spansk stil från 1941', 'grid', 'mansard', ['c98a66', '4c5458', '8c3a2a', 'ff5a3a'], ['8e2a3d8c'], [], dict(parts=[('20ef57', 45)], hp=8)),
 # --- vid the Strip
 ('cromwell', 'THE CROMWELL', 'Las Vegas', 'parisiskt boutiquehotell', 'classic', 'cornice', ['e2d8c4', '4c545c', 'b08a4a', 'ffcf86'], ['63d3fc14'], [], dict(gen=[[104, -36, 152, 26, 0, 42]], hp=13)),
 ('royale', 'CASINO ROYALE', 'Best Western Plus', 'kasino i Strips mitt', 'grid', 'cornice', ['e6d5b4', '4e5860', 'b8322c', 'ff4a3a'], ['21ed3629'], [], dict(gen=[[112, -640, 62, 24, 0, 21]], hp=11)),
 ('vdara', 'VDARA', 'Hotel & Spa', 'tre glasbågar i olika höjd', 'glass', 'flat', ['b9c2c8', '46586a', 'dfe6ea', 'cfe6ff'], [], [], dict(use=['2cb6c4f9'], parts=[('27c2e8', 174), ('701f0e', 165), ('116e5f', 140)], hp=12)),
 ('hgv', 'HILTON GRAND VACATIONS', 'on the Las Vegas Strip', 'beige torn', 'grid', 'cornice', ['dccbb0', '4f5a62', 'b99e76', 'ffe0b0'], [], ['7c04313f'], dict(ht=123, hp=10)),
 ('chateau', 'GRAND CHATEAU', 'Marriott', 'franskt slottstorn', 'classic', 'mansard', ['e4d8c4', '50606a', '4a5a66', 'ffe0b0'], ['5dc2e95c'], [], dict(parts=[('5c62ad', 124)], hp=13)),
 ('westin', 'THE WESTIN', 'Las Vegas', 'ljust torn på Flamingo Road', 'bands', 'flat', ['e8e4da', '46586a', '9aa6ae', 'ffffff'], ['70d6286e'], [], dict(parts=[('2e8165', 56)], hp=10)),
 ('platinum', 'PLATINUM', 'Hotel & Spa', 'sandfärgat svittorn', 'terrace', 'flat', ['d8c9ae', '4a5a66', 'b49a70', 'ffe6c0'], ['dcaa244e'], [], dict(parts=[('db7d18', 57)], hp=9)),
 ('ellis', 'ELLIS ISLAND', 'Casino & Brewery', 'tegel och neon', 'grid', 'flat', ['a8694e', '46505a', 'e2c27a', 'ffb04a'], ['570f6c47', '6fc6235f'], [], dict(hp=10)),
 ('tuscany', 'TUSCANY', 'Suites & Casino', 'toskanskt med tegeltak', 'grid', 'cornice', ['e0c89c', '4e565a', 'b4643c', 'ffc98a'], ['0ad71829'], [], dict(hp=10)),
 ('silver7', 'SILVER SEVENS', 'Hotel & Casino', 'silvergrått', 'grid', 'flat', ['cfd2d2', '46525e', '3a5fa8', '7ab0ff'], ['518f2454'], ['cf0e6f77'], dict(ht=32, hp=8)),
 ('virgin', 'VIRGIN HOTELS', 'Las Vegas', 'vita torn och röd text', 'bands', 'flat', ['efece4', '4a5a64', 'c8202a', 'ff3038'], ['49bb716c'], [], dict(parts=[('fbbde9', 49), ('f6ff57', 49), ('4df095', 36)], hp=12)),
 ('westgate', 'WESTGATE', 'Las Vegas Resort & Casino', 'vit trearmad jätte från 1969', 'bands', 'flat', ['efeade', '4a5660', 'c9b48a', 'ff5a4a'], ['cc75f365'], [], dict(parts=[('8dc827', 114)], hp=12)),
 # --- förorterna
 ('palacest', 'PALACE STATION', 'Hotel & Casino', 'vitt och rött vid I-15', 'grid', 'flat', ['ece6da', '46525e', 'b8322c', 'ff4a3a'], ['1c773f4b'], [], dict(gen=[[-208, -3176, 88, 24, -.24, 74]], hp=11)),
 ('orleans', 'THE ORLEANS', 'Hotel & Casino', 'New Orleans i pastell', 'classic', 'cornice', ['ead6ae', '54606a', '5a8a6a', 'c07aff'], ['7dacb6cc'], [], dict(gen=[[-2565, 1165, 22, 165, 0, 76], [-2580, 1246, 160, 20, 0, 76]], hp=11)),
 ('southpoint', 'SOUTH POINT', 'Hotel, Casino & Spa', 'krämvitt söder om stan', 'grid', 'cornice', ['e8dcc2', '4c5a64', 'c49a5a', 'ffc06a'], ['783376c9'], [], dict(gen=[[-302, 11420, 22, 110, 0, 88], [-302, 11560, 22, 104, 0, 88], [-300, 11490, 32, 42, 0, 94]], hp=12)),
 ('mresort', 'M RESORT', 'Spa & Casino', 'bronsglas på kullen', 'glass', 'flat', ['c9ae88', '6a4e34', 'e6d2ae', 'ffd8a0'], ['dd9f08f0'], [], dict(gen=[[236, 16683, 176, 21, .05, 58]], hp=13)),
 ('gvr', 'GREEN VALLEY RANCH', 'Resort, Spa & Casino', 'medelhavsstil i Henderson', 'classic', 'cornice', ['e2cda6', '54605c', 'b06a44', 'ffc98a'], ['79015639'], ['ae979c9d', 'a07e2d5a'], dict(ht=31, hp=12)),
 ('samstown', "SAM'S TOWN", 'Hotel & Gambling Hall', 'västernstad med glasatrium', 'grid', 'flat', ['c89a72', '4e5a5e', '8a3a2a', 'ff8a3a'], ['fbc1cd51'], [], dict(parts=[('a5a749', 32)], hp=11)),
 ('boulderst', 'BOULDER STATION', 'Hotel & Casino', 'järnvägstema', 'grid', 'cornice', ['e2cda8', '4c565e', 'a8402c', 'ff6a3a'], ['f5351256'], [], dict(gen=[[7936, -2192, 26, 74, .12, 51]], hp=10)),
 ('redrock', 'RED ROCK', 'Casino, Resort & Spa', 'röd sandsten och svept glas', 'bands', 'flat', ['c98a62', '4a4440', '8a4a34', 'ff9a5a'], ['75f38563', '761c6afa'], [], dict(path=[[20, 64, [(-14410, -4556), (-14414, -4520), (-14424, -4478), (-14442, -4436), (-14470, -4398)]]], hp=13)),
 ('durango', 'DURANGO', 'Casino & Resort', 'mjuka ökenbågar', 'terrace', 'flat', ['e6d8c2', '5a5648', 'c49a6a', 'ffd8a0'], ['d182ee9f'], [], dict(gen=[[-9946, 5695, 23, 156, 0, 62]], hp=12)),
 ('suncoast', 'SUNCOAST', 'Hotel & Casino', 'spansk mission i Summerlin', 'grid', 'cornice', ['ddc090', '4e5a5e', 'a85a3a', 'ffb05a'], ['149e5a51'], [], dict(gen=[[-10672, -6094, 190, 21, 0, 39]], hp=12)),
 ('rampart', 'RAMPART CASINO', 'at the Resort', 'spanskt med tegeltak', 'classic', 'mansard', ['e8d6b4', '50605c', 'c89a72', 'ffc07a', 'a8553a'], ['07fd16cd'], [], dict(hp=13)),
 ('santafe', 'SANTA FE STATION', 'Hotel & Casino', 'sydvästern', 'grid', 'flat', ['d8b48a', '4c5a62', '3a8a8a', '4ad8d0'], ['855304d1'], [], dict(gen=[[-6540, -14848, 112, 24, .05, 21]], hp=11)),
 ('aliante', 'ALIANTE', 'Casino + Hotel + Spa', 'sten och glas i norr', 'bands', 'flat', ['d2bd9a', '4a5a64', '8a6a4a', 'ffd09a'], ['849bfefa'], [], dict(path=[[22, 52, [(-768, -19770), (-640, -19838)]]], hp=12)),
 ('cannery', 'CANNERY', 'Casino & Hotel', '40-talets konservfabrik', 'grid', 'step', ['c8a078', '46525a', 'b8402c', 'ff5a3a'], ['5430ee6e'], [], dict(gen=[[4796, -13690, 34, 62, 0, 40]], hp=11)),
 ('silverton', 'SILVERTON', 'Casino Lodge', 'bergslodge i timmer och sten', 'grid', 'step', ['a8845e', '4a5650', '5a3a26', 'ffa85a'], ['7c72a7c0'], [], dict(hp=13)),
 # --- fler riktiga hotell: vid the Strip, Paradise Road, söder om stan, Henderson och Lake Las Vegas
 ('fourseasons', 'FOUR SEASONS', 'Hotel Las Vegas', 'egen lugn entré bredvid Mandalay Bay', 'classic', 'cornice', ['dccba6', '3a3c3a', 'b89a62', 'ffe0b0'], ['a6e7ec1b'], [], dict(hp=11)),
 ('signature', 'THE SIGNATURE', 'at MGM Grand', 'tre likadana torn', 'terrace', 'flat', ['e8e0d0', '3a352c', 'd8ccb4', 'ffe2b0'], [], ['0a6f5e0c', 'f73b7ad1', '7a8cbb2a'], dict(feature='archcrown', ht=145, hp=11)),
 ('polo', 'POLO TOWERS', 'Las Vegas', 'H-format gråbeige torn vid the Strip', 'terrace', 'flat', ['cdc2b8', '3a4148', '9a8578', 'ffffff'], [], ['19cd9753'], dict(ht=60, hp=9)),
 ('palmsplace', 'PALMS PLACE', 'Hotel & Spa', 'smal glasskiva bakom Palms', 'terrace', 'flat', ['c9ccd0', '1f3f6e', 'e6e6e2', 'ffffff'], ['5427f86d'], [], dict(feature='comb', gen=[[-2348, 69, 24, 62, 0, 157]], hp=11)),
 ('desertrose', 'DESERT ROSE', 'Resort', 'fyra ljusa hus runt poolen', 'terrace', 'flat', ['e6cfae', '4e5a60', 'b8644a', 'ffb890'], ['b4d9eb7a'], [], dict(hp=15)),
 ('grandesert', 'GRAND DESERT', 'Resort', 'jordfärgade hus runt två pooler', 'terrace', 'mansard', ['dcc9ae', '4a4a48', 'f2ece0', '8ab8ff', 'a65a3c'], [], ['ef154f0c'], dict(ht=50, hp=9)),
 ('club36', 'CLUB 36', 'Resort', 'vinkelhus i sandfärg', 'grid', 'cornice', ['dcc8a6', '4c5a64', 'a8784a', 'ffd09a'], ['d8d8a8e7'], [], dict(hp=16)),
 ('alexis', 'ALEXIS PARK', 'All Suite Resort', 'låga spanska hus i en trädgård', 'classic', 'mansard', ['eeebe3', '3c3a36', 'd8cdb8', 'ffc890', 'a8563c'], ['dce69477'], [], dict(hp=9)),
 ('embassy', 'EMBASSY SUITES', 'Las Vegas', 'atriumhotell', 'grid', 'mansard', ['ededea', '35383a', '8a8682', 'ffe8c8', '5b565d'], [], ['7a24380c'], dict(ht=24, hp=9)),
 ('renaissance', 'RENAISSANCE', 'Las Vegas Hotel', 'sandfärgat torn vid mässan', 'grid', 'step', ['d8ccb4', '3f5a66', 'b8a684', 'ffe0b0'], [], ['65753c1c'], dict(ht=50, hp=11)),
 ('marriott', 'MARRIOTT', 'Las Vegas', 'smalt hus vid mässan', 'grid', 'flat', ['d9cdb8', '3a4248', 'b8a68c', 'ff6a5a'], [], ['a9a8cce4'], dict(ht=53, hp=9)),
 ('ahern', 'AHERN', 'Hotel Las Vegas', 'smalt glastorn på Sahara Avenue', 'glass', 'flat', ['8a2a3a', '6e1f3a', 'c9ccd0', 'ffffff'], [], ['2028b021'], dict(feature='sail', ht=30, hp=9)),
 ('hampton', 'HAMPTON INN', 'Tropicana', 'vinkelhus vid motorvägen', 'grid', 'cornice', ['e2d2b4', '4c5a64', '2f4f8a', '9ac0ff'], [], ['32c244fe'], dict(ht=22, hp=9)),
 ('desertblue', 'DESERT BLUE', 'Resort', 'svept hus med blått glas', 'bands', 'flat', ['e8e4da', '3f6a8a', '4a90c0', '8ad0ff'], [], ['4691a100'], dict(ht=62, hp=9)),
 ('tahiti', 'TAHITI VILLAGE', 'Resort & Spa', 'söderhavsby med lagun', 'terrace', 'mansard', ['d9cfba', '5f7078', '6a4a34', 'ff8a6a', 'a9c8c0'], ['aafb5e58'], ['144be3a0', '488d5119', '0e3ce454'], dict(ht=26, hp=10)),
 ('cancun', 'CANCUN', 'Resort Las Vegas', 'mayapyramid med rutschkanor', 'terrace', 'flat', ['e6d4b0', '4e5c60', 'c88a5a', 'ffb060'], ['9d9f3588'], ['b537012a', '810a7a58', 'af82d02e', '3dbd569d'], dict(feature='maya', at=[-170, 8516], skip=['9fd1b2e7'], ht=22, hp=14)),
 ('sunset', 'SUNSET STATION', 'Hotel & Casino', 'medelhavsby i Henderson', 'classic', 'cornice', ['cdbf9f', '2c3238', '8a5a3e', 'ff9a4a'], ['bc6ad38b'], [], dict(feature='clocktower', path=[[26, 75, [(12002, 5958), (12058, 6012)]]], hp=12)),
 ('hiltonlake', 'HILTON', 'Lake Las Vegas', 'toskanskt vid sjön', 'classic', 'mansard', ['e3bd78', '33383a', 'c89a62', 'ffd8a0', 'a8684c'], ['393c0f90'], ['01e1c526'], dict(ht=16, path=[[17, 24, [(21729, 1326), (21675, 1359), (21690, 1398)]]], hp=9)),
 ('westinlake', 'THE WESTIN', 'Lake Las Vegas', 'marockanskt vid sjön', 'classic', 'mansard', ['b8745a', '3a3c3e', 'd8bc94', 'ffd0a0', '8a4632'], ['18050e45'], [], dict(path=[[19, 24, [(22474, 63), (22535, 68), (22556, 32)]], [19, 24, [(22535, 68), (22553, 108), (22534, 148), (22549, 184)]]], hp=9)),
 # --- bostadshus med lägenheter till salu (riktiga hus, påhittade namn)
 ('meridian', 'MERIDIAN LOFTS', 'Downtown', 'gräddvitt bostadshus med glasbalkonger', 'terrace', 'flat', ['ddd0b8', '4a5c68', '8a5a3a', 'ffe0b0'], [], ['5ced698b'], dict(ht=83, hp=9, condo='studio', cfl=.55)),
 ('tessera', 'TESSERA', 'Residences', 'blågrå glasskiva', 'fins', 'flat', ['c3ccd2', '3f566a', 'e6ebee', 'e8f2ff'], [], ['3de6ab2b'], dict(ht=142, hp=11, condo='lagenhet', cfl=.72)),
 ('halcyon', 'HALCYON TOWER', 'Las Vegas Boulevard', 'sandfärgat torn med havsblått glas', 'bands', 'step', ['e4d8c2', '3c5f7a', 'c9a268', 'ffe2b8'], [], ['ee088900'], dict(ht=152, hp=12, condo='takvaning', cfl=1)),
 ('azdec', "ARIZONA CHARLIE'S", 'Decatur', 'vilda västern', 'grid', 'flat', ['dcc098', '4c565c', 'b8322c', 'ff4a3a'], ['7dd6a416'], [], dict(parts=[('44a91c', 27)], hp=9)),
]


FRE = {'circa', 'plaza', 'nugget', 'fremont'} | {h[0] for h in H if h[-1].get('fre')}
DOOR = dict(luxor=(-172.5, 2112, 1, 0, 20))          # egen entrébyggnad: x, z, riktning, bredd
ENT = dict(club36=(1470, 1308), hiltonlake=(21755, 1415), mirage=(-60, -740), bellagio=(-234, 265), caesars=(-130, -150), venetian=(205, -760), mgm=(60, 1300), circus=(890, -2480), aria=(-330, 770), mandalay=(-226, 2410), plaza=(2375, -6270), cosmo=(-60, 540), excalibur=(-170, 1790), wynn=(500, -1320), encore=(640, -1640), ti=(150, -1000), harrahs=(60, -500), paris=(40, 330), luxor=(-190, 2143))

# Landmärken som inte är hotell: id, namn, x, z, OSM-byggnader som ersätts
LM = [('sphere', 'SPHERE', 965, -717, ['579c1e8d']), ('allegiant', 'ALLEGIANT STADIUM', -949, 2668, ['d8257eab']), ('roller', 'HIGH ROLLER', *map(round, ll2xz(-115.16815, 36.11741)), ['faa57bc8']), ('linqprom', 'LINQ PROMENADE', 190, -310, ['b43aad8f', '5ae275e7', '505227aa', '7066c713', 'e02e72a7', 'ad7667ec']),
      ('welcome', 'WELCOME', *map(round, ll2xz(-115.17278, 36.08206)), []), ('canopy', 'FREMONT STREET EXPERIENCE', 2585, -6205, ['29dd6642'])]
# Särskilda platser: id, namn, byggare i places.ts, x, z, byggnader som ersätts, höjd, övrigt
PL = [('t1', 'TERMINAL 1', 'terminal', 2021, 3325, ['7949278e', 'a6955a59'], 13, dict(dir=[.8, -.6])), ('t3', 'TERMINAL 3', 'terminal', 3234, 3183, ['7e27e3f0'], 18, dict(dir=[0, -1])), ('ga', 'A GATES', 'terminal', 1749, 3223, ['649439e8'], 10.5, {}), ('gb', 'B GATES', 'terminal', 1884, 3503, ['a7c1076e'], 10.5, {}), ('gc', 'C GATES', 'terminal', 2293, 3692, ['0db1d073'], 10.5, {}), ('gd', 'D GATES', 'terminal', 3164, 3667, ['0434d0c6'], 13, {}),
      ('atc', 'TOWER', 'atc', 2808, 3310, ['3a293cb2'], 109, {}), ('tmobile', 'T-MOBILE ARENA', 'arena', -491, 1333, ['c6528353'], 37, {}), ('west', 'WEST HALL', 'hall', 1386, -2145, ['c6b95181'], 26, dict(dir=[1, .3])), ('lvcc', 'LAS VEGAS CONVENTION CENTER', 'hall', 1974, -1781, ['92de73a5'], 19, dict(dir=[-1, -.2])),
      ('smith', 'THE SMITH CENTER', 'smith', 1884, -5988, ['4735f736'], 24, {}), ('mob', 'THE MOB MUSEUM', 'mob', 2837, -6436, ['4e290206'], 17, {}), ('neon', 'NEON MUSEUM', 'neon', 3378, -6897, ['abb4a27d', 'd3f461f3'], 9, {}),
      ('containers', 'CONTAINER PARK', 'containers', 3090, -5856, '7da751d6 49fc8859 5770c02b 9273157d 2acf77f5 65338018 8901eae2 1f5756e9 7c0e9a57 7d2c602e ad5d0d63 2e66929f b84bdbe7 3d403237 93e93e54 6d44d64e 3e42ecc0 c0822c1f 02d5f385 47ce4405 1cff992a c01a071d 9796bf57 c7873ca0 5f056ffc'.split(), 8, {}),
      ('chinatown', 'CHINATOWN PLAZA', 'china', -2100, -1220, ['0e3215bd', '7e5f8d76', 'e16401c8', '38c48420', 'CX'], 8.5, {}), *[('st' + k[:3], nm, 'station', x, z, [k], 15, {}) for k, nm, x, z in (('4bdb516e', 'MGM GRAND', 448, 1353), ('da9f8ab6', 'HORSESHOE / PARIS', 478, 284), ('daff8bbc', 'FLAMINGO / CAESARS', 380, -139), ('02b836f9', "HARRAH'S / THE LINQ", 385, -447), ('8782bb92', 'CONVENTION CENTER', 1658, -1629), ('20870bb3', 'WESTGATE', 1785, -2480), ('94fc6e39', 'SAHARA', 1637, -3059))], ('sky1', 'MESA SKY TOURS', 'kiosk', 193.5, 3875.5, [], 3, {}), ('sky2', 'COPPER ROTOR', 'kiosk', 458.1, 2912.5, [], 3, {}), ('gateway', 'LAS VEGAS', 'gateway', 1720, -3826, [], 24, dict(dir=[.476, .879])), ('hoover', 'HOOVER DAM', 'hoover', 39106, 11041, '52cfac52 74cf84f0 531a9c09 115c90a1'.split(), 0, {}),
      ('romanplaza', 'ROMAN PLAZA', 'roman', -85, -88, 'a49df15c 93c6c178 fc91be93 7f80b021 4baeac91 2a73d34a 71383927'.split(), 5, {})]   # torget framför Caesars: src/world/romanplaza.ts


def mark(x0, z0, nx, nz, s=10):
    """Markens färdiga höjd ur kartblocken (rutnät om 10 m), för platser där många små saker ska stå på marken."""
    import gzip
    from config import CHUNK
    h = []; C = {}
    for j in range(nz):
        for i in range(nx):
            x, z = x0 + i * s, z0 + j * s; c = math.floor(x / CHUNK), math.floor(z / CHUNK)
            if c not in C: b = gzip.decompress(open(f'{OUT}/c/{c[0]}_{c[1]}.bin', 'rb').read()); n = int.from_bytes(b[:4], 'little'); q = json.loads(b[4:4 + n]); C[c] = q['lo'] + np.frombuffer(b[4 + n:], '<u2', q['a']['h'][2], q['a']['h'][1]).reshape(51, 51) / 50
            h.append(round(float(C[c][round((z - c[1] * CHUNK) / s), round((x - c[0] * CHUNK) / s)]), 2))
    return dict(x=x0, z=z0, s=s, nx=nx, nz=nz, h=h)


_parts = {}
def part(k):
    """Byggnadsdel (torn) ur Overture, i spelets koordinater."""
    if not _parts:
        import pyarrow.parquet as pq
        from shapely import wkb
        for b in pq.read_table(f'{ROOT}/data/raw/ov_building_part.parquet').to_pylist():
            g = wkb.loads(b['wkb']); _parts[b['id'][:6]] = shapely.transform(g, lambda c: np.array([ll2xz(*q) for q in c]))
    return _parts[k]


# Små lådor längs the Strip som bara är gissade ur flygfoton (eller hör ihop med ett hotells egen fasad): tas bort helt. Paris uteservering byggs i src/world/parisbits.ts.
BORT = ['86dab359', '1cb7a8ee', '31dde207', '1ca87d3c', '78609362', '4e4283ba', 'd4a6b2eb', '03b7305a', '04d58ac1', '368d740c', '9bedf19c', '967d127c', '778345b4', '6125225a', 'e65b687d', 'b0c1edb9', '1797665f', '141b64e6', '168b4dcb']
RIVET = ['73754b49']     # hus som är rivna i verkligheten: Royal Resort, september 2026


def main():
    dem, n, bl, *_ = pickle.load(open(f'{CACHE}/prep.pkl', 'rb'))
    pre = {}
    for b in bl: pre.setdefault(b[0][:8], b)
    use = []; out = []
    major = [(e, n.ways[e['w']]) for e in n.edges if n.ways[e['w']]['cid'] in (4, 6, 8)]
    ml = [LineString(e['q']) for e, _ in major]; tree = shapely.STRtree(ml)
    pts = lambda p: [[round(float(x), 2), round(float(z), 2)] for x, z in np.asarray(orient(p, 1.0).exterior.coords)[:-1]]
    for hid, name, sub, theme, fac, crown, col, pod, tow, ex in H:
        P = []; T = []; ids = []
        for k in pod:
            b = pre.get(k); 
            if not b: print('SAKNAS', hid, k); continue
            ids.append(b[0])
            if k in tow: continue
            g = b[10]
            for q in ex.get('minus', []): g = g.difference(pre[q][10].buffer(.4))      # en egen hotelldel ligger inne i kartans stora hus
            for p in polys(g):
                if p.area > 60: P.append(p.buffer(-.3).buffer(.3).simplify(.35) if 'minus' in ex else p.simplify(.35))
        for k in tow:
            b = pre.get(k)
            if not b: print('SAKNAS', hid, k); continue
            if b[0] not in ids: ids.append(b[0])
            for p in polys(b[10]):
                if p.area > 60: T.append((p.simplify(.35), float(ex.get('ht') or b[4] or 60)))
        for k, h in ex.get('parts', []): T += [(p.simplify(.35), h) for p in polys(part(k)) if p.area > 60]
        for w, h, q in ex.get('path', []): T.append((LineString(q).buffer(w / 2, cap_style='flat', join_style='mitre').simplify(.2), h))
        for k in ex.get('skip', []) + ex.get('use', []): ids.append(pre[k][0])
        # mindre byggnader inne på podiet (påbyggnader) ersätts också
        U = shapely.unary_union([p for p in P] + [t for t, _ in T]) if P or T else Point(*ex['at']).buffer(95)
        for b in bl:
            if b[0] not in ids and b[10].intersects(U) and b[10].intersection(U).area > .6 * b[10].area and b[10].area < 9000: ids.append(b[0])
        for k in ('star', 'star2'):               # armar från en mittpunkt, avlästa ur satellitbilden
            if k in ex:
                x, z, w, h, arms = ex[k]; q = shapely.unary_union([LineString([(x, z), (x + a, z + b)]).buffer(w / 2, cap_style='flat') for a, b in arms] + [Point(x, z).buffer(w * .56, quad_segs=3)]).simplify(.4); T.append((max(polys(q), key=lambda p: p.area), h))
        for g in ex.get('gen', []):
            x, z, w, d, r, h = g; T.append((affinity.rotate(box(x - w / 2, z - d / 2, x + w / 2, z + d / 2), math.degrees(r)), h))
        # entré: längsta fasad mot närmaste huvudgata
        base = max(P, key=lambda p: p.area) if P else (T[0][0] if T else Point(*ex['at']).buffer(80)); best = None
        q = np.asarray(orient(base.simplify(1.2), 1.0).exterior.coords); alla = shapely.unary_union([p.buffer(.01) for p in P] + [t.buffer(.01) for t, _ in T])
        def fri(m, n, d=17):                      # inget annat av hotellet i vägen framför dörren
            m = np.asarray(m); n = np.asarray(n); return not LineString([m + n * 5.2, m + n * d]).buffer(3.6).intersects(alla)
        near = [l for l, (e, w) in zip(ml, major) if 'Las Vegas Boulevard' in w['nm'] and l.distance(base) < 300]
        if hid in FRE: near = []; fre = LineString([ll2xz(-115.1465, 36.1720), ll2xz(-115.1405, 36.1690)])
        blv = shapely.unary_union(near) if near else fre if hid in FRE else None
        for a, b in zip(q[:-1], q[1:]):
            L = math.hypot(*(b - a))
            if L < 9: continue
            m = (a + b) / 2; nx, nz = (b - a)[1] / L, -(b - a)[0] / L; i = tree.nearest(Point(m)); w = major[i][1]; d = ml[i].distance(Point(m + np.array([nx, nz]) * 3)); d0 = ml[i].distance(Point(m)); face = d0 - d
            s = d * (.75 if w['nm'].startswith('South Las Vegas') or 'Las Vegas Boulevard' in w['nm'] else 1.4) - min(L, 40) * 1.2 - face * 14
            if blv is not None:
                d = blv.distance(Point(m + np.array([nx, nz]) * 3)); face = blv.distance(Point(m)) - d; s = d - min(L, 45) * .9 - face * 16
            if base.buffer(-.5).intersects(Point(m + np.array([nx, nz]) * 9)): s += 400
            if not fri(m, (nx, nz)): s += 300
            if best is None or s < best[0]: best = (s, m, (nx, nz), L)
        ent = ENT.get(hid)
        if ent:                                   # verkliga huvudentréer
            c = []
            for a, b in zip(q[:-1], q[1:]):
                L = math.hypot(*(b - a))
                if L > 7: c.append((math.hypot(*((a + b) / 2 - ent)), (a + b) / 2, ((b - a)[1] / L, -(b - a)[0] / L), L))
            best = min([t for t in c if fri(t[1], t[2])] or c, key=lambda t: t[0])
        _, m, nn, L = best
        if hid in DOOR: m, nn, L = np.array(DOOR[hid][:2]), DOOR[hid][2:4], DOOR[hid][4]
        gy = float(dem(m[0], m[1]))
        lo = min([float(dem(*L_.interpolate(d).coords[0])) for L_ in [q_.exterior for q_ in [*P, *[t for t, _ in T]] for q_ in polys(q_)] for d in np.arange(0, L_.length, 4)] or [float(dem(ex['at'][0] + r_ * math.cos(a_), ex['at'][1] + r_ * math.sin(a_))) for r_ in (40, 80, 118, 160) for a_ in np.arange(0, 6.28, .2)]) - gy   # lägsta marken längs väggarna: så långt ner måste de gå
        # pylonskylt vid the Strip: 25 m från gatans mitt, mot hotellet
        pyl = None
        if blv is not None and blv.distance(base) < 260 and hid not in FRE and 'condo' not in ex:
            c = shapely.ops.nearest_points(blv, Point(m))[0]; vx, vz = m[0] - c.x, m[1] - c.y; vl = math.hypot(vx, vz) or 1; pyl = [round(c.x + vx / vl * 27, 1), round(c.y + vz / vl * 27, 1), round(math.atan2(-vx, -vz), 3)]
        out.append(dict(id=hid, name=name, sub=sub, theme=theme, fac=fac, crown=crown, col=col, hp=ex.get('hp', 14), pod=[pts(p) for p in P], tow=[dict(p=pts(t), h=round(h, 1)) for t, h in T], door=[round(float(m[0]), 2), round(float(m[1]), 2), round(nn[0], 4), round(nn[1], 4), round(L, 1)],
                        y=round(gy, 2), lo=round(min(0, lo), 1), pyl=ex.get('pyl') or pyl, feature=ex.get('feature'), at=ex.get('at'), dome=ex.get('dome'), shop=ex.get('shop', 0), **({k: ex[k] for k in ('condo', 'cfl') if k in ex})))
        use.append(dict(id=hid, ids=ids)); print(f'{name:18s} podier {len(P)} torn {len(T)} ersätter {len(ids)} entré {m.round()} bredd {L:.0f}')
    use.append(dict(id='rivet', ids=[pre[k][0] for k in RIVET]))
    use.append(dict(id='bort', ids=[pre[k][0] for k in BORT]))
    lms = []
    for lid, name, x, z, ids in LM:
        use.append(dict(id=lid, ids=[pre[k][0] for k in ids])); lms.append(dict(id=lid, name=name, x=x, z=z, y=round(float(dem(x, z)), 2), p=pts(max(polys(pre[ids[0]][10]), key=lambda p: p.area).simplify(.5)) if ids else None))
    def tracks(l):
        """Spårens sidlägen och höjd vid en monorailstation (från rail.py), i perrongens riktning."""
        q = l['all'][0]; a, b = max(((q[i], q[(i + 1) % len(q)]) for i in range(len(q))), key=lambda e: math.dist(*e)); ry = math.atan2(b[0] - a[0], b[1] - a[1]); s, c = math.sin(ry), math.cos(ry); U = [p[0] * s + p[1] * c for p in q]; V = [p[0] * c - p[1] * s for p in q]; mu, mv = (min(U) + max(U)) / 2, (min(V) + max(V)) / 2; o = []; hh = []
        for r in json.load(open(f'{OUT}/rail.json'))['lines']:
            P = np.array(r['p']).reshape(-1, 3); u, v = P[:, 0] * s + P[:, 2] * c - mu, P[:, 0] * c - P[:, 2] * s - mv; k = np.where((abs(u) < 32) & (abs(v) < 25))[0]; o.append(round(float(np.median(v[k])), 2)); hh += list(P[k, 1] - l['y'])
        l['tr'] = [*o, round(float(np.median(hh)), 2)]
    for lid, name, kind, x, z, ids, h, o in PL:
        g = []
        for k in ids:
            if k == 'CX': g += [b for b in bl if b[10].centroid.distance(Point(-2020, -1177)) < 45 and b[10].area > 1500 or b[10].centroid.distance(Point(-2018, -1242)) < 25 and b[10].area > 400]
            else: g.append(pre[k])
        use.append(dict(id=lid, ids=[b[0] for b in g])); al = [p.simplify(.35) for b in g for p in polys(b[10])]; al.sort(key=lambda p: -p.area)
        ys = np.concatenate([np.asarray(dem(*np.asarray(p.exterior.coords).T)) for p in al]) if al and lid != 'hoover' else [float(dem(x, z))]
        lms.append(dict(id=lid, name=name, k=kind, x=x, z=z, y=round(float(np.percentile(ys, 75)) + .15, 2), h=h, p=None, all=[pts(p) for p in al], **o)); tracks(lms[-1]) if kind == 'station' else None; lms[-1].update(gy=mark(-150, -180, 14, 18)) if kind == 'roman' else None; print(name, len(al), round(float(np.min(ys)), 1), round(float(np.max(ys)), 1))
    json.dump(use, open(f'{ROOT}/tools/map/hotels.json', 'w')); json.dump(dict(hotels=out, landmarks=lms), open(f'{OUT}/hotels.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(len(out), 'hotell')


if __name__ == '__main__': main()
