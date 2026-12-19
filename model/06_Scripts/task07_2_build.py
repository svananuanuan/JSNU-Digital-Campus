from pathlib import Path
import bpy,sys,math,os,json,time
from mathutils import Vector as V
from math import radians,cos,sin,pi
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'06_Scripts'))
from task07_2_shots import *
A=R/'09_Animations/TASK07_2';W=A/'work'
base=R/'03_Model/JSNU_Campus_TASK06_2.blend';dest=base.with_name('JSNU_Campus_TASK07_2.blend')
def gpu():
 p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX'
 p.refresh_devices()
 for d in p.devices:d.use=d.type=='OPTIX'
 print('OPTIX',[d.name for d in p.devices if d.use],flush=True)
 assert any(d.use for d in p.devices)
def setup(s):
 r=s.render;r.engine='CYCLES';r.resolution_x=1920;r.resolution_y=1080;r.resolution_percentage=100
 r.use_persistent_data=True;r.use_motion_blur=True;r.motion_blur_shutter=.31;r.fps=24;r.fps_base=1
 r.use_border=False;r.use_sequencer=False;r.use_compositing=False;r.filepath='//../09_Animations/TASK07_2/Frames/'
 r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=12
 c=s.cycles;c.device='GPU';c.samples=64;c.use_adaptive_sampling=True;c.adaptive_min_samples=16;c.adaptive_threshold=.03
 c.max_bounces=6;c.diffuse_bounces=3;c.glossy_bounces=3;c.transmission_bounces=6;c.transparent_max_bounces=12
 c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL'
 c.use_animated_seed=False;c.seed=72
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
 s.frame_start=1;s.frame_end=1440;s.frame_step=1;s.timeline_markers.clear()
def obj(name,data):
 o=D.objects.new(name,data);col.objects.link(o);return o
def configure(i,row,s):
 az,el,power,gain,exp=row[-1];h=radians(el);th=radians(az);sun=V((cos(th)*cos(h),sin(th)*cos(h),sin(h)))
 key=next(o for o in s.objects if '方向光' in o.name and o.type=='LIGHT')
 key.rotation_euler=(-sun).to_track_quat('-Z','Y').to_euler()
 key.data.energy=power;key.data.angle=.032 if i<=16 else .046
 key.data.color=(1,.68,.36) if i<=4 else (1,.88,.73) if i<=12 else (1,.76,.5) if i<=16 else (1,.45,.16) if i<=18 else (.42,.61,1)
 for o in s.objects:
  if o.type=='LIGHT' and o.data.type=='SUN' and o!=key:o.hide_render=True
 for n in s.world.node_tree.nodes:
  if n.type=='TEX_SKY':n.sun_elevation=h;n.sun_rotation=th-pi/2
  if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT':n.inputs[1].default_value=sun
  if n.type=='BACKGROUND':n.inputs[1].default_value=gain
 s.view_settings.exposure=exp
def low(s):
 s.render.resolution_percentage=20;s.render.use_motion_blur=False
 s.cycles.samples=3;s.cycles.max_bounces=2;s.cycles.use_adaptive_sampling=False
def snap(s,path):
 s.render.filepath=str(path);t=time.time();bpy.ops.render.render(write_still=True,scene=s.name);print('DONE',path.name,round(time.time()-t,2),flush=True)
def main():
 global D,col
 assert bpy.app.version[:3]==(5,0,1)
 bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False)
 D=bpy.data;gpu();bpy.context.preferences.filepaths.save_version=0
 col=D.collections.new('COL_Cameras 072')
 for name in ['DAY','SUNSET','NIGHT']:
  s=D.scenes[name];s.collection.children.link(col);setup(s)
 for o in D.scenes['DAY'].objects:
  if '玉泉河 · 水面' in o.name or 'T23 | 03' in o.name or '弧幕墙和红砖' in o.name:
   print(o.name,list(o.matrix_world@sum((V(a) for a in o.bound_box),V())/8),flush=True)
 if 'test' in sys.argv:
  cam=obj('test',D.cameras.new('test'));cam.data.clip_end=4000
  for i,start,end,row in cuts():
   if '--' in sys.argv and sys.argv[-1]!='test' and str(i) not in sys.argv[sys.argv.index('test')+1:]:continue
   s=D.scenes['DAY' if i<=16 else 'SUNSET' if i<19 else 'NIGHT'];bpy.context.window.scene=s
   s.camera=cam;configure(i,row,s);low(s)
   for j,(mm,p,q) in enumerate(row[3:5]):
    cam.data.lens=mm;cam.location=p;cam.rotation_euler=(V(q)-V(p)).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update();snap(s,W/f'v{i:02}{j}.png')
  return
 produce()


