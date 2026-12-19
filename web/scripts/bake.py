"""Bake only material channels, no camera renders. All Blender data changes live in this process."""
import bpy, numpy as np, json
from pathlib import Path
assert bpy.app.version[:3]==(5,0,1)
cache=Path('.cache')
src=bpy.data.scenes['DAY']
ground=next(x for x in src.objects if 'sample_count' in x)
s=bpy.data.scenes.new('WEB01_BAKE')
bpy.context.window.scene=s
s.render.engine='CYCLES'
s.cycles.samples=1
s.cycles.use_denoising=False
s.render.bake.margin=4
def bake(name,mat,scale):
 if name=='terrain':
  me=ground.data.copy()
  me.materials.clear()
  xyz=np.empty(len(me.vertices)*3,'f')
  me.vertices.foreach_get('co',xyz)
  xy=xyz.reshape(-1,3)[:,:2]
  lo,hi=xy.min(0),xy.max(0)
  (cache/'uv.json').write_text(json.dumps([lo.tolist(),hi.tolist()]))
  ix=np.empty(len(me.loops),'i')
  me.loops.foreach_get('vertex_index',ix)
  uv=((xy-lo)/(hi-lo))[ix]
  size=(2048,1280)
 else:
  me=bpy.data.meshes.new(name)
  me.from_pydata([(0,0,0),(scale,0,0),(scale,scale,0),(0,scale,0)],[],[(0,1,2,3)])
  uv=np.array([[0,0],[1,0],[1,1],[0,1]],'f')
  size=(256,256)
 while me.uv_layers:me.uv_layers.remove(me.uv_layers[0])
 layer=me.uv_layers.new()
 layer.data.foreach_set('uv',uv.ravel())
 me.update()
 o=bpy.data.objects.new(name,me)
 s.collection.objects.link(o)
 o.select_set(True)
 bpy.context.view_layer.objects.active=o
 m=mat.copy()
 me.materials.append(m)
 nt=m.node_tree
 p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 em=nt.nodes.new('ShaderNodeEmission')
 nt.links.new(p.inputs['Base Color'].links[0].from_socket,em.inputs[0])
 img=nt.nodes.new('ShaderNodeTexImage')
 for mode in (['EMIT'] if name=='terrain' else ['EMIT','NORMAL','ROUGHNESS']):
  nt.links.new((em if mode=='EMIT' else p).outputs[0],out.inputs[0])
  im=bpy.data.images.new(name+mode,*size,alpha=False,is_data=mode!='EMIT')
  img.image=im
  nt.nodes.active=img
  img.select=True
  bpy.ops.object.bake(type=mode)
  im.filepath_raw=str((cache/(name+'_'+mode+'.png')).resolve())
  im.file_format='PNG'
  im.save()
  print('BAKED',name,mode,flush=True)
 bpy.data.objects.remove(o,do_unlink=True)
for name,suffix,scale in [('road','灰色道路',6),('water','波纹反射',6),('grass','细叶草坪',12),('stone','广场石材',3.28),('brick','赭色面砖',1.68),('terrain','绿地与场地',0)]:
 bake(name,next(m for m in bpy.data.materials if m.name.endswith(suffix)),scale)

