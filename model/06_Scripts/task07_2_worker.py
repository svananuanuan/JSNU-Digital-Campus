import sys,os,time,bpy,shutil,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from task07_2_build import *
args=sys.argv[sys.argv.index('--')+1:];mode=args[0]
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False);gpu()
D=bpy.data
assert sum(len(D.scenes[x].timeline_markers) for x in ('DAY','SUNSET','NIGHT'))==20
missing=[im.filepath for im in D.images if im.source=='FILE' and not im.packed_file and im.users and not Path(bpy.path.abspath(im.filepath)).is_file()]
print('MISSING',missing,flush=True)
assert not missing
def shot(i,f,path,spp=0):
 s=D.scenes[sceneid(i)]
 if bpy.context.window.scene!=s:bpy.context.window.scene=s
 if spp:s.cycles.samples=spp
 else:low(s)
 s.frame_set(f);bpy.context.view_layer.update()
 assert s.camera.name.startswith(f'CAM_072_{i:02}'),(f,s.camera.name)
 assert shutil.disk_usage(W).free>5*1024**3
 tmp=path.with_suffix('.part.png')
 t=time.time();snap(s,tmp);os.replace(tmp,path)
 with open(W/'timing.jsonl','a',encoding='utf8') as z:z.write(json.dumps([time.time(),mode,i,f,spp,round(time.time()-t,3)])+'\n')
def audit():
 log=[]
 for i,l,r,row in cuts():
  s=D.scenes[sceneid(i)];bpy.context.window.scene=s;s.frame_set((l+r)//2)
  dg=bpy.context.evaluated_depsgraph_get()
  for f in range(l,r+1):
   mm,p,q=pose(i,(f-l)/(r-l))
   if f>l:
    d=p-last;hit,loc,_,_,ob,_=s.ray_cast(dg,last,d.normalized(),distance=d.length+.04)
    if hit:log.append([i,f,ob.name])
   last=p
 print('intersections',log[:10],flush=True);(W/'audit.json').write_text(json.dumps(log))
if mode=='keys':audit()
if mode=='opening':
 s=D.scenes['DAY'];bpy.context.window.scene=s;s.frame_set(1);s.frame_start=1;s.frame_end=62;s.render.filepath=str(W/'opening')+'/';s.render.use_overwrite=False
 assert not s.camera.data.dof.focus_object
 bpy.ops.render.render(animation=True,scene=s.name)
for i,l,r,row in cuts():
 if len(args)>1 and str(i) not in args[1:]:continue
 mid=(l+r)//2
 if mode=='keys':
  for k,f in enumerate((mid,l,r)):shot(i,f,W/f'k{i:02}{k}.png')
 if mode=='bench' and i in (2,4,12,13,17,20):
  for sp in (32,64):shot(i,mid,W/f'b{i:02}_{sp}.png',sp)

 if mode in ('motion','series','final'):
  if mode=='series' and i!=12:continue
  s=D.scenes[sceneid(i)]
  if bpy.context.window.scene!=s:bpy.context.window.scene=s
  s.cycles.denoising_use_gpu=True
  if mode=='motion':low(s);s.frame_step=4
  else:s.cycles.samples=64
  if mode=='series':l=mid-12;r=mid+11
  s.frame_start=l;s.frame_end=r
  prefix={'motion':W/'m','series':W/'t','final':A/'Frames'}[mode]
  s.render.filepath=str(prefix)+('/' if mode=='final' else '')
  s.render.use_overwrite=False;s.render.use_placeholder=False
  if mode=='final' and all((prefix/f'{f:04}.png').exists() for f in range(l,r+1)):continue
  timer=[time.time()]
  def written(scene,*rest):
   now=time.time()
   with open(W/'timing.jsonl','a',encoding='utf8') as z:z.write(json.dumps([now,mode,i,scene.frame_current,scene.cycles.samples,round(now-timer[0],3)])+'\n')
   timer[0]=now
   if shutil.disk_usage(W).free<5*1024**3:os._exit(9)
  bpy.app.handlers.render_write.append(written)
  try:
   s.frame_set(l);assert s.camera.name.startswith(f'CAM_072_{i:02}')
   bpy.ops.render.render(animation=True,scene=s.name)
  finally:bpy.app.handlers.render_write.remove(written)
print('COMPLETE',mode,flush=True)