def produce():
 for name in ('DAY','SUNSET','NIGHT'):
  s=D.scenes[name];s.frame_start,s.frame_end={'DAY':(1,1152),'SUNSET':(1153,1303),'NIGHT':(1304,1440)}[name]
 for i,start,end,row in cuts():
  s=D.scenes[sceneid(i)];bpy.context.window.scene=s
  label=f'{i:02} '+row[1]
  cam=obj('CAM_072_'+label,D.cameras.new(label));tar=obj('EMPTY_CamTarget_'+label,None);tar.empty_display_size=.25
  c=cam.constraints.new('TRACK_TO');c.target=tar;c.track_axis='TRACK_NEGATIVE_Z';c.up_axis='UP_Y'
  cam.data.sensor_width=36;cam.data.clip_end=5000;cam.data.clip_start=.07
  for k in range(13):
   mm,p,q=pose(i,k/12);cam.data.lens=mm;cam.location=p;tar.location=q
   for o in (cam,tar):o.keyframe_insert('location',frame=start+k*(end-start)/12)
  if i in (1,2,3,5,6,7,10,13,17,19):
   dof=cam.data.dof;dof.use_dof=True;dof.focus_object=tar;dof.aperture_fstop={1:2.2,2:2.8,3:2.4,5:4,6:3.2,17:6}.get(i,4)
   dof.aperture_blades=9
  s.timeline_markers.new(label,frame=start).camera=cam
  if start==s.frame_start:s.camera=cam
  configure(i,row,s)
  key=next(o for o in s.objects if '方向光' in o.name and o.type=='LIGHT')
  for f in (start,end):
   key.keyframe_insert('rotation_euler',frame=f)
   for field in ('energy','angle','color'):key.data.keyframe_insert(field,frame=f)
   for n in s.world.node_tree.nodes:
    if n.type=='TEX_SKY':
     for field in ('sun_elevation','sun_rotation'):n.keyframe_insert(field,frame=f)
    if n.type=='VECT_MATH' and n.operation=='DOT_PRODUCT' or n.type=='BACKGROUND':n.inputs[1].keyframe_insert('default_value',frame=f)
   s.view_settings.keyframe_insert('exposure',frame=f)
 for o in D.scenes['NIGHT'].objects:
  if o.type=='LIGHT' and o.data.type=='POINT':
   power=o.data.energy
   for f,v in [(1304,.1),(1357,1)]:o.data.energy=v*power;o.data.keyframe_insert('energy',frame=f)
 for m in D.materials:
  nt=m.node_tree
  if not nt:continue
  for n in list(nt.nodes):
   if n.type=='BSDF_PRINCIPLED' and ('玻璃' in m.name or '幕墙' in m.name):
    n.inputs['Coat Weight'].default_value=.58;n.inputs['Coat Roughness'].default_value=.087
   if n.type=='ATTRIBUTE' and n.attribute_name=='QS6_night':
    v=nt.nodes.new('ShaderNodeValue');v.label='入夜';v.location=n.location+V((0,-160))
    for ln in list(n.outputs['Fac'].links):nt.links.new(v.outputs[0],ln.to_socket)
    for f,z in [(1,0),(1152,0),(1303,.13),(1304,.18),(1358,1),(1440,1)]:
     v.outputs[0].default_value=z;v.outputs[0].keyframe_insert('default_value',frame=f)
   if '波纹' in m.name and n.type=='TEX_NOISE' and n.inputs['Scale'].default_value>1:
    slot=n.inputs[0]
    if slot.is_linked:
     u=nt.nodes.new('ShaderNodeVectorMath');u.operation='ADD';u.location=n.location-V((200,0))
     nt.links.new(slot.links[0].from_socket,u.inputs[0]);nt.links.new(u.outputs[0],slot)
     for f in (1080,1450):
      t=(f-1080)/24;u.inputs[1].default_value=(.043*t,(.14 if n.inputs['Scale'].default_value>2 else -.12)*t,0);u.inputs[1].keyframe_insert('default_value',frame=f)
 centres=[pose(i,.5)[1] for i in range(1,21)]
 wind={}
 for o in D.scenes['DAY'].objects:
  if o.parent or o.animation_data or not (o.get('tree') or o.get('kind') in ('草丛','花丛','灌木','红叶灌木')):continue
  if min((p-o.location).length_squared for p in centres)>62**2:continue
  x,y,z=o.location;k=int(x*.45+y*.31)%19+(0 if o.get('tree') else 19)
  if k in wind:
   a=o.animation_data_create();a.action=wind[k];a.action_slot=a.action.slots[0];continue
  for f in range(-12,1465,9):
   phi=2*pi*f/(72+k%13*4)+k*.82;w=(.005 if k<19 else .025)*(1+.22*sin(k))
   o.delta_rotation_euler=(w*sin(phi),w*(sin(.73*phi+.6)+.25*sin(2.21*phi)),.55*w*cos(1.2*phi))
   o.keyframe_insert('delta_rotation_euler',frame=f)
  wind[k]=o.animation_data.action
 for scr in D.screens:
  for area in scr.areas:
   if area.type=='VIEW_3D':
    sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=5000;sp.region_3d.view_perspective='CAMERA';sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
 for name in ('NIGHT','SUNSET','DAY'):
  s=D.scenes[name];bpy.context.window.scene=s;s.frame_set(s.frame_start+30)
 bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
 print('saved',len(wind),flush=True)
if __name__=='__main__':main()
