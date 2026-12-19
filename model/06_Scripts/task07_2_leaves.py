"""Optical correction for the opening. Assign UV coordinates to existing leaf quads only."""
import sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from task07_2_build import *
D=bpy.data
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False);gpu()
bpy.context.preferences.filepaths.save_version=0
s=D.scenes['DAY'];bpy.context.window.scene=s;s.frame_set(32)
cam=s.camera
assert cam.name.startswith('CAM_072_01')
# Retain shared mesh topology, vary only shaders and optical focus.
meshes=set(o.data for o in s.objects if o.get('tree') and o.type=='MESH' and (V((-72,-50,0))-o.location).length<9 and o.data.get('QS06_sprays'))
def mathnode(op,a,b):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for j,v in enumerate([a,b]):
  if isinstance(v,(float,int)):n.inputs[j].default_value=v
  else:nt.links.new(v,n.inputs[j])
 return n.outputs[0]
def keyed(slot,peak):
 for f,z in ((1,peak),(62,peak),(63,0),(1440,0)):
  slot.default_value=z;slot.keyframe_insert('default_value',frame=f)
mats=set()
for me in meshes:
 count=me['QS06_sprays']
 att=me.attributes.new('QS72_uv','FLOAT_VECTOR','CORNER')
 vals=np.zeros((len(me.loops),3),dtype='f')
 vals[-4*count:]=np.tile([[-1,0,1],[0,-1,1],[1,0,1],[0,1,1]],(count,1))
 att.data.foreach_set('vector',vals.ravel())
 for m in me.materials:
  if m is not None and ('叶' in m.name or '冠' in m.name):mats.add(m)
print('meshes',len(meshes),'mats',[m.name for m in mats],flush=True)
for m in mats:
 nt=m.node_tree;link=nt.links.new
 attr=nt.nodes.new('ShaderNodeAttribute');attr.attribute_name='QS72_uv'
 sep=nt.nodes.new('ShaderNodeSeparateXYZ');link(attr.outputs['Vector'],sep.inputs[0])
 x,y,z=sep.outputs
 a=mathnode('ABSOLUTE',x,0);b=mathnode('ABSOLUTE',y,0)
 contour=mathnode('ADD',mathnode('POWER',a,1.52),mathnode('MULTIPLY',b,1.7))
 outside=mathnode('GREATER_THAN',contour,.98)
 strength=nt.nodes.new('ShaderNodeValue');keyed(strength.outputs[0],1.)
 mask=mathnode('MULTIPLY',outside,strength.outputs[0])
 out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
 mix=nt.nodes.new('ShaderNodeMixShader');link(mask,mix.inputs[0]);link(out.inputs[0].links[0].from_socket,mix.inputs[1])
 link(nt.nodes.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2]);link(mix.outputs[0],out.inputs[0])
 for n in nt.nodes:
  if n.type=='MIX_SHADER' and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.type=='BSDF_TRANSLUCENT':
   for f,v in [(1,.49),(62,.49),(63,.27)]:n.inputs[0].default_value=v;n.inputs[0].keyframe_insert('default_value',frame=f)
# Small solar aureole matched to the camera vector. No light on other shots.
nt=s.world.node_tree;link=nt.links.new
d=nt.nodes.new('ShaderNodeVectorMath');d.operation='DOT_PRODUCT'
v=nt.nodes.new('ShaderNodeTexCoord');link(v.outputs['Generated'],d.inputs[0])
az=radians(50.5);el=radians(17.2);d.inputs[1].default_value=(cos(az)*cos(el),sin(az)*cos(el),sin(el))
dot=mathnode('ABSOLUTE',d.outputs['Value'],0)
r=mathnode('POWER',dot,1800);disc=mathnode('GREATER_THAN',dot,.999968)
factor=mathnode('ADD',mathnode('MULTIPLY',disc,125),mathnode('MULTIPLY',r,15))
strength=nt.nodes.new('ShaderNodeValue');keyed(strength.outputs[0],1.)
factor=mathnode('MULTIPLY',factor,strength.outputs[0])
bg=next(n for n in nt.nodes if n.type=='BACKGROUND');glow=nt.nodes.new('ShaderNodeMixRGB');glow.blend_type='ADD'
radiance=nt.nodes.new('ShaderNodeVectorMath');radiance.operation='SCALE';radiance.inputs[0].default_value=(1,.55,.18);link(factor,radiance.inputs[3]);link(radiance.outputs[0],glow.inputs[2]);glow.inputs[0].default_value=1;link(bg.inputs[0].links[0].from_socket,glow.inputs[1]);glow.inputs[2].default_value=(1,.63,.28,1)
link(glow.outputs[0],bg.inputs[0])
cam.data.dof.focus_object=None;cam.data.dof.aperture_fstop=1.12
for f,v in [(1,5.95),(35,7.2),(62,6.7)]:
 cam.data.dof.focus_distance=v;cam.data.dof.keyframe_insert('focus_distance',frame=f)
s.frame_set(30)
if 'save' in sys.argv:
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
else:
 s.cycles.samples=16;s.cycles.adaptive_min_samples=8;s.render.resolution_percentage=50
 for f in (1,32,62):s.frame_set(f);snap(s,W/f'open{f}.png')


