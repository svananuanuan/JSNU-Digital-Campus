"""Package only the selected production, source or acceptance files, verify each archive."""
from pathlib import Path
import hashlib,zipfile,sys,tempfile
root=Path(__file__).resolve().parents[1]
(root/'.cache').mkdir(exist_ok=True)
out=root/'release'
out.mkdir(exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def allowed(p):
 return p.is_file() and not any(t in {'.cache','__pycache__','node_modules','release','.git'} for t in p.parts) and not p.name.startswith('.env') and p.suffix.lower() not in {'.zip','.pyc','.bak','.tmp','.pem','.key','.pfx'}
def archive(kind):
 if kind=='DIST':
  base=root/'dist'
  files=[p for p in base.rglob('*') if allowed(p)]
  assert (base/'index.html') in files and len(files)==len([p for p in base.rglob('*') if p.is_file()])
 elif kind=='SOURCE':
  base=root
  files=[root/f for f in ['README.md','CHANGELOG.md','USER_GUIDE.md','DEPLOY.md','package.json','package-lock.json','tsconfig.json','vite.config.js','.gitignore','index.html','review.html','start.bat','preview.bat','reports/roots.json','reports/source.json','reports/web02/asset-hashes.txt']]
  files += [p for d in ['public','scripts','src','deploy'] for p in (root/d).rglob('*') if allowed(p)]
  assert len([p for p in files if p.suffix=='.glb'])==65
 elif kind=='REPORTS':
  base=root
  files=[p for p in (root/'reports').rglob('*') if allowed(p)]
  assert all(root/'reports'/f'WEB{i:02}.md' in files for i in range(1,9))
  files.extend([root/f for f in ['README.md','CHANGELOG.md','USER_GUIDE.md','DEPLOY.md','deploy/nginx-campus.conf']])
 else:raise ValueError(kind)
 dest=out/('JSNU_WEB_CAMPUS_'+kind+'.zip')
 tmp=dest.with_suffix('.part')
 with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for p in sorted(files):
   assert allowed(p)
   rel=p.relative_to(base).as_posix()
   z.write(p,rel)
 with zipfile.ZipFile(tmp) as z:
  assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))==len(files)
  assert not any(name.startswith('/') or '..' in Path(name).parts for name in z.namelist())
  if kind=='DIST':
   target=Path(tempfile.mkdtemp(prefix='dist08-',dir=root/'.cache'))
   z.extractall(target)
   assert all(sha(target/p.relative_to(base))==sha(p) for p in files)
   (root/'.cache/extracted08.txt').write_text(str(target),'utf8')
   print(target,flush=True)
  if kind=='SOURCE':
   assert all(f in z.namelist() for f in ['scripts/preview.mjs','package-lock.json','start.bat','preview.bat','src/main.js'])
 tmp.replace(dest)
 print(kind,len(files),dest.stat().st_size,sha(dest),flush=True)
for kind in sys.argv[1:] or ['DIST','SOURCE','REPORTS']:
 if kind!='SUMS':archive(kind)
if 'SUMS' in sys.argv or not sys.argv[1:]:
 zips=[out/('JSNU_WEB_CAMPUS_'+kind+'.zip') for kind in ['SOURCE','DIST','REPORTS']]
 text=''.join(sha(p)+'  '+p.name+'\n' for p in zips)
 (out/'SHA256SUMS.txt').write_text(text,'ascii')
 for line in text.splitlines():
  code,name=line.split('  ')
  assert sha(out/name)==code
