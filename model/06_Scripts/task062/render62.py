"""blender -b --factory-startup -P 06_Scripts/task062/render62.py -- [preview|before|final] [shot keys]"""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
args=sys.argv[sys.argv.index('--')+1:];mode=args[0];keys=args[1:]
assert mode in ('preview','site','draft','before','final'),mode
test=mode in ('preview','site','draft');before=mode=='before'
s=load(OLD if before or mode=='site' else O/'Preview/draft.blend' if mode=='draft' else NEW)
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
gpu=next((d.name for d in p.devices if d.use),'CPU')
s.cycles.device='CPU' if gpu=='CPU' else 'GPU';print('DEVICE',gpu,flush=True)
s.render.use_persistent_data=True;s.cycles.samples=5 if test else 9 if before else 32
s.cycles.adaptive_min_samples=2 if test else 4 if before else 8;s.cycles.use_denoising=True
assert s.render.engine=='CYCLES'
if mode=='site':
    import site62
    site62.apply(s)
    shots=[dict(key=r['ref'],camera=r['camera'],frame=int(r['frame'])) for r in rows(M/'Refined_Buildings/cameras.csv')]
else:shots=data(A/'shots.json')
folder=O/('Preview' if test else 'Comparison/Before' if before else 'Final');folder.mkdir(parents=True,exist_ok=True)
meta=A/(mode+'.json');log=data(meta) if meta.exists() else {}
for r in shots:
    k=r['key']
    if keys and k not in keys:continue
    if before:
        c=cam(s,s.collection,'before '+k,r)
        s.timeline_markers.new('compare'+k,frame=r['frame']).camera=c
        s.frame_set(r['frame'])
    else:s.frame_set(r['frame']);c=bpy.data.objects[r['camera']]
    s.camera=c
    x,y=r.get('size',(1920,1080));c.data.sensor_fit='HORIZONTAL' if y>x else 'AUTO';s.render.resolution_x=x;s.render.resolution_y=y
    s.render.resolution_percentage=38 if test else 62 if before else 100
    path=folder/(k+'.png')
    s.render.filepath=str(path);s.render.image_settings.file_format='PNG'
    t=time.perf_counter();bpy.ops.render.render(write_still=True,scene=s.name)
    assert s.camera==c,(s.camera.name,c.name)
    log[k]=dict(file=path.name,time_s=round(time.perf_counter()-t,2),gpu=gpu,hash=sha(path),camera=list(c.location),lens=c.data.lens)
    if mode!='site':save(meta,log)
    print('DONE',k,log[k]['time_s'],flush=True)

