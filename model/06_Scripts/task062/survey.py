import bpy, csv,json
from mathutils.bvhtree import BVHTree
from pathlib import Path as P
import numpy as np
s=bpy.data.scenes['DAY'];bpy.context.window.scene=s
g=next(o for o in s.objects if 'sample_count' in o)
ground=BVHTree.FromObject(g,bpy.context.evaluated_depsgraph_get())
def sample(x,y):return round(ground.ray_cast((x,y,230),(0,0,-1))[0].z,2)
print('terrain',g.name,g.location)
for y in range(-335,-511,-15):
    print(y, [sample(x,y) for x in range(-810,-610,15)])
for y in range(210,341,20):
    print(y,[sample(x,y) for x in range(-230,80,20)])
print([(m.name) for m in bpy.data.materials if '玻璃' in m.name or '抹灰' in m.name or '铝' in m.name])
for a in s.objects:
    if a.get('building_id') in ('T12','T17','T08','T13','C01','H19','H20','T15','H26','H22','T16','H23'):
        print(a.name,list(a.location),a.scale,a.rotation_euler.z,[(o.name,len(o.data.vertices)) for o in a.children if o.type=='MESH'][:2],sample(*a.location.xy),a.users_collection[0].name)
print('scenes',list(bpy.data.scenes.keys()))
print('tree',[(a.name,a.location[:]) for a in s.objects if a.get('tree') and -780<a.location.x<-670 and -477<a.location.y<-350][:12])
print('camera',s.camera.name,s.cycles.samples,s.world.name, s.view_settings.view_transform)
print([o.name for o in s.objects if '广场' in o.name][:25])
