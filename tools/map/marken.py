"""Stadens handbyggda landmärken: skriver marken_<stad>.json (hus som ska bort ur kartblocken) och public/<stad>/hotels.json (läge, höjd och mått till src/world/nyc.ts och la.ts).
   STAD=nyc python marken.py        Körs två gånger första gången: blocken måste byggas om (build.py chunks lista.json) när ett hus tas bort. Listan skrivs i data/cache/<stad>/marken_block.json."""
import json, math, os, pickle, sys
import duckdb, numpy as np, shapely
from config import *
from hotels import mark

# (id, namn, byggare i nyc.ts/la.ts, början av kartans id, ta bort huset ur kartan?)
HUS = dict(nyc=[
    ('liberty', 'Statue of Liberty', 'liberty', '901ab1bd', True), ('tkts', 'Red Steps', 'tkts', 'dcf1bfd8', True), ('municip', 'David N. Dinkins Municipal Building', 'municip', '7a20b9c9', True), ('ansonia', 'The Ansonia', 'ansonia', '3f8ee30d', True), ('armyarch', "Soldiers' and Sailors' Arch", 'fortbage', 'f3a01155', True), ('ellis', 'Ellis Island Immigration Museum', 'ellis', '49dc3729', True), ('seaport', 'South Street Seaport Ships', 'seaport', 'ac6c911b', True), ('whalen', 'Mary A. Whalen', 'whalen', 'b5ff95e5', True), ('schamonchi', 'MV Schamonchi', 'schamonchi', '5d36aa6b', True), ('jane', "Jane's Carousel", 'jane', '5a571311', True), ('parkkarusell', 'Central Park Carousel', 'parkkarusell', '117aaec4', True), ('lowlib', 'Low Memorial Library', 'lowlib', 'aa8b39ad', True), ('cloisters', 'The Cloisters', 'kloster', '87ca3fe3', True), ('washarch', 'Washington Square Arch', 'arch', '36a374fc', True),
    ('guggenheim', 'Guggenheim Museum', 'guggenheim', '82e3432f', True), ('oculus', 'Oculus', 'oculus', 'b63251e6', True), ('vessel', 'Vessel', 'vessel', '4865ce8b', True),
    ('chrysler', 'Chrysler Building', 'chrysler', 'fe60f143', False), ('empire', 'Empire State Building', 'empire', '0e8abfe5', False), ('grandcentral', 'Grand Central Terminal', 'grandcentral', '76fa88dd', False),
    ('stpatrick', "St. Patrick's Cathedral", 'stpatrick', 'd78b2d58', True),
    ('wtc', 'One World Trade Center', 'wtc', '619188bb', True), ('msg', 'Madison Square Garden', 'msg', '5beba8e9', True), ('fn', 'United Nations', 'fn', '99616dbe', True), ('yankee', 'Yankee Stadium', 'yankee', '83a19a4a', True), ('flatiron', 'Flatiron Building', 'flatiron', '427a3a3a', True),
    ('hearst', 'Hearst Tower', 'hearst', '6c0a43ab', True), ('woolworth', 'Woolworth Building', 'woolworth', 'a8c95904', False), ('klocktorn', 'Met Life Tower', 'klocktorn', '03f8a3d4', False), ('leonard', '56 Leonard Street', 'leonard', '7307c4e4', True), ('spruce', '8 Spruce Street', 'spruce', 'cae5b576', True),
    ('biblioteket', 'New York Public Library', 'biblioteket', 'eea72a43', False), ('musikhall', 'Music Hall', 'musikhall', 'fde54b7b', False),
    ('intrepid', 'USS Intrepid', 'intrepid', 'c7d8b011', True), ('lincoln', 'Lincoln Center', 'lincoln', '52c90619', False), ('metmuseum', 'Metropolitan Museum of Art', 'metmuseum', 'dbea2620', False), ('naturhist', 'Museum of Natural History', 'naturhist', 'afc7bd3f', True), ('arenan', 'Brooklyn Arena', 'arenan', 'a7e3f837', True),
    ('sanremo', 'The San Remo', 'tvilling', '044bf859', True), ('century', 'The Century', 'tvilling', '22fc4969', True), ('majestic', 'The Majestic', 'tvilling', '61e025db', True), ('beresford', 'The Beresford', 'tvilling', '23f3261b', True),
    ('paulus', "St. Paul's Chapel", 'paulus', '9902bf94', True), ('apollo', 'Apollo Theater', 'apollo', 'a678eb83', True), ('calixtus', 'Saint Calixtus Chapel', 'calixtus', '10a171ea', True), ('tullhus', 'Alexander Hamilton U.S. Custom House', 'tullhus', 'ec2f9edb', True), ('onetimes', 'One Times Square', 'onetimes', '7a836aff', True), ('rekryt', 'U.S. Armed Forces Recruiting Station', 'rekryt', 'e3b62fbc', True), ('spiralen', 'The Spiral', 'spiralen', 'f56667e1', True), ('moma53', '53 West 53', 'moma53', '48adbd06', True), ('riverside', 'Riverside Church', 'riverside', '0fc8aed6', True), ('johannes', 'Cathedral of Saint John the Divine', 'johannes', '148ad8b1', True), ('newyorker', 'The New Yorker', 'newyorker', 'e87ee0f1', False), ('metlife', 'MetLife Building', 'metlife', '7755deb6', False), ('borsen', 'New York Stock Exchange', 'borsen', 'd7391ece', True), ('plaza', 'The Plaza', 'plaza', 'ec89f653', True), ('dakota', 'The Dakota', 'dakota', 'd170e9ae', True), ('grant', 'General Grant National Memorial', 'grant', 'c368ac31', True), ('belvedere', 'Belvedere Castle', 'belvedere', 'f2de4ef9', True), ('columbus', 'Columbus Circle', 'columbus', '1da5acce', True), ('federal', 'Federal Hall', 'federal', '9978786f', True), ('trinity', 'Trinity Church', 'trinity', 'a4f2a747', True), ('essex', 'Essex House', 'essex', 'd2c22e79', False)], la=[
    ('griffith', 'Griffith Observatory', 'griffith', '1c0a59c3', True), ('capitol', 'Capitol Tower', 'capitol', 'e8847ee8', True), ('chinese', 'Chinese Theatre', 'chinese', 'd0b30210', True), ('ovation', 'Ovation Hollywood', 'ovation', '39fcdb30', True), ('wiltern', 'The Wiltern', 'wiltern', '32df9dc0', True), ('fnbank', 'First National Bank Building', 'fnbank', 'a96e1225', True), ('bhotel', 'The Beverly Hills Hotel', 'bhotel', '5655cd51', True), ('disney', 'Walt Disney Concert Hall', 'disney', '82281e34', True),
    ('theme', 'LAX Theme Building', 'theme', '4ce83a70', True), ('tower', 'LAX Control Tower', 'tower', '1252798d', True), ('tbit', 'Tom Bradley International Terminal', 'tbit', '0bf1e68f', True), ('msc', 'Midfield Satellite Concourse', 'msc', 'fd1d59d7', True), ('mscsyd', 'Midfield Satellite Concourse South', 'msc', '76d5516e', True), ('cityhall', 'Los Angeles City Hall', 'cityhall', '99869fd6', True), ('usbank', 'U.S. Bank Tower', 'usbank', 'cafec995', True), ('wilshire', 'Wilshire Grand Center', 'wilshire', '38e468b7', True),
    ('dodger', 'Dodger Stadium', 'dodger', 'fc25e543', True), ('coliseum', 'Memorial Coliseum', 'coliseum', '957e6c2c', True), ('sofi', 'SoFi Stadium', 'sofi', 'e8b61bf0', True),
    ('union', 'Union Station', 'union', '0b4cd310', True), ('forum', 'The Forum', 'forum', 'dbf739e2', True), ('eastern', 'Eastern Columbia Building', 'eastern', 'c9458fc6', True), ('downtown', 'Downtown Arena', 'downtown', '4f35699b', True), ('bluewhale', 'Pacific Design Center', 'bluewhale', 'd7f24fa3', True), ('munk', 'Big Ring Donuts', 'munk', '1eb66cd9', True),
    ('solnedgang', 'Sunset Tower Hotel', 'solnedgang', '8cd5ce4d', True), ('bevwilshire', 'Beverly Wilshire', 'bevwilshire', '652d920e', True), ('petersen', 'Petersen Automotive Museum', 'petersen', 'c4d72836', True), ('klotet', 'Academy Museum of Motion Pictures', 'klotet', '6b9c2a0d', True), ('varuhuset', 'Academy Museum, 1939 Building', 'varuhuset', '2bef3255', True), ('bikakan', 'The Broad', 'bikakan', 'b7a81df2', True), ('kupol', 'Cinerama Dome', 'kupol', 'ccee59d8', True),
    ('bonaventure', 'Westin Bonaventure', 'bonaventure', '79b5faf1', True), ('century1', 'Century Plaza Tower North', 'trekant', '926f911f', True), ('century2', 'Century Plaza Tower South', 'trekant', '5abb8f34', True), ('bhall', 'Beverly Hills City Hall', 'bhall', '12089ad9', True), ('marmont', 'Chateau Marmont', 'marmont', '850d828e', True), ('roosevelt', 'The Hollywood Roosevelt', 'roosevelt', '4980d640', False), ('rosslyn', 'Hotel Rosslyn', 'rosslyn', 'b4d6c4e2', False), ('pantages', 'Pantages Theatre', 'pantages', '37d95829', True), ('capitan', 'El Capitan Theatre', 'capitan', '707f28a0', True), ('egyptian', 'Egyptian Theatre', 'egyptian', 'ec4783d9', True), ('katedral', 'Cathedral of Our Lady of the Angels', 'katedral', '276bb2bd', True), ('knick', 'Hollywood Knickerbocker', 'knick', '3e78b993', False)])
