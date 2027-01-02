"""Skriver in målningarna i ASSETS.md ur konst.json (bara lager som finns i public/tex/konst)."""
import hashlib, json, os, re
har = lambda n: os.path.exists('data/cache/konst/' + hashlib.md5(n.encode()).hexdigest()[:12] + '.jpg')  # bara bilder som faktiskt kom fram
alla = os.path.isdir('data/cache/konst') and len(os.listdir('data/cache/konst')) > 150  # originalen finns bara på maskinen som hämtade dem: utan dem rörs inte hotellens lista
L=json.load(open('tools/assets/konst.json')); p='ASSETS.md'; s=open(p).read(); s=re.sub(r'\n## Målningar.*' if alla else r'\n## Målningar i konstmuseerna.*','',s,flags=re.S).rstrip('\n')
rad=[f"| `{k}` | "+'; '.join(re.sub(r'\.(jpe?g|png)$','',b[0]).replace('|','/') for b in v if har(b[0]))+' |' for k,v in L.items() if os.path.exists(f'public/tex/konst/{k}.ktx2')]
if alla: s+="\n\n## Målningar på hotellens väggar och tak\nBilder av gamla målningar, hämtade från Wikimedia Commons (`commons.wikimedia.org/wiki/File:<namn>`). Alla konstnärer är döda sedan länge, verken är fria (public domain). Hämtas av `tools/assets/konst.py`, packas av `pack_konst.mjs`, ligger i `public/tex/konst`.\n\n| Fil | Målningar (filnamn på Commons) |\n|---|---|\n"+'\n'.join(rad)+'\n'
M=json.load(open('tools/assets/museum.json')); s+="\n\n## Målningar i konstmuseerna\nFoton av verken i museerna (`src/world/museum.ts`), samma källa och samma fria status som ovan. Beskärs av `tools/assets/museum.py`, ligger i `public/tex/museum`, texterna är egna (`src/data/tavlor.ts`).\n\n| Bild | Filnamn på Commons |\n|---|---|\n"+'\n'.join(f"| `{k}` | {re.sub(r'[.](jpe?g|png)$','',v)} |" for k,v in M.items() if os.path.exists(f'public/tex/museum/{k}.webp'))+'\n'
open(p,'w').write(s); print(len(rad),'lager')
