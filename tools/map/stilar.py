"""Husstilar och färger för New York och Los Angeles. Skriver src/data/stilar.json som både kartbyggaren och fasadmaterialet läser.
   python tools/map/stilar.py
Fält: bay/fh = fönstrens avstånd och våningshöjd (m), w/h = fönstrets del av rutan, sill = bröstning, gf = bottenvåningens höjd (0 = ingen egen), mode och layer se src/gfx/facade.ts,
over = ljusa stenbalkar över och under fönstren 0-1, bage = skjutfönster med tvärpost 0-1, sock = hur hög sockelvåning av sten (m), sid = liggande träpanel 0-1, list = taklistens djup (m), pier = lodräta pelare."""
import json, os
from config import ROOT

# färger: 0 = stilens egen. Tegel, brunsten, kalksten, målat tegel, granit, metall, glas
KULOR = ['8c8c8c', '834b3b', '935a48', 'a0684f', '71443a', 'ab775d', '5f4038', 'b5896d', '785246', '554039',   # 1-9 rött och brunt tegel
         '6a4636', '7a5643', '8a6450', '5e4236',                                                                 # 10-13 brunsten
         'c8b795', 'd4c6a8', 'bda988', 'cfc0a4', 'dcd2bc', 'b39c79', 'e0d8c6', 'a8977c',                         # 14-21 kalksten, gult tegel
         'e8e4da', 'd9d5cb', 'c6c4be', 'b0afab', '97979a', '7d7e81', '5f6164', '47494c', '323437', '1f2124',     # 22-31 vitt till svart
         'a7b3b8', '7f93a0', '5d7688', '45627a', '34506a', '2b4152', '6f9091', '4c7473', '37595c', '8aa29a',     # 32-41 blått och grönt glas
         '8a7352', '6e5638', '54412b', 'a08a66',                                                                 # 42-45 brons
         'd8b9a0', 'e3cdb4', 'cfa98a', 'e6d6a8', 'd6c27e', 'b9c4a6', 'a3b7b0', 'c5d3d4', 'd99a7c', 'e7c4b5',     # 46-55 puts i pastell
         '2f5d50', '8e2f28', '274a78', 'c98a2b', '5b6b46', '9a7fa0', '3e8f8a', 'f1efe9']                         # 56-63 målade hus
assert len(KULOR) == 64, len(KULOR)

def S(id, **k): return dict(dict(id=id, bay=2.6, fh=3.1, w=.42, h=.56, sill=.24, gf=0, mode=0, layer='brick', wall='8f4a36', glass='26323a', mirror=.12, acc='b9ab92', lit=.42, over=0, bage=0, sock=0, sid=0, list=0, pier=0, kul=[]), **k)