# platser utan hus: namn, byggare, punkter (x, z) på marken
# mark som ska vara jämn och fri från träd: hur långt innanför husets kontur den börjar, höjd (None = som den är)
FRI = dict(nyc=dict(yankee=(22, 7.1), rink=(0, None), biblioteket=(0, None, (330, 561, 21)), metmuseum=(0, None, (1937, -2340, 26)), federal=(0, None, (-2108.4, 5652.5, 15)), grant=(0, None, (1887.2, -6134.3, 14)), columbus=(0, None, (304.2, -1118.1, 8)), paulus=(0, None, (-1982, 5196.5, 11)), apollo=(0, None, (2983, -5757.7, 9)), calixtus=(0, None, (4520, 2872.5, 7)), jane=(0, None, (-581.3, 5948.5, 19)), parkkarusell=(0, None, (865.7, -1326.2, 17)), lowlib=(0, None, 'gras', [[1961.6, -5576.2], [1961.5, -5563.7], [1950.3, -5543.6], [1995.2, -5518.5], [2006.4, -5538.6], [2016.6, -5545.5], [2034.6, -5577.9], [2030.1, -5596.4], [1997.8, -5614.4], [1979.6, -5608.5]]), armyarch=(0, None, 'gras', [[1331.0, 9440.4], [1329.1, 9447.4], [1324.0, 9452.5], [1317.0, 9454.4], [1310.0, 9452.5], [1304.8, 9447.4], [1303.0, 9440.4], [1304.8, 9433.4], [1310.0, 9428.2], [1317.0, 9426.4], [1324.0, 9428.2], [1329.1, 9433.4]]), cloisters=(0, None, 'gras', [[4541.0, -11915.5], [4553.2, -11911.0], [4551.1, -11902.2], [4562.5, -11897.0], [4561.1, -11889.0], [4579.9, -11882.1], [4572.3, -11861.4], [4557.0, -11866.0], [4537.9, -11813.9], [4494.7, -11829.7], [4498.6, -11840.5], [4492.8, -11844.8], [4507.2, -11884.2], [4503.5, -11888.8], [4507.7, -11900.0], [4520.2, -11896.5], [4525.7, -11911.5], [4537.9, -11907.1]]), tullhus=(0, 4.6, (-2384, 5939, 9))), la=dict(ovation=(20, 117.5, [[-187, -9.4], [-146.7, -9.4], [-146.7, -14.5], [-25.4, -14.5], [-19, -17.1], [-16.4, -23.5], [-16.4, -135], [-30, -139], [-48.2, -146.2], [-48.2, -160.5], [-121, -160.5], [-121, -148], [-192.7, -148], [-200.3, -142], [-200.3, -114], [-229.9, -114], [-229.9, -85.3], [-187, -85.4]]), solnedgang=(0, 118.1, (-3089, 702.5, 7)), bevwilshire=(0, None, (-5723.8, 3842, 8)), dodger=(4, 153.2, (9109, 3063, 78)), coliseum=(26, 54.0), sofi=(30, 33.0), urban=(0, None, (10.6, 11)), bhskylt=(0, None, 'gras', [[-5975.0, 3265.7], [-5958.3, 3251.4], [-5946.6, 3265.1], [-5963.3, 3279.4]]), getty=(0, 264.5, [[-12664.5, 2733.7], [-12659.2, 2756.5], [-12647.2, 2771.2], [-12615.1, 2776.8], [-12606.4, 2771.3], [-12602.1, 2760.8], [-12606.2, 2745.0], [-12600.2, 2738.0], [-12585.6, 2733.6], [-12580.0, 2712.0], [-12560.0, 2710.0], [-12551.6, 2751.8], [-12521.1, 2768.2], [-12511.3, 2802.9], [-12494.3, 2801.9], [-12485.1, 2811.7], [-12467.7, 2820.4], [-12450.3, 2808.3], [-12440.0, 2808.4], [-12405.0, 2784.4], [-12403.7, 2774.1], [-12390.3, 2762.0], [-12395.7, 2730.0], [-12423.8, 2712.5], [-12440.9, 2689.1], [-12451.6, 2685.0], [-12511.6, 2605.0], [-12494.5, 2586.7], [-12487.2, 2571.1], [-12491.6, 2547.0], [-12506.3, 2524.1], [-12511.4, 2503.8], [-12550.2, 2495.5], [-12562.2, 2485.5], [-12609.4, 2477.0], [-12616.8, 2516.4], [-12604.0, 2545.0], [-12596.0, 2570.0], [-12640.0, 2590.0], [-12657.0, 2615.0], [-12658.0, 2645.0], [-12645.0, 2662.0], [-12650.0, 2705.0]], '45e7c1a5 b4209810 6784f833 ca235779 dd6b18de ff743e08 25bd4fa5 39aa8b77 905e0665 8cd856fe fc1990bd c12a6994 032dfa52 b68021a9 f3604840 431601b6 ef9e4920 f38962e2 fff8579c 7d53dda7 a76c2f59 8047c47c 43998e5e 7bd56d12 45f8b854 56ce1710 1f97087f 15b8636d'.split()), watts=(0, None, (26, 11)),
    bowl=(0, None, [(-39.6, -1227.5), (-46, -1242), (-42, -1262), (-28, -1259.5), (13, -1240), (9, -1213), (-3.4, -1212), (3.4, -1191.6), (11, -1166.5), (8, -1140.4), (-1.6, -1115.4), (-20, -1095.4), (-42, -1089.4), (-58, -1087), (-76, -1090), (-93, -1100), (-108, -1117), (-116.6, -1138), (-116.4, -1152), (-112.6, -1170), (-102.4, -1194), (-84.6, -1214), (-63, -1230.6), (-52, -1238)], ['f8a33734', 'f3ad8278'])))   # tredje talet: en rund plan (x, z, radie) i stället för husets kontur, för en plats utan hus: halva bredden och djupet, stenlagt, eller en hel kontur i betong och husen som ska bort; 'gras' + kontur: bara fritt från träd
