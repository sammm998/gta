"""Målningarna i museerna (src/world/museum.ts): en bild per tavla i rätt proportion, utan kanter från fotot.
Originalen hämtas av konst.py (data/cache/konst). Skriver public/tex/museum/<id>.webp och src/data/tavelmatt.json (bredd genom höjd, medelfärg).
  python tools/assets/museum.py [id ...]      KARTA=ut.png = översiktsbild"""
import hashlib, json, os, sys
from PIL import Image
ROT = os.path.dirname(os.path.abspath(__file__)) + '/../..'; L = json.load(open(ROT + '/tools/assets/museum.json')); UT = ROT + '/public/tex/museum'; MF = ROT + '/src/data/tavelmatt.json'
ALLT = [b[0] for v in json.load(open(ROT + '/tools/assets/konst.json')).values() for b in v]
# egna beskärningar (vänster, topp, höger, botten i delar av bilden) där fotot har ram, färgkarta eller passepartout
SKAR = dict(kolosser=(.012, .015, .988, .955), bron=(.004, .012, .985, .965), nackros=(.02, .008, .985, .975), jatte=(.012, .016, .988, .984), regnfuji=(.008, .012, .992, .985), gulrodbla=(.008, .012, .992, .985), bagen=(.015, .012, .985, .988), vinter=(.01, .008, .99, .992), boulevard=(.006, .008, .994, .992), plommon=(.01, .008, .99, .992), bronregn=(.012, .008, .988, .992))


def kant(im):
    """Släta kanter (vita, svarta eller enfärgade rader från fotot) räknas bort."""
    g = im.convert('L').resize((320, max(1, round(320 * im.height / im.width)))); W, H = g.size; p = g.load()
    def slat(rad):
        m = sum(rad) / len(rad); return sum(abs(v - m) for v in rad) / len(rad) < 5 and (m > 205 or m < 26)
    a, b, c, d = 0, 0, W, H
    while b < H * .1 and slat([p[x, b] for x in range(W)]): b += 1
    while d > H * .9 and slat([p[x, d - 1] for x in range(W)]): d -= 1
    while a < W * .1 and slat([p[a, y] for y in range(b, d)]): a += 1
    while c > W * .9 and slat([p[c - 1, y] for y in range(b, d)]): c -= 1
    f = im.width / W; return (round(a * f) + (3 if a else 0), round(b * f) + (3 if b else 0), round(c * f) - (3 if c < W else 0), round(d * f) - (3 if d < H else 0))


def main():
    M = json.load(open(MF)) if os.path.exists(MF) else {}; os.makedirs(UT, exist_ok=True); ids = [a for a in sys.argv[1:]] or list(L)
    for i in ids:
        n = next((q for q in ALLT if q.startswith(L[i])), L[i]); f = ROT + '/data/cache/konst/' + hashlib.md5(n.encode()).hexdigest()[:12] + '.jpg'
        if not os.path.exists(f): print('SAKNAS', i, n); continue
        im = Image.open(f).convert('RGB'); k = SKAR.get(i); im = im.crop(tuple(round(v * s) for v, s in zip(k, (im.width, im.height) * 2))) if k else im.crop(kant(im))
        im.thumbnail((1280, 1280), Image.LANCZOS); im.save(f'{UT}/{i}.webp', quality=84, method=6); r, g, b = im.resize((1, 1), Image.BOX).getpixel((0, 0)); M[i] = [round(im.width / im.height, 4), f'{r:02x}{g:02x}{b:02x}']
    M = {i: M[i] for i in L if i in M}; json.dump(M, open(MF, 'w'), separators=(',', ':')); print(len(M), 'målningar,', sum(os.path.getsize(f'{UT}/{i}.webp') for i in M) // 1024, 'kB')
    if os.environ.get('KARTA'):
        K = Image.new('RGB', (2000, 1560), (70, 30, 90))
        for j, i in enumerate(M): a = Image.open(f'{UT}/{i}.webp'); a.thumbnail((192, 186)); K.paste(a, ((j % 10) * 200 + 4, (j // 10) * 194 + 4))
        K.save(os.environ['KARTA'])


main()
