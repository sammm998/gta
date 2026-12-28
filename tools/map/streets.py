"""Gatunamnsskyltar: vilket namn som ska stå vid varje trafikljus och stoppskylt -> public/world/streets.json.
Läser de färdiga blocken (kör efter build.py). {n:[namn], c:{"cx_cz":[nr i pp, korsande gata, egen gata, ...]}}"""
import gzip, json, math, re, numpy as np
from collections import Counter
from shapely.geometry import Point
from config import OUT
import build
AB = [('Boulevard', 'Blvd'), ('Avenue', 'Ave'), ('Parkway', 'Pkwy'), ('Street', 'St'), ('Road', 'Rd'), ('Drive', 'Dr'), ('Lane', 'Ln'), ('Court', 'Ct'), ('Circle', 'Cir'), ('Place', 'Pl'), ('Highway', 'Hwy'), ('Terrace', 'Ter'), ('Saint', 'St'), ('North', 'N'), ('South', 'S'), ('East', 'E'), ('West', 'W')]
def short(t):
    w = t.split(); m = dict(AB); return ' '.join(m.get(q, q) if i in (0, len(w) - 1, len(w) - 2) or q not in ('North', 'South', 'East', 'West') else q for i, q in enumerate(w))
def pp(k):
    b = gzip.open(f'{OUT}/c/{k}.bin').read(); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n])['a']
    if 'pp' not in h: return None
    t, o, c = h['pp']; return np.frombuffer(b, dict(i4='<i4', u4='<u4', i2='<i2', u2='<u2', f4='<f4')[t], c, 4 + n + o).reshape(-1, 5)
if __name__ == '__main__':
    build.init(); D = build.D; n = D.n; ix = json.load(open(f'{OUT}/index.json')); names, idx, out, st = [], {}, {}, Counter()
    def nid(t):
        if t not in idx: idx[t] = len(names); names.append(t)
        return idx[t]
    for k in ix['chunks']:
        q = pp(k); cx, cz = map(int, k.split('_')); L = []
        if q is None: continue
        for i in np.where((q[:, 0] == build.P_SIGNAL) | (q[:, 0] == build.P_STOP))[0]:
            t, x, z, a, _ = (int(v) for v in q[i]); x = cx * 500 + x / 50; z = cz * 500 + z / 50; a = a / 65535 * 2 * math.pi; dx, dz = math.sin(a), math.cos(a); sig = t == build.P_SIGNAL
            p = Point(x - dx * 9, z - dz * 9) if sig else Point(x + dx * 9, z + dz * 9); cr, own = [], []
            for j in D.eT.query(p.buffer(34 if sig else 22)):
                e = n.edges[j]; w = n.ways[e['w']]
                if not w['nm'] or w['cid'] > 11 or D.elev[j]: continue
                E = D.eL[j]; d = E.distance(p)
                if d > (34 if sig else 22): continue
                s = E.project(p); u, v = E.interpolate(max(0, s - 3)), E.interpolate(min(E.length, s + 3)); l = math.hypot(v.x - u.x, v.y - u.y) or 1; c = abs((v.x - u.x) * dx + (v.y - u.y) * dz) / l
                (own if c > .8 else cr if c < .62 else []).append((w['cid'] if sig else 0, d, w['nm']))
            o = min(own)[2] if own else ''; cr = [c for c in cr if c[2] != o]; c = min(cr)[2] if cr else ''
            if c: L += [int(i), nid(short(c)), nid(short(o)) if o else -1]; st['ljus' if sig else 'stopp'] += 1
            else: st['utan'] += 1
        if L: out[k] = L
    # namn på skolor, sjukhus, brandstationer, polis, bibliotek, kyrkor och kontor för det allmänna
    civ, used = [], {i for u in json.load(open(f'{build.ROOT}/tools/map/hotels.json')) for i in u['ids']}
    for b in D.bl:
        t = b[1]
        if not t or b[0] in used or b[2] not in ('education', 'medical', 'religious', 'civic') or b[3] in ('shelter', 'roof') or b[10].area < 150: continue
        t = re.sub(r'^(Clark County|City of Las Vegas|Las Vegas Metropolitan|City of Henderson) (?=Fire|Police|Library)', '', t); t = re.sub(r'(Station) (Number|No\.?) ', r'\1 ', t).split(' - ')[0].split(' (')[0].encode('ascii', 'ignore').decode().upper().strip()
        if not 3 < len(t) < 46: continue
        c = b[10].representative_point(); k = 'brand' if 'FIRE' in t else 'polis' if 'POLICE' in t else 'sjuk' if b[2] == 'medical' else 'kyrka' if b[2] == 'religious' else 'skola' if b[2] == 'education' else 'stad'; civ.append([round(c.x, 1), round(c.y, 1), t, k])
    print('namnhus', len(civ), Counter(q[3] for q in civ)); json.dump(dict(n=names, c=out, v=civ), open(f'{OUT}/streets.json', 'w'), separators=(',', ':'), ensure_ascii=False); print(st, len(names), 'namn', [names[i] for i in range(0, 60, 5)])