TILL = dict(lowlib=['4a05ae7c', '92f4da33'], ellis=['f06ff3c3', '4fb23b0a'], seaport=['2f16f618'], sofi=['05c438c5'], cloisters=['71f2d1f9'], wtc=['6b866d52'], intrepid=['32ad7098', '6ab5a861', '5a5b4ece', 'd3c043d2', '31cee60e', 'c7674ee4'])   # fler hus som hör till landmärket
# Torg framför ett landmärke: höjd över havet och kontur. Marken blir plan och stenlagd där (trappor och fontäner ritas av landmärket).
TORG = dict(nyc=dict(jane=(1.3, [[-593.6, 5936.2], [-569.1, 5936.2], [-569.1, 5960.8], [-593.6, 5960.8]]), parkkarusell=(18.8, [[861.4, -1314.4], [854.3, -1321.0], [853.9, -1330.6], [860.5, -1337.7], [870.1, -1338.1], [877.2, -1331.5], [877.6, -1321.9], [871.0, -1314.8]]), lowlib=(42.6, [[1943.1, -5553.3], [2006.8, -5517.8], [1990.8, -5489.0], [1927.0, -5524.5]])), la={})
# butiker i landmärken, med riktiga rum innanför: id, sort, namn, undertitel, bredd, färger (vägg, skylt, text), dörr (x, z, riktning ut), höjd över landmärket (None = gatan utanför), meny. Skrivs till shops.json. Samma dörrar finns i OV_DORR i src/world/la10.ts.
_ov = lambda t, s, q: (round(-68.5 + .9063 * t - .4226 * s, 2), round(-82 + .4226 * t + .9063 * s, 2), round(-q * .9063, 4), round(-q * .4226, 4))
_an = lambda t: (round(307.85 + .2139 * t, 2), round(-2448.5 - .9769 * t, 2), .9769, .2139)   # Ansonias fasad mot Broadway
GATA = {'ansonia': lambda nx, nz, y: 'Broadway', 'wiltern': lambda nx, nz, y: 'Western Avenue' if nx < -.9 else 'Wilshire Boulevard', None: lambda nx, nz, y: 'Hollywood Boulevard' if nx == 0 or y else 'Highland Avenue'}   # gatan som dörren ligger vid
BUTIKER = dict(nyc=[('ansonia', 69, [('anhem', 'inredning', 'VERDI & WEST HOME', 'Furniture', 15, ['d8d1c1', '23473a', 'ffe9c4'], _an(14.5), None), ('ankafe', 'diner', 'ARIA CAFE', 'Coffee', 14, ['d8d1c1', '23473a', 'ffe6b8'], _an(-16), None, 'kaffe')])], la=[('ovation', 22.5, [
    ('ovklader1', 'klader', 'SECOND TAKE', 'Clothing', 15, ['d9d2c6', '1d2326', 'ffe9d0'], (-176.6, -9.4, 0, 1), None), ('ovmat1', 'mat', 'BOULEVARD PROVISIONS', 'Groceries', 17, ['cfc6b4', '1f4a3a', 'fff3d8'], (-157.1, -9.4, 0, 1), None),
    ('ovdiner1', 'diner', 'MARQUEE BURGER', 'Restaurant', 16, ['d6ccba', '8a1f22', 'ffe6b8'], (-82.7, -14.5, 0, 1), None, 'burgare'), ('ovel1', 'elektronik', 'PIXEL & PINE', 'Electronics', 16, ['c9cdd0', '16324a', 'd8f0ff'], (-63.4, -14.5, 0, 1), None), ('ovjuvel1', 'juvel', 'STARLET JEWELERS', 'Jewelry', 13, ['ded4c4', '2a1c30', 'ffe2a8'], (-44.1, -14.5, 0, 1), None),
    ('ovdiner2', 'diner', 'BACKLOT COFFEE', 'Coffee', 14, ['cdbfa8', '3a2a1e', 'ffe3ba'], (-16.4, -44, 1, 0), None, 'kaffe'), ('ovklader2', 'klader', 'HIGHLAND DENIM', 'Clothing', 14, ['cfd0cc', '24344a', 'ffffff'], (-16.4, -64, 1, 0), None), ('ovbio', 'bio', 'DOLBY THEATRE', 'Film Premieres', 18, ['d8cfc0', '5a0f18', 'ffe2b0'], (-134, -77, 0, 1), 5.4),
    ('ovglass', 'diner', 'SUNSET SCOOPS', 'Ice Cream', 15, ['ece8df', 'b8475e', 'fff4e6'], _ov(19.5, 9.5, 1), 5.4, 'glass'), ('ovklader3', 'klader', 'RED CARPET ROW', 'Clothing', 15, ['ece8df', '7a1620', 'ffe9d0'], _ov(19.5, -9.5, 1), 5.4), ('ovarkad', 'arkad', 'HIGH SCORE HALL', 'Arcade', 15, ['ece8df', '23184a', '9fe8ff'], _ov(-19.5, 3, -1), 5.4), ('ovfrisor', 'frisor', 'HAIR & MAKEUP', 'Salon', 12, ['ece8df', '3a3436', 'ffd9d0'], _ov(-19.5, -12.5, -1), 5.4)]),
    ('fnbank', 58, [('fnbank1', 'bank', 'HIGHLAND TRUST', 'Bank', 13, ['d9ccb2', '3a2c1c', 'ffe2a8'], (27.2, -10.15, 0, 1), None)]),
    ('wiltern', 50, [('wlklubb', 'klubb', 'THE WILTERN', 'Concert Hall', 12, ['5f9e93', '173a36', 'ffb070'], (2748.8, 4448.65, -.673, -.7396), None, 'klubb'), ('wlkaffe', 'diner', 'GREEN TILE COFFEE', 'Coffee', 11.4, ['5f9e93', '173a36', 'ffe6b8'], (2773.15, 4443.75, -.0181, -.9998), None, 'kaffe'),
        ('wlbbq', 'diner', 'SEOUL SMOKE BBQ', 'Korean Barbecue', 11.4, ['5f9e93', '5a1a22', 'ffe0b0'], (2805.35, 4443.17, -.0181, -.9998), None, 'bbq'), ('wlklader', 'klader', 'WESTERN THREADS', 'Clothing', 11, ['5f9e93', '1d2326', 'ffe9d0'], (2744, 4478.25, -1, .008), None)])])
