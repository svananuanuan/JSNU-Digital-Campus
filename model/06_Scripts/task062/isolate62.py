"""Individual same-scale asset plates, independent of the camera-matched campus images."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
C=O/'Comparison'/'Isolated';C.mkdir(exist_ok=True)
ed=data(A/'edits.json');keys=sorted(ed)
if '--' in sys.argv:keys=sys.argv[sys.argv.index('--')+1:]
def pieces(o):
    return [m for m in [o]+list(o.children_recursive) if m.type=='MESH' and not m.hide_render]
def coord(k):
    d=ed[k];u=(V(d['eye'])-V(d['target'])).xy.normalized()
    if k.startswith('H') and int(k[1:]) in (*range(1,14),*range(37,43)):u=V((.42,-1)).normalized()
    if k in ('T37','T38','T39'):u=V((.91,-.44)).normalized()
    if k in ('T31','H35','H36'):yaw=0
    else:yaw=.24 if abs(u.x)<.27 or abs(u.y)<.27 else 0
    q=Matrix.Rotation(yaw,2)@u
    return V((*q,.44)).to_track_quat('Z','Y')
def bounds(key,objects):
    q=coord(key);vs=[]
    for m in objects:
        a=np.empty(len(m.data.vertices)*3,dtype='f');m.data.vertices.foreach_get('co',a)
        tr=np.array(q.inverted().to_matrix().to_4x4()@m.matrix_world)
        pts=a.reshape(-1,3)@tr[:3,:3].T+tr[:3,3];vs.extend([pts.min(0),pts.max(0)])
    lo,hi=np.min(vs,axis=0),np.max(vs,axis=0)
    t=q@V((lo+hi)/2);w,h,d=hi-lo
    return t,1.13*max(w,1.5*h)
dims={}
for path in (OLD,NEW):
    scene=load(path);rr=roots(scene)
    for k in keys:
        t,w=bounds(k,pieces(rr[k]));dims[k]=max(dims.get(k,0),w)
for path,tag in ((NEW,'62'),(OLD,'61')):
    if path==OLD:scene=load(OLD)
    rr=roots(scene)
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    s=bpy.data.scenes.new('Asset inspection');s.world=scene.world
    s.view_settings.view_transform=scene.view_settings.view_transform;s.view_settings.look=scene.view_settings.look
    s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=5;s.cycles.max_bounces=3;s.cycles.use_denoising=True
    s.render.resolution_x=720;s.render.resolution_y=480;s.render.resolution_percentage=100;s.render.use_persistent_data=True
    s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    for o in scene.objects:
        if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render:s.collection.objects.link(o)
    ca=bpy.data.cameras.new('asset QA');ca.type='ORTHO';ca.clip_end=3000
    cam=make(s.collection,'asset QA',ca);s.camera=cam
    for k in keys:
        out=C/(k+'_'+tag+'.png')
        mm=pieces(rr[k]);t,w=bounds(k,mm);q=coord(k)
        cam.rotation_euler=q.to_euler();cam.location=t+q@V((0,0,500));ca.ortho_scale=dims[k]
        for m in mm:s.collection.objects.link(m)
        s.render.filepath=str(out)
        bpy.ops.render.render(write_still=True,scene=s.name)
        for m in mm:s.collection.objects.unlink(m)
        print('QA',tag,k,flush=True)
meta=data(A/'orthographic.json') if (A/'orthographic.json').exists() else {}
meta.update({k:dict(scale=dims[k],rotation=list(coord(k))) for k in keys})
save(A/'orthographic.json',meta)
