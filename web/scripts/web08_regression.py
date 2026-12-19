"""Run the historical cases as returning visitors, preserving all old reports."""
import sys,subprocess
from pathlib import Path
site='http://127.0.0.1:5187/campus/'
out=Path('reports/web08/regression')
out.mkdir(parents=True,exist_ok=True)
Path('.cache').mkdir(exist_ok=True)
prelude="""from playwright.sync_api import Browser
_original=Browser.new_page
def _returning(self,*args,**kwargs):
 page=_original(self,*args,**kwargs)
 page.add_init_script("try{localStorage.setItem('cloud-jsnu.intro.v1','seen')}catch{}")
 return page
Browser.new_page=_returning
"""
failed=[]
for name in sys.argv[1:] or ['02','03','04','05','06','06_modes','06_cycle','07','07_retry','07_lifecycle','07_stress','07_memory']:
 folder=out/('web'+name[:2])
 folder.mkdir(exist_ok=True)
 node=name=='07_lifecycle'
 suffix='.mjs' if node else '.py'
 test=Path('scripts')/('web'+name+('_test' if '_' not in name else '')+suffix)
 code=test.read_text('utf-8-sig').replace('reports/web'+name[:2],folder.as_posix())
 if node:
  code=code.replace("await ev('enter.click()')","await ev('localStorage.setItem(\\'cloud-jsnu.intro.v1\\',\\'seen\\');enter.click()')")
 else:code=prelude+code
 tmp=Path('.cache')/('web08_'+name+suffix)
 tmp.write_text(code,'utf8')
 args=['after'] if name=='07_perf' else [site,str(folder)]
 with (out/(name+'.log')).open('w',encoding='utf8') as log:
  status=subprocess.call(['node' if node else sys.executable,'-u' if not node else '--no-warnings',str(tmp),*args],stdout=log,stderr=subprocess.STDOUT)
 (out/(name+'.status')).write_text(str(status))
 print(name,status,flush=True)
 if status:failed.append(name)
if failed:raise SystemExit(','.join(failed))
