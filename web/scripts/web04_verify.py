"""Check coverage, source status, media paths, and byte equality with WEB02."""
from pathlib import Path
from collections import Counter
import json,hashlib
root=Path('public')
def data(name):return json.loads((root/'data'/(name+'.json')).read_text(encoding='utf-8'))
rows=data('places')
places={p['id']:p for p in rows}
original={p['id']:p for p in data('buildings')+data('landmarks')}
assert len(rows)==len(places)==105
for p in rows:
 i=p['id']
 assert set('id name aliases category zone description images position cameraTarget walkSpawn nearbyPlaces confidence sources'.split())<=p.keys()
 assert p['sources'] and p['name'] and p['description']
 if i in original:
  src=original[i]
  assert (p['name'],p['zone'],p['status'],p['confidence'])==(src['name'],src['zone'],src['status'],src['grade'])
  if src['status']=='placed':assert p['position']==src['position']
 else:assert p['status']=='viewpoint'
 for q in p['nearbyPlaces']:assert q!=i and places[q]['position']
 if p['status'] in ('archived','unlocated'):
  assert not any(p[k] for k in ('cameraEye','position','cameraTarget','walkSpawn','images','nearbyPlaces'))
 else:
  assert p['cameraTarget'] and p['cameraEye'] and p['images']
  for media in p['images']:
   assert media['kind']=='model'
   url=media['url']
   assert (root/url).read_bytes()==(Path('dist')/url).read_bytes()
assert (root/'data/places.json').read_bytes()==Path('dist/data/places.json').read_bytes()
expected={row.split('  ')[1].replace(chr(92),'/'):row.split('  ')[0] for row in Path('reports/web02/asset-hashes.txt').read_text(encoding='utf-8-sig').splitlines() if row.strip()}
for directory in [root,Path('dist')]:
 got={(root/p.relative_to(directory)).as_posix():hashlib.sha256(p.read_bytes()).hexdigest().upper() for d in ('models','textures') for p in (directory/d).rglob('*') if p.is_file()}
 assert expected==got
summary=dict(total=len(rows),original=len(original),byStatus=Counter(p['status'] for p in rows),
 placedGrades=Counter(p['confidence'] for p in rows if p['status']=='placed'),categories=Counter(p['category'] for p in rows),
 zones=Counter(p['zone'] for p in rows),modelImages=sum(bool(p['images']) for p in rows),spawns=sum(bool(p['walkSpawn']) for p in rows),
 originalsMatched=len(expected),webpBytes=sum(p.stat().st_size for p in (root/'views/places').glob('*.webp')),
 databaseBytes=(root/'data/places.json').stat().st_size)
Path('reports/web04/coverage.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(summary)
