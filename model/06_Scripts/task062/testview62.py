from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
s=load(NEW)
a=mtx(-934.6,-267.3,0,45)
b=mtx(*roots(s)['T14'].location,-12)
for x in range(-1400,-700,100):
    print(x,[round(t.z,1) if (t:=g[0]) else None for g in [BVHTree.FromObject(next(o for o in s.objects if 'sample_count' in o),bpy.context.evaluated_depsgraph_get()).ray_cast((x,y,250),(0,0,-1)) for y in range(-300,301,100)]])
p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU';s.render.use_persistent_data=True;s.cycles.samples=4;s.cycles.use_denoising=True
for k,xf,e,t,f in [('T14',b,(17.5,-20,1.7),(9,-7,7),68),('T14',b,(16,-19,1.8),(9,-6,7),67),('T14',b,(14,-19,1.7),(8.8,-8,7),70),('T14',b,(19,-20,1.7),(8,-7,7),72)]:
    i=globals().get('count',0);count=i+1
    r=next(r for r in data(A/'shots.json') if r['key']==k)
    c=bpy.data.objects[r['camera']];s.frame_set(r['frame'])
    c.location=xf@V(e);c.rotation_euler=(xf@V(t)-c.location).to_track_quat('-Z','Y').to_euler();c.data.lens=18/tan(radians(f/2))
    s.render.resolution_x,s.render.resolution_y=r['size'];s.render.resolution_percentage=28
    s.render.filepath=str(O/'Preview'/('alt'+str(i)+'.png'))
    bpy.ops.render.render(write_still=True,scene=s.name)
