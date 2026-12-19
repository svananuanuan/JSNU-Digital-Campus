"""Verify original assets and unchanged WEB05 data in source and production output."""
import hashlib,json
from pathlib import Path
from collections import Counter
root=Path('public')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
expected={row.split('  ')[1].replace(chr(92),'/'):row.split('  ')[0] for row in Path('reports/web02/asset-hashes.txt').read_text(encoding='utf-8-sig').splitlines() if row.strip()}
before={
 'entrances.json':'C33325B4B7C0D857AE588DAE62DDB31088388A444E1DBBBB4705ADFB43880EBC',
 'graph.json':'FC2BFA5C2465ECA0CCBCE08D06649335145EE452DB524B3DA24DECE150A7AD4C','map.json':'F48938654C1542234183972ADBBB93687032A5EE6C7E583F1C8264FCFB9267CB'
}
result={}
for folder in [root,Path('dist')]:
 assets={(root/f.relative_to(folder)).as_posix():digest(f) for sub in ['models','textures'] for f in (folder/sub).rglob('*') if f.is_file()}
 assert assets==expected
 nav={f.name:digest(f) for f in (folder/'data/navigation').glob('*.json')}
 assert nav==before
 result[folder.name]=dict(counts=Counter(Path(k).suffix for k in assets),matched=len(assets),navigation=nav)
Path('reports/web06/integrity.json').write_text(json.dumps(result,indent=2),'utf8')
print('Both public and dist match the 82 original assets and 3 pre-WEB06 navigation files.')


