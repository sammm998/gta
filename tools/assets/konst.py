"""Gamla målningar (fria att använda) till hotellens väggar och tak.
hamta: laddar ner små bilder från Wikimedia Commons, en i taget och sakta (namnen står i konst.json).
bygg:  gör lager om 1024 x 1024. Väggar: fyra tavlor per lager, bredd/höjd 1,42 intryckt i en kvadrat. Tak: en hel bild.
Kör: python3 -I tools/assets/konst.py hamta|bygg [lager,lager]   sedan node tools/assets/pack_konst.mjs"""
import sys, json, os, time, hashlib, io, urllib.request, urllib.parse, urllib.error
ROT = os.path.dirname(os.path.abspath(__file__)); UT = os.path.join(ROT, '../../data/cache/konst'); LISTA = json.load(open(os.path.join(ROT, 'konst.json')))
val = [k for k in LISTA if len(sys.argv) < 3 or k in sys.argv[2].split(',')]; os.makedirs(UT, exist_ok=True)
fil = lambda n: os.path.join(UT, hashlib.md5(n.encode()).hexdigest()[:12] + '.jpg')
class Vanta(Exception): pass
def hamta(n):
    u = n.replace(' ', '_'); h = hashlib.md5(u.encode()).hexdigest(); q = urllib.parse.quote(u); bas = 'https://upload.wikimedia.org/wikipedia/commons'; slut = q if len(u) < 160 else 'thumbnail.jpg'
    for a in (f'{bas}/thumb/{h[0]}/{h[:2]}/{q}/1280px-{slut}', f'{bas}/{h[0]}/{h[:2]}/{q}'):
        try:
            d = urllib.request.urlopen(urllib.request.Request(a, headers={'User-Agent': 'GameReferenceViewer/1.0 (manual reference lookup)'}), timeout=90).read()
            if d[:2] == b'\xff\xd8' or d[:4] == b'\x89PNG': return d
        except urllib.error.HTTPError as e:
            if e.code == 429: raise Vanta(int(e.headers.get('retry-after') or 10))
        except OSError: pass
    return None
if sys.argv[1] == 'hamta':  # servern ber om paus ibland: vänta så länge den säger, ta nästa bild och kom tillbaka
    for varv in range(12):
        kvar = [(k, b[0]) for k in val for b in LISTA[k] if not os.path.exists(fil(b[0]))]
        if not kvar: break
        print('varv', varv, 'kvar', len(kvar), flush=True)
        for k, n in kvar:
            try: d = hamta(n)
            except Vanta as v: print('  paus', v.args[0], n[:50], flush=True); time.sleep(v.args[0] + 1); continue
            print(k, 'ok' if d else 'SAKNAS', n, flush=True)
            if d: open(fil(n), 'wb').write(d)
            time.sleep(4)
else:
    from PIL import Image, ImageEnhance
    Image.MAX_IMAGE_PIXELS = 400_000_000
    def beskar(n, asp, box, size):
        m = Image.open(fil(n)).convert('RGB'); w, h = m.size
        if box: m = m.crop(tuple(int(v * s) for v, s in zip(box, (w, h, w, h)))); w, h = m.size
        if w / h > asp: d = int(h * asp); x = (w - d) // 2; m = m.crop((x, 0, x + d, h))
        else: d = int(w / asp); y = (h - d) // 2; m = m.crop((0, y, w, y + d))
        return m.resize(size, Image.LANCZOS)
    for k in val:
        finns = [b for b in LISTA[k] if os.path.exists(fil(b[0]))]
        if not finns: print(k, 'SAKNAS helt', flush=True); continue
        rad = (finns * 4)[:4] if len(finns) < 4 else finns[:4]  # fattas någon bild hänger en av de andra där
        if len(finns) < len(LISTA[k]): print(k, 'DUBBLETT: bilder saknas, kör hamta och bygg igen', [b[0][:50] for b in LISTA[k] if b not in finns], flush=True)
        L = Image.new('RGB', (1024, 1024)); tak = k.startswith('tak_')
        if tak: L = beskar(finns[0][0], 1, finns[0][1] if len(finns[0]) > 1 else None, (1024, 1024))
        else:
            for i, b in enumerate(rad): L.paste(beskar(b[0], 1.42, b[1] if len(b) > 1 else None, (512, 512)), ((i % 2) * 512, 512 if i < 2 else 0))
        L.save(os.path.join(UT, k + '.png')); print(k, flush=True)