PLATSER = dict(nyc=[('rink', 'The Rink at Rockefeller Center', 'rink', [(586, -78)]), ('pir66', 'Pier 66 Maritime', 'pir66', [(-2007.5, 654.9), (-2051.7, 629.6)]), ('bethesda', 'Bethesda Fountain', 'bethesda', [(1238.5, -1811.8)]), ('little', 'Little Island', 'little', [(-2120.0, 1776.0)])], la=[('getty', 'The Getty Center', 'getty', [(-12540, 2690)]), ('angels', 'Angels Flight', 'angels', [(8130, 5548), (8198, 5600)]), ('venice', 'Venice Sign', 'venice', [(-12342.2, 12632.5), (-12329.8, 12649.5)]), ('bhskylt', 'Beverly Hills Sign', 'bhskylt', [(-5968, 3257), (-5961.5, 3264.6)]), ('hollywood', 'Hollywood Sign', 'hollywood', [(1527 + i * 13.1, -3600.5 - i * 1.35) for i in range(9)]), ('pier', 'Santa Monica Pier', 'pier', 'bana'), ('sjatte', 'Sixth Street Viaduct', 'sjatte', 'viadukt'), ('pylons', 'Airport Light Pylons', 'pylons', [(-5368, 17275)]), ('urban', 'Urban Light', 'urban', [(-1893, 4276)]), ('watts', 'Watts Towers', 'watts', [(8999.5, 18074.0)]), ('bowl', 'Hollywood Bowl', 'bowl', [(x, z) for z in range(-1240, -1070, 10) for x in range(-130, 31, 10)])])
# broar: namn, byggare, torn (x, z), tornens höjd, sidospannens längd, brons halva bredd
BROAR_ = dict(nyc=[
    ('brooklyn', 'Brooklyn Bridge', 'brooklyn', [(-747.5, 5985), (-1083.5, 5634)], 82.9, 284, 14.8), ('manhattan', 'Manhattan Bridge', 'manhattan', [(-505.5, 5462), (-332.5, 5873)], 102, 221, 21.6),
    ('williamsburg', 'Williamsburg Bridge', 'williamsburg', [(1354.5, 5024), (901.5, 4842.5)], 94, 182, 20.4), ('queensboro', 'Ed Koch Queensboro Bridge', 'queensboro', [(2226.5, -97.5), (2540.5, 81.5), (2706, 176.5), (2967.5, 325.5)], 106.7, 140, 14.6),
    ('gwb', 'George Washington Bridge', 'gwb', [(2256, -10534), (3290, -10268)], 184, 190, 18.4), ('rfk', 'Robert F. Kennedy Bridge', 'rfk', [(4860, -2588), (5071, -2224.5)], 96, 206, 17.2)], la=[])


