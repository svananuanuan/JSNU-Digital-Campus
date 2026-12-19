"""Blender 5.0.1, read-only extraction of DAY, one buffer per unique evaluated mesh."""
import bpy,numpy as np, json, hashlib, collections, ctypes
from pathlib import Path
from collections import Counter
assert bpy.app.version[:3]==(5,0,1)
cache=Path('.cache')
def dump(path,obj):
 Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
def mem():
 v=(ctypes.c_size_t*12)()
 ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(v),ctypes.sizeof(v))
 return round(v[2]/1048576,1)
s=bpy.data.scenes['DAY']
bpy.context.window.scene=s
dg=bpy.context.evaluated_depsgraph_get()
roots={o.get('landmark_id') or o.get('building_id'):o for o in s.objects if o.get('landmark_id') or o.get('building_id')}
assert len(roots)==102
def prop(v):
 if hasattr(v,'to_list'):return v.to_list()
 if hasattr(v,'to_dict'):return v.to_dict()
 return v
info={i:dict(name=o.name,xyz=list(o.matrix_world.translation),props={k:prop(v) for k,v in o.items() if k!='_RNA_UI'}) for i,o in roots.items()}
dump('reports/roots.json',info)
mats={}
for m in bpy.data.materials:
 bs=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.node_tree else None
 if not bs:continue
 def inp(k):
  x=bs.inputs[k]
  if x.is_linked:return None
  y=x.default_value
  return y if isinstance(y,float) else list(y)
 mats[m.name]=dict(color=inp('Base Color') or list(m.diffuse_color),family=m.get('Q6_family',''),rough=inp('Roughness'),metal=inp('Metallic'),alpha=inp('Alpha'),transmit=inp('Transmission Weight'),emission=inp('Emission Color'),strength=inp('Emission Strength'),nodes=len(m.node_tree.nodes))
dump('reports/materials.json',mats)
coll={}
def collect(c,hide=False):
 hide=hide or c.hide_render
 coll[c.name]=hide
 for cc in c.children:collect(cc,hide)
collect(s.collection)
def arr(seq,k,n=1,t='i'):
 a=np.empty(len(seq)*n,dtype=t)
 seq.foreach_get(k,a)
 return a.reshape(-1,n) if n!=1 else a
rows=[];meshes=[];lookup={};excluded=Counter()
for o in s.objects:
 if o.type not in ('MESH','CURVE','FONT'):continue
 group=o.users_collection[0].name
 if o.hide_render or all(coll.get(c.name,True) for c in o.users_collection) or group in ('00_REFERENCE','02_SITE_BOUNDARY') or ('原候选' in group) or o.name.startswith(('展示切面','衬底')):
  excluded[group]+=1;continue
 p=o;bid=None
 while p:
  bid=p.get('landmark_id') or p.get('building_id')
  if bid:break
  p=p.parent
 plant=o.data.name.startswith(('QS05 · ','SM_G')) and ('枝杈' in o.data.name or group.startswith(('QS05 · F','04 | 树','05 | 组团','TASK06.2'))) or '分层常绿冠' in o.data.name
 ev=o.evaluated_get(dg)
 key=o if o.modifiers else o.data
 if key not in lookup:
  me=ev.to_mesh()
  if not me or not len(me.polygons):
   excluded[group]+=1;ev.to_mesh_clear();continue
  tri=me.loop_triangles
  f=arr(tri,'polygon_index')
  data=dict(v=arr(me.vertices,'co',3,'f'),t=arr(tri,'vertices',3),m=arr(me.polygons,'material_index')[f],smooth=arr(me.polygons,'use_smooth',1,'?')[f],n=arr(me.vertices,'normal',3,'f'))
  for a in ['Q6_core','Q6_room','M06_canopy']:
   attr=me.attributes.get(a)
   if attr:
    x=arr(attr.data,'value',1,'f')
    data[a]=x[f] if attr.domain=='FACE' else x
  idx=len(meshes)
  np.savez(cache/f'{idx}.npz',**data)
  lookup[key]=idx
  meshes.append(dict(name=o.data.name,materials=[m.name if m else None for m in me.materials],faces=len(me.polygons),tris=len(tri),vertices=len(me.vertices),attrs=list(data)[5:]))
  if any(mod.type=='BEVEL' for mod in o.modifiers):
   base=o.data
   bt=base.loop_triangles
   bf=arr(bt,'polygon_index')
   raw=dict(v=arr(base.vertices,'co',3,'f'),t=arr(bt,'vertices',3),m=arr(base.polygons,'material_index')[bf],smooth=arr(base.polygons,'use_smooth',1,'?')[bf],n=arr(base.vertices,'normal',3,'f'))
   if 'Q6_room' in base.attributes:raw['Q6_room']=arr(base.attributes['Q6_room'].data,'value',1,'f')[bf]
   np.savez(cache/f'{idx}_base.npz',**raw)
   meshes[-1]['baseTris']=len(bt)
  ev.to_mesh_clear()
 rows.append(dict(name=o.name,mesh=lookup[key],group=group,id=bid,plant=plant,zone=o.get('zone_id'),matrix=[list(x) for x in ev.matrix_world]))
dump(cache/'scene.json',dict(objects=rows,meshes=meshes))
audit=dict(blender=bpy.app.version_string,sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),units=s.unit_settings.scale_length,scene=s.name,objects=dict(Counter(o.type for o in s.objects)),allMeshes=len(bpy.data.meshes),materials=len(bpy.data.materials),images=[i.name for i in bpy.data.images],excluded=excluded,visible=len(rows),unique=len(meshes),plants=sum(r['plant'] for r in rows),uniqueFaces=sum(m['faces'] for m in meshes),uniqueTris=sum(m['tris'] for m in meshes),expandedFaces=sum(meshes[r['mesh']]['faces'] for r in rows),expandedTris=sum(meshes[r['mesh']]['tris'] for r in rows),peakWorkingSetMiB=mem(),stats=s.statistics(bpy.context.view_layer))
dump('reports/source.json',audit)
print(audit)


