"""Skriver in målningarna i ASSETS.md ur konst.json (bara lager som finns i public/tex/konst)."""
import hashlib, json, os, re
har = lambda n: os.path.exists('data/cache/konst/' + hashlib.md5(n.encode()).hexdigest()[:12] + '.jpg')  # bara bilder som faktiskt kom fram
L=json.load(open('tools/assets/konst.json')); p='ASSETS.md'; s=open(p).read(); s=re.sub(r'\n## Målningar.*','',s,flags=re.S).rstrip('\n')
rad=[f"| `{k}` | "+'; '.join(re.sub(r'\.(jpe?g|png)$','',b[0]).replace('|','/') for b in v if har(b[0]))+' |' for k,v in L.items() if os.path.exists(f'public/tex/konst/{k}.ktx2')]
s+="\n\n## Målningar på hotellens väggar och tak\nBilder av gamla målningar, hämtade från Wikimedia Commons (`commons.wikimedia.org/wiki/File:<namn>`). Alla konstnärer är döda sedan länge, verken är fria (public domain). Hämtas av `tools/assets/konst.py`, packas av `pack_konst.mjs`, ligger i `public/tex/konst`.\n\n| Fil | Målningar (filnamn på Commons) |\n|---|---|\n"+'\n'.join(rad)+'\n'
open(p,'w').write(s); print(len(rad),'lager')