# Bostadshus där man kan köpa en lägenhet (src/world/bostadshus.ts): id, kartans hus, adress, område, lägenhetens plan, hur högt upp (0-1), sockelns höjd, dörren mot (x, z), utsikten mot (x, z), våningshöjd, utseende
BOST = dict(nyc=[('ny_432', 'd7906682', '432 PARK AVENUE', 'Midtown Manhattan', 'takvaning', 1, 9.5, (-.47, .88), (.48, -.88), 4.73, 'betong'),
                 ('ny_cpw', 'fe75c1d4', '279 CENTRAL PARK WEST', 'Upper West Side', 'lagenhet', .8, 9.9, (.87, .49), (.87, .49), 3.3, 'tegel'),
                 ('ny_kaj', 'ba00c3a0', '2 NORTH 6TH PLACE', 'Williamsburg, Brooklyn', 'studio', .62, 7, (.78, .63), (-.66, .75), 3.1, 'glas')],
            la=[('la_sierra', 'b3407f3c', '9255 DOHENY ROAD', 'West Hollywood', 'takvaning', 1, 7, (0, 1), (0, 1), 3.5, 'balkong'),
                ('la_flower', 'f20a5792', '705 WEST 9TH STREET', 'Downtown Los Angeles', 'lagenhet', .72, 9, (-.61, .79), (.62, -.78), 3.3, 'puts'),
                ('la_hav', 'e1a0a0ec', '1221 3RD STREET', 'Santa Monica', 'studio', .8, 5.5, (.72, -.69), (-.72, .7), 3.1, 'vit')])


