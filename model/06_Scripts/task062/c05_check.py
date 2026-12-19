from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
s=load(NEW);r=roots(s)['C05'];xf=mtx(*r.location,78);iv=xf.inverted()
g=BVHTree.FromObject(next(o for o in s.objects if 'sample_count' in o),bpy.context.evaluated_depsgraph_get())
print('C05',r.matrix_world,[(o.name,len(o.data.vertices)) for o in [r]+list(r.children)])
for o in s.objects:
    if 'road_id' in o:
        pts=[iv@o.matrix_world@V(a.co[:3]) for a in o.data.splines[0].points]
        if any(abs(t.x)<72 and abs(t.y)<68 for t in pts):print(o.name,o.get('width_est_m'),[tuple(round(a,2) for a in t.xy) for t in pts if abs(t.x)<80 and abs(t.y)<75][:12])
    if o.get('tree'):
        t=iv@o.location
        if abs(t.x)<18 and -33<t.y<-12:print('tree',o.name,tuple(round(a,2) for a in t))
roads=[(o.name,BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get()),o.matrix_world.inverted()) for o in s.objects if o.get('role')=='road']
for x in [-30,-12,-6,0,6,12,30]:
    def hit(x,y):
        p=xf@V((x,y,120))
        return next((n for n,b,i in roads if b.ray_cast(i@p,(0,0,-1))[0] is not None),None)
    print('X',x,[(y,round(g.ray_cast(xf@V((x,y,120)),(0,0,-1))[0].z-r.location.z,2)) for y in [-12,-16,-19,-21,-23,-25,-27,-30]])
    print('ROAD',[(y,n) for y in range(-10,-41,-1) if (n:=hit(x,y))][:14])
print('frame',s.frame_current)
for k in data(A/'shots.json'):
    mat=bpy.data.objects[k['camera']].matrix_world.inverted()
    t=mat@r.location; a,b=k['size']; u=-t.z*tan(radians(k['hfov']/2))
    if t.z<0 and abs(t.x)<u+55 and abs(t.y)<u*b/a+55:print('possible',k['key'],round(-t.z))
