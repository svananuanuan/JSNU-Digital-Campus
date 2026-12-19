"""Re-run the existing scripts with isolated WEB07 evidence folders."""
import sys,subprocess
from pathlib import Path
site='http://127.0.0.1:5187/campus/'
out=Path('reports/web07')
failed=[]
for version in sys.argv[1:] or ['02','03','04','05','06','06_modes']:
 folder=out/('web'+version[:2])
 folder.mkdir(exist_ok=True,parents=True)
 test=Path('scripts')/('web'+version+('_test' if '_' not in version else '')+'.py')
 if version[:2] in ('05','06'):
  # Older scripts have a hard-coded output path. Only redirect that path.
  code=test.read_text('utf8').replace("Path('reports/web"+version[:2], "Path('"+folder.as_posix())
  assert folder.as_posix() in code
  test=Path('.cache')/('web07_run'+version+'.py')
  test.write_text(code,'utf8')
 with (out/('web'+version+'.log')).open('w',encoding='utf8') as log:
  code=subprocess.call([sys.executable,'-u',str(test),site,str(folder)],stdout=log,stderr=subprocess.STDOUT)
 print(version,code,flush=True)
 if code:failed.append(version)
if failed:raise SystemExit(','.join(failed))