def bostader(c, bort, block):
    """Bostadshusen som hotell i hotels.json: torn ur kartans delar, dörren mitt på den fasad som vetter mot gatan."""
    dem, n, *_ = pickle.load(open(f'{ROOT}/data/cache/{STAD}/prep.pkl', 'rb')); G = [(shapely.LineString(np.asarray(e['q'])[:, :2]), n.ways[e['w']]) for e in n.edges if not n.ways[e['w']]['tunnel']]; ET = shapely.STRtree([l for l, _ in G]); ut = []
    pts = lambda p: [[round(float(x), 2), round(float(z), 2)] for x, z in np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)[:-1]]; en = lambda g: max(getattr(g, 'geoms', [g]), key=lambda q: q.area)
    alla = c.execute(f"SELECT id,height,wkb FROM '{RAW}/ov_building.parquet'").fetchall(); ra = shapely.from_wkb([r[2] for r in alla]); TR = shapely.STRtree(shapely.transform(ra, lambda a: np.stack(ll2xz(a[:, 0], a[:, 1]), 1)))
    for id_, pre, namn, omr, plan, cfl, hp, dn, vy, flh, stil in BOST[STAD]:
        i, h, w = c.execute(f"SELECT id,height,wkb FROM '{RAW}/ov_building.parquet' WHERE id LIKE '{pre}%'").fetchone(); D = [(a, en(T(q)).simplify(.3)) for a, q in c.execute(f"SELECT height,wkb FROM '{RAW}/ov_building_part.parquet' WHERE building_id=?", [i]).fetchall() if a and T(q).area > 60] or [(h, en(T(w)).simplify(.3))]
        U = shapely.unary_union([g for _, g in D]); ids = [i]
        for j, hj, k in (alla[q] for q in TR.query(U)):   # en låg del som huset står på är ett eget hus i kartan; små hus ovanpå följer med
            if j == i: continue
            q = T(k); a = q.intersection(U).area
            if a > .3 * U.area: D.append((hj or 8, en(q).simplify(.3))); ids.append(j)
            elif a > .6 * q.area: ids.append(j)
        D.sort(key=lambda d: -d[0]); best = None; U = shapely.unary_union([g for _, g in D])
        for hh, g in D:
            q = np.asarray(shapely.geometry.polygon.orient(g, 1.0).exterior.coords)
            for a, b in zip(q[:-1], q[1:]):
                L = float(np.hypot(*(b - a))); nn = np.array([(b - a)[1], -(b - a)[0]]) / max(L, .01)
                if L > 9 and nn @ np.array(dn) > .85 and not U.contains(shapely.Point(*((a + b) / 2 + nn * 1.5))) and (best is None or L > best[0] + 1): best = (L, (a + b) / 2, nn)
        L, m, nn = best; o = m + nn * 3; P = shapely.Point(*o); fram = 30.
        for k in ET.query(P.buffer(40)):   # hur långt det är till körbanan rakt fram
            l, wy = G[k]; x = l.intersection(shapely.LineString([m, m + nn * 40]))
            if not x.is_empty and wy['cid'] <= 13: fram = min(fram, shapely.Point(*m).distance(x) - wy['w'] / 2)
        gy = float(dem(*(m + nn * 2))); lo = min(float(dem(*g.exterior.interpolate(s).coords[0])) for _, g in D for s in np.arange(0, g.exterior.length, 3)) - gy
        ut.append(dict(id=id_, name=namn, sub=omr, theme='', fac=stil, crown='', col=['d8d4cc', '33424c', 'b8b2a6', 'ffe2b8'], hp=hp, pod=[], tow=[dict(p=pts(g), h=round(float(a), 1)) for a, g in D], door=[round(float(m[0]), 2), round(float(m[1]), 2), round(float(nn[0]), 4), round(float(nn[1]), 4), round(L, 1)], y=round(gy + .04, 2), lo=round(min(0, lo), 1), pyl=None, feature=None, at=None, dome=None, shop=0, condo=plan, cfl=cfl, tak=round(fram, 1), vy=list(vy), flh=flh))
        bort.append(dict(id=id_, ids=ids)); X = U.bounds; block |= {(math.floor(x / CHUNK), math.floor(z / CHUNK)) for x in X[::2] for z in X[1::2]}; print(id_, 'torn', [(t['h'], len(t['p'])) for t in ut[-1]['tow']], 'dörr', ut[-1]['door'], 'till gatan', ut[-1]['tak'], 'mark', ut[-1]['y'], ut[-1]['lo'], 'block', sorted({(math.floor(x / CHUNK), math.floor(z / CHUNK)) for x in X[::2] for z in X[1::2]}))
    return ut


def T(w): return shapely.transform(shapely.from_wkb(w), lambda a: np.stack(ll2xz(a[:, 0], a[:, 1]), 1))
def ring(p): return [[round(x, 2), round(z, 2)] for x, z in max(getattr(p, 'geoms', [p]), key=lambda q: q.area).simplify(.15).exterior.coords[:-1]]