NYC = [
    S('hyreshus', bay=1.95, fh=3.15, w=.47, h=.60, sill=.24, gf=4.1, over=1, bage=1, list=.55, acc='a89a84', kul=[1, 2, 3, 4, 5, 8, 2, 3, 15, 19, 24, 57, 22]),
    S('brunsten', bay=2.05, fh=3.5, w=.50, h=.62, sill=.2, layer='plaster', wall='6a4636', over=.5, bage=1, list=.6, acc='5e4236', lit=.38, kul=[10, 11, 12, 13, 10, 11, 14, 24]),
    S('radhus', bay=2.0, fh=3.2, w=.46, h=.60, sill=.24, over=1, bage=1, list=.4, acc='cfc6b4', lit=.38, kul=[1, 2, 4, 3, 8, 6, 22]),
    S('lagenhet20', bay=2.7, fh=3.15, w=.46, h=.55, sill=.27, gf=0, over=.6, bage=1, sock=7, list=.5, acc='cdbfa3', lit=.45, kul=[15, 16, 17, 3, 2, 7, 19, 5, 14, 21]),
    S('loft', bay=2.5, fh=4.0, w=.76, h=.70, sill=.16, gf=4.9, layer='plaster', wall='cfc0a4', over=0, bage=1, list=.7, pier=.55, acc='b8ab93', lit=.42, kul=[17, 18, 22, 23, 24, 20, 15, 52, 2, 3, 25]),
    S('terrass', bay=2.25, fh=3.6, w=.52, h=.58, sill=.24, gf=5.2, layer='plaster', wall='c8b795', over=0, bage=1, sock=9, list=.15, pier=.85, acc='8f8268', lit=.42, kul=[14, 15, 16, 17, 18, 21, 19, 7, 24]),
    S('stalglas', bay=1.55, fh=3.75, w=.93, h=.60, sill=.24, gf=5.4, mode=2, layer='conc2', wall='3a3d40', glass='1e2a30', mirror=.42, acc='26282a', lit=.46, kul=[31, 30, 29, 44, 43, 28, 26, 32]),
    S('glas', bay=1.5, fh=4.0, w=.97, h=.90, sill=.05, gf=6, mode=2, layer='conc2', wall='8a99a2', glass='4d6f86', mirror=.62, acc='9aa6ac', lit=.40, kul=[33, 34, 35, 36, 32, 38, 39, 41, 37]),
    S('efterkrig', bay=3.2, fh=2.85, w=.60, h=.48, sill=.3, gf=0, acc='d8d4ca', lit=.48, kul=[22, 23, 24, 3, 7, 15, 25, 2]),
    S('kommunal', bay=3.0, fh=2.7, w=.42, h=.46, sill=.32, acc='8c7a68', lit=.52, kul=[2, 3, 1, 5]),
    S('magasin', bay=3.6, fh=4.2, w=.66, h=.56, sill=.28, gf=0, over=.7, acc='9c8a74', lit=.22, kul=[1, 2, 4, 3, 24, 26, 8]),
    S('trahus', bay=2.6, fh=2.9, w=.36, h=.52, sill=.28, layer='plaster', wall='d9d5cb', sid=1, bage=1, acc='efece2', lit=.4, kul=[22, 23, 24, 47, 51, 52, 53, 33, 46, 25, 20, 49]),
    S('laghus', bay=3.8, fh=3.4, w=.44, h=.52, sill=.28, gf=4.2, over=.5, list=.3, acc='c2b49a', lit=.35, kul=[2, 3, 15, 19, 24, 5, 23, 1]),
    S('pdack', bay=6.4, fh=3.1, w=.92, h=.50, sill=.38, mode=3, layer='conc2', wall='bdb6aa', acc='8a857c', lit=1, kul=[24, 25, 15]),
    S('institution', bay=2.9, fh=3.9, w=.60, h=.62, sill=.22, over=.8, sock=4, list=.4, acc='cfc4ae', lit=.2, kul=[2, 3, 15, 16, 1, 7]),
    S('kyrka', bay=4.6, fh=9, w=.30, h=.66, sill=.2, layer='conc2', wall='a8977c', over=.6, acc='c9bb9e', lit=.25, kul=[21, 16, 13, 25, 27, 2]),
    S('monument', bay=4.4, fh=6.2, w=.46, h=.66, sill=.16, layer='conc2', wall='d4c6a8', over=.8, sock=3, list=.8, pier=.6, acc='bfb193', lit=.35, kul=[15, 18, 20, 14, 23]),
    S('plat', bay=8, fh=5, w=0, h=0, sill=.6, mode=4, layer='corr', wall='b9b8b2', lit=.12, kul=[25, 26, 24, 33, 56]),
    S('granit', bay=1.9, fh=3.9, w=.60, h=.52, sill=.26, gf=5.6, layer='conc2', wall='b08f80', glass='22303a', mirror=.38, acc='8a7468', lit=.42, pier=.3, kul=[54, 25, 26, 48, 21, 28, 24]),
    S('nybygge', bay=2.4, fh=3.2, w=.70, h=.68, sill=.16, gf=4.6, layer='conc2', wall='8d9296', glass='3a5262', mirror=.4, acc='5e6468', lit=.45, kul=[26, 28, 22, 24, 2, 30, 45, 33]),
    # nya stilar läggs alltid sist: kartans rutor sparar numret
    S('palats', bay=3.0, fh=4.2, w=.42, h=.62, sill=.19, gf=6.4, layer='conc2', wall='d4c6a8', over=.75, bage=1, sock=15, list=1.0, acc='cdbfa2', lit=.40, kul=[15, 18, 17, 20, 14, 24, 16, 23, 25]),
    S('gjutjarn', bay=1.8, fh=4.2, w=.78, h=.78, sill=.12, gf=5.0, layer='plaster', wall='e0d8c6', bage=1, list=1.1, acc='d8d0bd', lit=.42, kul=[22, 20, 18, 23, 24, 17, 53, 52, 25, 22, 15, 57]),
    S('lagenhet20b', bay=2.7, fh=3.15, w=.46, h=.55, sill=.27, gf=4.7, over=.6, bage=1, sock=8, list=.5, acc='cdbfa3', lit=.45, kul=[15, 16, 17, 3, 2, 7, 19, 5, 14, 21]),   # lägenhetshus med butiker i gatuplan (väljs i stadshus.ts)
    S('efterkrigb', bay=3.2, fh=2.85, w=.60, h=.48, sill=.3, gf=4.5, acc='d8d4ca', lit=.48, kul=[22, 23, 24, 3, 7, 15, 25, 2]),
]
LA = [
    S('stuckatur', bay=3.4, fh=2.9, w=.46, h=.44, sill=.32, layer='plaster', wall='e0d8c6', acc='c9bca4', lit=.45, kul=[20, 47, 46, 49, 22, 18, 48, 53, 51, 55]),
    S('spansk', bay=3.0, fh=3.1, w=.36, h=.52, sill=.24, layer='plaster', wall='efe8da', over=.2, bage=1, acc='b99c7e', lit=.42, kul=[63, 22, 20, 47, 49, 18]),
    S('gammalt', bay=2.4, fh=3.7, w=.52, h=.58, sill=.24, gf=5, layer='plaster', wall='c8b795', over=.5, bage=1, sock=6, list=.7, pier=.35, acc='a99a7e', lit=.34, kul=[15, 16, 17, 18, 14, 3, 19, 24, 7]),
    S('tegelhus', bay=2.6, fh=3.6, w=.46, h=.58, sill=.24, gf=4.4, over=.8, bage=1, list=.35, acc='b8a88e', lit=.3, kul=[2, 3, 5, 1, 7, 24, 22]),
    S('wilshire', bay=1.6, fh=3.8, w=.94, h=.56, sill=.28, gf=5, mode=2, layer='conc2', wall='c6c4be', glass='2a3a44', mirror=.42, acc='b0afab', lit=.36, kul=[24, 23, 15, 30, 28, 22, 44, 25]),
    S('glas', bay=1.5, fh=4.0, w=.97, h=.88, sill=.06, gf=6, mode=2, layer='conc2', wall='8a99a2', glass='4d6f86', mirror=.62, acc='9aa6ac', lit=.36, kul=[33, 34, 35, 32, 38, 41, 45, 40]),
    S('granit', bay=1.8, fh=3.9, w=.60, h=.54, sill=.26, gf=6, layer='conc2', wall='b08f80', glass='22303a', mirror=.4, acc='8a7468', lit=.38, pier=.35, kul=[54, 25, 21, 48, 28, 24, 18]),
    S('nybygge', bay=2.9, fh=3.05, w=.62, h=.60, sill=.2, gf=4.4, layer='plaster', wall='e8e4da', glass='3a5262', mirror=.3, acc='6e6a62', lit=.46, kul=[22, 24, 63, 28, 54, 45, 46, 26, 60]),
    S('magasin', bay=4.4, fh=4.6, w=.62, h=.44, sill=.4, layer='conc2', wall='c9c2b4', acc='8f8a80', lit=.16, kul=[24, 15, 2, 3, 23, 25]),
    S('plat', bay=8, fh=5, w=0, h=0, sill=.6, mode=4, layer='corr', wall='c9c5bb', lit=.12, kul=[24, 25, 22, 33]),
    S('pdack', bay=8.4, fh=3.2, w=.93, h=.52, sill=.38, mode=3, layer='conc2', wall='bdb6aa', acc='9a958b', lit=1, kul=[24, 23, 15]),
    S('institution', bay=3.2, fh=3.8, w=.56, h=.52, sill=.28, layer='plaster', wall='d9cdb4', over=.3, acc='b7a88c', lit=.2, kul=[15, 18, 20, 3, 22]),
    S('kyrka', bay=4.6, fh=8, w=.28, h=.62, sill=.22, layer='plaster', wall='efe8da', over=.4, acc='c9bb9e', lit=.25, kul=[63, 20, 18, 22]),
    S('monument', bay=3.4, fh=5.2, w=.44, h=.66, sill=.16, layer='conc2', wall='e0d8c6', over=.4, sock=3, list=.4, pier=.7, acc='c9bfa9', lit=.35, kul=[20, 22, 18, 63]),
    S('bungalow', bay=3.6, fh=3.0, w=.36, h=.42, sill=.32, layer='plaster', wall='e3cdb4', sid=.5, bage=1, acc='efece2', lit=.42, kul=[22, 47, 51, 52, 53, 20, 46, 49, 24, 60, 33]),
    S('hyreshotell', bay=3.3, fh=3.05, w=.72, h=.60, sill=.2, gf=5, layer='plaster', wall='d9d5cb', glass='34505e', mirror=.36, acc='8a857c', lit=.45, kul=[22, 24, 18, 63, 28]),
    # låga butikshus längs avenyerna: skyltfönster i gatuplan. Väljs i stadshus.ts för putsade hus med butik, inte i kartan
    S('butikshus', bay=3.0, fh=3.3, w=.5, h=.5, sill=.26, gf=4.3, layer='plaster', wall='e8e0d0', acc='b8ab93', lit=.35, list=.22, kul=[20, 63]),
    # villor på kullarna: stora fönster, bara på väggen mot dalen. Väljs i stadshus.ts
    S('utsikt', bay=3.3, fh=3.0, w=.84, h=.76, sill=.09, layer='plaster', wall='ece8de', glass='30444e', mirror=.42, acc='34363a', lit=.5, kul=[22, 24]),
]
if __name__ == '__main__':
    p = os.path.join(ROOT, 'src', 'data', 'stilar.json'); json.dump(dict(kulor=KULOR, nyc=NYC, la=LA), open(p, 'w'), separators=(',', ':')); print(p, len(NYC), len(LA))
