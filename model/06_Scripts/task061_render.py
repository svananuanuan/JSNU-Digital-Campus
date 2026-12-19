import bpy,sys,json,math,csv,hashlib,os,tempfile,time
from pathlib import Path as P
from mathutils import Matrix,Vector as V
from math import sin,cos,pi,radians,atan2
from collections import Counter,defaultdict
import numpy as np
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
R=P.cwd();T=P(tempfile.gettempdir())/'QS061';T.mkdir(exist_ok=True)
M=R/'03_Model';A=M/'Refined_Buildings';D=R/'00_Reference'/'TASK06_1_VR';O=R/'08_Renders'/'TASK06_1'
orig=M/'JSNU_Campus_TASK06.blend';output=M/'JSNU_Campus_TASK06_1.blend'
for d in [D,A,O/'Final',O/'VR_Comparison']:d.mkdir(parents=True,exist_ok=True)
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.window.scene=bpy.data.scenes['DAY'];bpy.context.view_layer.update()
    return bpy.context.scene
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def roots(s):return {o.get('landmark_id') or o.get('building_id'):o for o in s.objects if o.get('building_id') or o.get('landmark_id')}
def details(s):
    objs=roots(s);records={}
    children=defaultdict(list)
    for o in s.objects:
        if o.parent:children[o.parent].append(o)
    for k,o in sorted(objs.items()):
        meshes=[a for a in [o]+children[o] if a.type=='MESH' and not a.hide_render]
        records[k]=dict(name=o.name,xyz=list(o.location),angle=o.rotation_euler.z,faces=sum(len(a.data.polygons) for a in meshes),parts={a.name:len(a.data.polygons) for a in meshes},tags={n:str(o[n]) for n in ['zone','note','geometry','position_type','coord_space','name','levels_proxy','TASK04_levels_est','height_m_est','TASK04_top_est','landmark_id','facade','photos','feature'] if n in o})
    return records
def device():
    p=bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):
        try:
            p.compute_device_type=kind;p.refresh_devices()
            avail=[d for d in p.devices if d.type==kind]
            if avail:
                for d in p.devices:d.use=d.type==kind
                return kind,avail[0].name
        except (TypeError,RuntimeError):pass
    return 'CPU','CPU'

s=load(output)
engine,gpu=device()
s.cycles.device='GPU' if engine!='CPU' else 'CPU';s.render.use_persistent_data=True
args=sys.argv[sys.argv.index('--')+1:];idx=[int(x) for x in args if x.isdigit()];test='--preview' in args
s.render.resolution_x=1920;s.render.resolution_y=1080
s.render.resolution_percentage=35 if test else 100
s.cycles.samples=5 if test else 48;s.cycles.adaptive_min_samples=2 if test else 8
assert s.render.engine=='CYCLES'
meta=A/'renders.json';metrics=json.loads(meta.read_text('utf8')) if meta.exists() else {}
for r in csv.DictReader((A/'cameras.csv').open(encoding='utf-8-sig')):
    j=int(r['index'])
    if idx and j not in idx:continue
    s.frame_set(int(r['frame']));assert s.camera.name==r['camera']
    path=T/f'v{j}.png' if test else O/'Final'/('%02d_'%j+r['shot']+'.png')
    s.render.filepath=str(path);t=time.perf_counter()
    bpy.ops.render.render(write_still=True,scene=s.name)
    if not test:
        metrics[str(j)]=dict(file=path.name,time_s=round(time.perf_counter()-t,2),gpu=gpu,device=engine,hash=hashlib.sha256(path.read_bytes()).hexdigest())
        save(meta,metrics)
