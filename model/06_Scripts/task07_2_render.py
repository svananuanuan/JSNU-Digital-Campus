import os,sys,subprocess,time,shutil,json,datetime,statistics,hashlib
from pathlib import Path
from task07_2_shots import *
R=Path(__file__).resolve().parents[1];A=R/'09_Animations/TASK07_2';W=A/'work';FR=A/'Frames';S=R/'06_Scripts'
bl=W/'blender-5.0.1-windows-x64/blender.exe'
def run(mode,*ids):
 cmd=[bl,'-b','--factory-startup','--python-exit-code','1','-P',S/'task07_2_worker.py','--',mode,*map(str,ids)]
 with (W/(mode+'.log')).open('a',encoding='utf8') as log,(W/'gpu.csv').open('a') as metrics:
  start=time.time();p=subprocess.Popen(cmd,cwd=R,stdout=log,stderr=subprocess.STDOUT)
  while p.poll() is None:
   try:
    g=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,temperature.gpu,utilization.gpu','--format=csv,noheader,nounits'],text=True,timeout=5).strip()
    print(time.time(),mode,g,shutil.disk_usage(W).free,sep=',',file=metrics,flush=True)
   except (OSError,subprocess.SubprocessError):pass
   if mode=='final':
    n=len(list(FR.glob('[0-9][0-9][0-9][0-9].png')))
    tt=[json.loads(x) for x in (W/'timing.jsonl').read_text().splitlines() if '"final"' in x]
    mean=statistics.mean([a[-1] for a in tt]) if tt else 0
    info=dict(updated=str(datetime.datetime.now()),completed=n,total=1440,elapsed=round(time.time()-start),mean=round(mean,3),remaining_seconds=round(mean*(1440-n)))
    (A/'progress.json').write_text(json.dumps(info,indent=2))
   try:p.wait(timeout=2 if mode=='bench' else 9)
   except subprocess.TimeoutExpired:pass
  if p.returncode:raise RuntimeError(f'{mode}: {p.returncode}')

def produce(ids):
 import ctypes,msvcrt
 from task07_2_validate import scan,inspect,source,save
 from task07_2_edit import encode
 # Process-scoped execution state expires automatically with this Python process.
 lock=(W/'render.lock').open('a+b')
 lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
 ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
 try:
  source()
  required=ids or list(range(1,21));assert set(required)<=set(range(1,21))
  assert shutil.disk_usage(W).free>14*1024**3
  for attempt in range(4):
   missing=scan(required)
   if not missing:break
   print('Render',required,'remaining',len(missing),flush=True)
   selected=[i for i,l,r,_ in cuts() if any(l<=f<=r for f in missing)]
   try:run('final',*selected)
   except RuntimeError:
    if attempt>=2:raise
    time.sleep(15)
  else:raise RuntimeError('Unrepaired frames')
  source()
  if len(set(required))==20:
   save('progress.json',dict(updated=str(datetime.datetime.now()),completed=1440,total=1440,remaining_seconds=0,phase='encoding'))
   encode();inspect();source()
   samples=[json.loads(x) for x in (W/'timing.jsonl').read_text().splitlines() if '"final"' in x]
   save('progress.json',dict(updated=str(datetime.datetime.now()),completed=1440,total=1440,remaining_seconds=0,phase='decoded',render_seconds=sum(x[-1] for x in samples)))
  print('OK',flush=True)
 finally:
  ctypes.windll.kernel32.SetThreadExecutionState(0x80000000);lock.close()
if __name__=='__main__':
 args=sys.argv[1:]
 if not args or args[0]=='final':produce([int(i) for i in args[1:]])
 else:
  for op in args:run(op)