def hojd(n, x, z, r=30):
    """Körbanans höjd: medel av de broar som passerar inom r meter."""
    v = []
    for e in n.edges:
        w = n.ways[e['w']]
        if not w['bridge'] or w['cid'] > 11: continue
        q = np.asarray(e['q'])[:, :2]
        if abs(q[0, 0] - x) > 900 or abs(q[0, 1] - z) > 900: continue
        a, b = q[:-1], q[1:]; d = b - a; t = np.clip(((np.array([x, z]) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1); P = a + d * t[:, None]; D = np.hypot(P[:, 0] - x, P[:, 1] - z); i = int(D.argmin())
        if D[i] < r: s = np.r_[0, np.cumsum(np.hypot(*d.T))]; f = (s[i] + t[i] * (s[i + 1] - s[i])) / s[-1]; v.append(n.y[e['a']] * (1 - f) + n.y[e['b']] * f)
    return max(v) if v else None


def main():
    c = duckdb.connect(); bort, lm, block = [], [], set()
    for id_, namn, k, pre, tabort in HUS[STAD]:
        i, h, w = c.execute(f"SELECT id,height,wkb FROM '{RAW}/ov_building.parquet' WHERE id LIKE '{pre}%'").fetchone(); g = T(w); r = ring(g); x, z = g.centroid.x, g.centroid.y; hel = tabort and len(FRI[STAD].get(id_, ())) == 3 and isinstance(FRI[STAD][id_][2], list)   # egen kontur, med gården i mitten
        if hel: r = FRI[STAD][id_][2]
        D = [(a or 0, b or 0, ring(T(q)), (rs or '')) for a, b, q, rs in c.execute(f"SELECT height,min_height,wkb,roof_shape FROM '{RAW}/ov_building_part.parquet' WHERE building_id=?", [i]).fetchall()]
        a, _, b, _ = g.bounds; m = mark(math.floor(min(p[0] for p in r) / 10) * 10, math.floor(min(p[1] for p in r) / 10) * 10, math.ceil((max(p[0] for p in r) - min(p[0] for p in r)) / 10) + 2, math.ceil((max(p[1] for p in r) - min(p[1] for p in r)) / 10) + 2)
        G = [m['h'][j * m['nx'] + q] for j in range(m['nz']) for q in range(m['nx']) if g.buffer(12).contains(shapely.Point(m['x'] + q * 10, m['z'] + j * 10))]
        lm.append(dict(id=id_, name=namn, k=k, x=round(x, 2), z=round(z, 2), y=FRI[STAD].get(id_, (0, None))[1] or round(float(np.median(G)), 2), p=r, h=h or 0, delar=[dict(h=round(p, 1), m=round(q, 1), r=o, t=t) for p, q, o, t in sorted(D)] if k in ('chrysler', 'empire', 'stpatrick', 'liberty', 'cityhall', 'usbank', 'hearst', 'woolworth', 'klocktorn', 'spruce', 'borsen') else []))
        if not tabort and id_ in FRI[STAD]: q = FRI[STAD][id_][2]; bort.append(dict(id=id_, ids=[], fri=[[round(q[2] * math.cos(a / 24 * math.tau) + q[0], 1), round(q[2] * math.sin(a / 24 * math.tau) + q[1], 1)] for a in range(24)], y=None))   # trappan framför ett hus som är kvar: inga kaféstolar eller träd mitt i stegen
        if tabort:
            fr = FRI[STAD].get(id_); till = [q for p in TILL.get(id_, []) for q, in c.execute(f"SELECT id FROM '{RAW}/ov_building.parquet' WHERE id LIKE '{p}%'").fetchall()]
            bort.append(dict(id=id_, ids=[i, *till], **({'fri': r if len(fr) < 3 or hel else fr[3] if fr[2] == 'gras' else [[round(fr[2][2] * math.cos(a / 24 * math.tau) + fr[2][0], 1), round(fr[2][2] * math.sin(a / 24 * math.tau) + fr[2][1], 1)] for a in range(24)], 'in': FRI[STAD][id_][0], 'y': FRI[STAD][id_][1], **({'golv': 2} if hel else {})} if id_ in FRI[STAD] else {})))
            if id_ in TORG[STAD]: y_, K_ = TORG[STAD][id_]; bort.append({'id': id_ + '_torg', 'ids': [], 'fri': K_, 'in': 0, 'y': y_, 'golv': 2}); block |= {(math.floor(a / CHUNK), math.floor(b / CHUNK)) for a, b in K_}
            for X in (g.bounds[0], g.bounds[2]):
                for Z in (g.bounds[1], g.bounds[3]): block.add((math.floor(X / CHUNK), math.floor(Z / CHUNK)))
    for id_, namn, k, Q in PLATSER[STAD]:
        if Q == 'bana':   # bergochdalbanans räls ur kartan, länkad till en slinga
            L = [np.array(T(w).coords)[:, :2] for w, in c.execute(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class='roller_coaster'").fetchall()]; L = [q for q in L if q[0, 0] < -14000]; R = [L.pop(0)]
            while L: e = R[-1][-1]; i = min(range(len(L)), key=lambda j: min(np.hypot(*(L[j][0] - e)), np.hypot(*(L[j][-1] - e)))); q = L.pop(i); R.append(q if np.hypot(*(q[0] - e)) <= np.hypot(*(q[-1] - e)) else q[::-1])
            Q = [tuple(p) for q in R for p in q]; y = [0.] * len(Q)
            # hela piren: fast däck 6,4 m över vattnet, husen på den ritas av la.ts
            O = shapely.unary_union([g.buffer(.5) for g in (T(w) for w, in c.execute(f"SELECT wkb FROM '{RAW}/ov_infrastructure.parquet' WHERE class='pier'").fetchall()) if g.geom_type.endswith('Polygon') and g.distance(shapely.Point(*Q[0])) < 120]); O = max(O.geoms, key=lambda g: g.area) if O.geom_type == 'MultiPolygon' else O; O = shapely.Polygon(O.exterior).simplify(.5); H_ = [(i, h, T(w)) for i, h, w in c.execute(f"SELECT id,height,wkb FROM '{RAW}/ov_building.parquet'").fetchall()]; H_ = [(i, h, g) for i, h, g in H_ if O.contains(g.centroid)]
            pir = dict(p=ring(O), delar=[dict(h=round(min(h or 5, 12), 1), r=ring(g.simplify(.4))) for i, h, g in H_ if g.geom_type == 'Polygon' and g.area > 180 and (h or 5) < 13]); bort.append(dict(id=id_, ids=[i for i, _, _ in H_], fri=pir['p'], y=6.24)); X = O.bounds
            for a in range(math.floor(X[0] / CHUNK), math.floor(X[2] / CHUNK) + 1):
                for b in range(math.floor(X[1] / CHUNK), math.floor(X[3] / CHUNK) + 1): block.add((a, b))
        elif Q == 'viadukt':   # körbanans mittlinje över Los Angeles River, var tionde meter, med höjd
            d = pickle.load(open(f'{ROOT}/data/cache/{STAD}/prep.pkl', 'rb')); n = [v for v in d if hasattr(v, 'edges')][0]; Q, y = [], []
            for e in sorted((e for e in n.edges if n.ways[e['w']]['bridge'] and n.ways[e['w']]['nm'] in ('Whittier Boulevard', 'East 6th Street') and e['L'] > 200 and 9900 < e['q'][0][0] < 10900), key=lambda e: -e['q'][0][0]):
                G = shapely.LineString(e['q']); m = round(G.length / 10)
                for i in range(1 if Q else 0, m + 1): p = G.interpolate(i / m, normalized=True); Q.append((p.x, p.y)); y.append(round(float(n.y[e['a']] + (n.y[e['b']] - n.y[e['a']]) * i / m), 2))
        else: m = [mark(math.floor(x / 10) * 10, math.floor(z / 10) * 10, 2, 2)['h'] for x, z in Q]; y = [round(sum(h) / 4, 2) for h in m]
        if id_ in FRI[STAD]:
            x, z = Q[0]; u = np.array([.476, -.879]) if STAD == 'nyc' else np.array([1, 0]); v = np.array([-u[1], u[0]]); E_ = FRI[STAD][id_][2:]; gras = bool(E_) and E_[0] == 'gras'; egen = bool(E_) and isinstance(E_[0], list); A_, B_ = E_[0] if E_ and not egen and not gras else (27, 18)
            K_ = E_[1] if gras else [list(p) for p in E_[0]] if egen else [[round(float(a), 2) for a in np.array([x, z]) + u * s + v * t] for s, t in ((-A_, -B_), (A_, -B_), (A_, B_), (-A_, B_))]; ids = [i for i, in c.execute(f"SELECT id FROM '{RAW}/ov_building.parquet'").fetchall() if i[:8] in E_[1]] if egen else []
            bort.append(dict(id=id_, ids=ids, **({'golv': 2} if E_ and not gras else {}), fri=K_, y=FRI[STAD][id_][1])); block |= {(math.floor(a / CHUNK), math.floor(b / CHUNK)) for a, b in K_}
        x, z = np.mean([p[0] for p in Q]), np.mean([p[1] for p in Q]); lm.append(dict(id=id_, name=namn, k=k, x=round(float(x), 2), z=round(float(z), 2), y=FRI[STAD].get(id_, (0, None))[1] or round(float(np.median(y)), 2), pkt=[[round(float(a), 2), h, round(float(b), 2)] for (a, b), h in zip(Q, y)], **(pir if id_ == 'pier' else dict(p=None))))
    if BROAR_[STAD]:
        TORN = [(i, T(w)) for i, w in c.execute(f"SELECT id,wkb FROM '{RAW}/ov_building.parquet' WHERE class='bridge_structure'").fetchall()]
        d = pickle.load(open(f'{ROOT}/data/cache/{STAD}/prep.pkl', 'rb')); n = [v for v in (d if isinstance(d, (tuple, list)) else d.values()) if hasattr(v, 'edges')][0]
        for id_, namn, k, T_, h, sida, w in BROAR_[STAD]:
            A, B = np.array(T_[0], float), np.array(T_[-1], float); u = (B - A) / np.hypot(*(B - A)); L = float(np.hypot(*(B - A))); mid = (A + B) / 2; P = []
            for s in np.arange(-L / 2 - sida, L / 2 + sida + 1, (L + 2 * sida) / round((L + 2 * sida) / 24)): y = hojd(n, *(mid + u * s)); P.append((float(s), y))
            for t in T_:   # kartans egna "hus" för tornen ritas annars en gång till, med fönster
                for i, g in TORN:
                    if g.distance(shapely.Point(*t)) < 16: bort.append(dict(id=id_, ids=[i])); block |= {(math.floor(X / CHUNK), math.floor(Z / CHUNK)) for X in g.bounds[::2] for Z in g.bounds[1::2]}
            y0 = [p for p in P if p[1] is not None]; P = [[round(s, 1), round(float(np.interp(s, [p[0] for p in y0], [p[1] for p in y0])), 2)] for s, _ in P]
            lm.append(dict(id=id_, name=namn, k=k, x=round(float(mid[0]), 2), z=round(float(mid[1]), 2), y=0, p=None, h=h, br=dict(u=[round(float(v), 5) for v in u], T=[round(float((np.array(t) - mid) @ u), 1) for t in T_], sida=sida, w=w, P=P)))
            print(namn, 'spann', round(L), 'höjd vid tornen', [round(float(np.interp((np.array(t) - mid) @ u, [p[0] for p in P], [p[1] for p in P])), 1) for t in T_], 'mitt', round(float(np.interp(0, [p[0] for p in P], [p[1] for p in P])), 1))
    bost = bostader(c, bort, block); but = []
    for id_, h, rad in BUTIKER[STAD]:
        y0 = next(q['y'] for q in lm if q['id'] == id_)
        for i, typ, namn, sub, w, col, (x, z, nx, nz), y, *like in rad: fx, fz = x + nx * 2.5, z + nz * 2.5; gx, gz = math.floor(fx / 10) * 10, math.floor(fz / 10) * 10; m = mark(gx, gz, 2, 2)['h']; u, v = (fx - gx) / 10, (fz - gz) / 10; but.append(dict(id=i, kind=typ, name=namn, sub=sub, w=w, h=h, col=col, street=GATA.get(id_, GATA[None])(nx, nz, y), y=round(y0 + y, 2) if y is not None else round(float((m[0] * (1 - u) + m[1] * u) * (1 - v) + (m[2] * (1 - u) + m[3] * u) * v), 2), door=[x, z, nx, nz, w + 1.4], **(dict(like=like[0]) if like else {})))
    json.dump(dict(shops=but), open(f'{OUT}/shops.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    json.dump(bort, open(f'{ROOT}/tools/map/marken_{STAD}.json', 'w'), ensure_ascii=False); json.dump(dict(hotels=bost, landmarks=lm), open(f'{OUT}/hotels.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    sp = f'{ROOT}/src/data/spann.json'; q = json.load(open(sp)) if os.path.exists(sp) else {}; q[STAD] = [[o['x'], o['z'], *o['br']['u'], round((o['br']['T'][-1] - o['br']['T'][0]) / 2 + o['br']['sida'])] for o in lm if 'br' in o]; json.dump(q, open(sp, 'w'), separators=(',', ':'))   # här hänger körbanan i kablar: inga pelare under (chunkBuild.ts)
    json.dump(sorted(block), open(f'{ROOT}/data/cache/{STAD}/marken_block.json', 'w')); print(len(lm), 'landmärken,', len(block), 'block att bygga om,', os.path.getsize(f'{OUT}/hotels.json') // 1024, 'kB'); print([(q['id'], q['y']) for q in lm])


if __name__ == '__main__': main()
