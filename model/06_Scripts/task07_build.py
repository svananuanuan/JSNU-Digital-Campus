"""Blender 5.0.1 -b --factory-startup -P 06_Scripts/task07_build.py"""
from pathlib import Path
import os, bpy, math, json, sys
from mathutils import Vector as V
from math import sin, cos, pi, radians
R=Path(__file__).resolve().parents[1]
W=R/'09_Animations/TASK07/_work'
W.mkdir(exist_ok=True,parents=True)
src=R/'03_Model/JSNU_Campus_TASK06_2.blend'
dest=src.with_name('JSNU_Campus_TASK07.blend')
def edit():
    assets=W.parent/'Assets'
    if not all((assets/k).is_file() for k in ('score.wav','intro.png','outro.png')):
        raise FileNotFoundError('Run python 06_Scripts/task07_render.py assets first')
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    D=bpy.data
    assert not D.scenes.get('TASK07 | 光影泉山')
    m=D.scenes.new('TASK07 | 光影泉山')
    m.frame_start=1;m.frame_end=1440
    r=m.render;r.engine='BLENDER_EEVEE';r.use_sequencer=True
    r.resolution_x=1920;r.resolution_y=1080;r.resolution_percentage=100;r.fps=24;r.fps_base=1
    r.filepath='//../09_Animations/TASK07/_work/edit/preview_'
    m.view_settings.view_transform='Standard'
    m.eevee.taa_render_samples=8
    seq=m.sequence_editor_create().strips
    for key in ('DAY','SUNSET','NIGHT'):
        s=D.scenes[key]
        st=seq.new_scene(key,s,1,s.frame_start);st.scene_input='CAMERA'
        assert st.frame_final_end==s.frame_end+1
        for mark in s.timeline_markers:m.timeline_markers.new(mark.name,frame=mark.frame)
    def fade(strip,k):
        for frame,value in k:
            strip.blend_alpha=value;strip.keyframe_insert('blend_alpha',frame=frame)
    for name,k in [('intro',[(1,0),(9,0),(33,1),(90,1),(113,0)]),('outro',[(1321,0),(1337,0),(1361,1),(1440,1)])]:
        st=seq.new_image(name,str(assets/(name+'.png')),2,k[0][0]);st.frame_final_duration=120
        st.directory=bpy.path.relpath(str(assets)+os.sep)
        st.blend_type='ALPHA_OVER';fade(st,k)
    a=seq.new_sound('泉水回声',str(assets/'score.wav'),3,1)
    a.sound.filepath=bpy.path.relpath(str(assets/'score.wav'));a.volume=10**(-5/20)
    for label,start,length,k in [('淡入',1,17,[(1,1),(16,0)]),('淡出',1414,27,[(1414,0),(1440,1)])]:
        b=seq.new_effect(label,'COLOR',4,start,length=length);b.color=(0,0,0);b.blend_type='ALPHA_OVER';fade(b,k)
    m['剪辑说明']='1–1440 帧总时间线。场景条引用实时三维摄影机，正式成片由 task07_render.py 合成。'
    m.frame_set(61)
    bpy.context.window.scene=D.scenes['DAY']
    note=D.texts.new('光影泉山 · 使用说明')
    note.write('DAY 1–1200     SUNSET 1201–1320     NIGHT 1321–1440\n切换 TASK07 | 光影泉山 场景，在视频序列编辑器查看总剪辑。\n正式输出用 06_Scripts/task07_render.py 按镜头优化，保留 09_Animations/TASK07/Assets 相对路径。')
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    print('EDIT SAVED',flush=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
    m=bpy.data.scenes['TASK07 | 光影泉山']
    for st in m.sequence_editor.strips:
        print(st.name,st.type,st.frame_final_start,st.frame_final_end)
        if st.type=='IMAGE':assert Path(bpy.path.abspath(st.directory),st.elements[0].filename).is_file()
        if st.type=='SOUND':assert Path(bpy.path.abspath(st.sound.filepath)).is_file()
    assert len(m.timeline_markers)==12 and m.frame_end==1440
    print('REOPEN OK',len(m.sequence_editor.strips),flush=True)
if '--' in sys.argv and 'edit' in sys.argv:
    edit()
else:
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    D=bpy.data
    modes=['DAY','SUNSET','NIGHT']
    # Fixed lenses. World-space camera ends, world-space gaze ends, midpoint offset.
    shots=[
    ('初见泉山',46,(210,-280,485),(148,-241,442),(-278,-78,8),(-294,-69,8),(0,8,4)),
    ('东门',32,(124,-3,7.1),(110,1,5.3),(44,1,6.5),(43,2,5.4),(0,.5,-.35)),
    ('行远路',36,(-80,-58,4.6),(-119,-60.5,3.5),(-189,-64,6.2),(-232,-63,5.7),(0,.08,-.2)),
    ('钟楼',34,None,None,(-75,0,24),(-75,0,27),(0,0,0)),
    ('启',25,(-181,15,1.2),(-182,25,2.2),(-204,29,4.8),(-203,31,5.1),(.3,0,.3)),
    ('敬文图书馆',27,(-24,46,9),(-10,62,11),(-10,119,15.8),(-9,116,15.8),(1,-1,.3)),
    ('林荫课堂',31,(-162,-49,4.1),(-163,-18,5.7),(-154,43,8.8),(-150,69,10.3),(0,0,-.3)),
    ('玉泉河',39,(-364,-176,4.7),(-355,-136,2.1),(-336,-55,4.1),(-337,-55,4.8),(1,0,-.45)),
    ('行远桥',41,(-361,-104,13),(-328,-101,16),(-338,-56,1.6),(-334,-54,2.4),(0,-4,.3)),
    ('运动场',40,(-372,-393,252),(-437,-386,222),(-536,-165,4),(-549,-164,5),(0,-3,5)),
    ('日暮',49,(201,-195,293),(163,-145,268),(-237,-58,12),(-244,-52,12),(4,3,0)),
    ('灯火',46,(-373,-231,106),(-406,-305,181),(-274,-59,10),(-270,-60,8),(-2,1,-6))]
    def frame(i):return 120*i+1
    def obj(c,n,d):
        o=D.objects.new(n,d);c.objects.link(o);return o
    def keys(o,name):
        a=o.animation_data.action;a.name='AN_07_'+name
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for k in fc.keyframe_points:
                            k.interpolation='BEZIER';k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
    scenes=[D.scenes[m] for m in modes]
    s=scenes[0];bpy.context.window.scene=s
    for o in s.objects:
        if o.get('road_id') and o.type=='CURVE':
            pts=[tuple(round(t,1) for t in v.co[:2]) for v in o.data.splines[0].points]
            if any(-95<y<-35 and -220<x<60 for x,y in pts):print('ROAD',o['road_id'],pts[:10])
    for i,a in enumerate(scenes):
        a.timeline_markers.clear()
        a.frame_start=[1,1201,1321][i];a.frame_end=[1200,1320,1440][i];a.frame_step=1
        a.use_preview_range=False
        r=a.render;r.engine='BLENDER_EEVEE';r.resolution_x=1920;r.resolution_y=1080
        r.pixel_aspect_x=r.pixel_aspect_y=1;r.resolution_percentage=100;r.fps=24;r.fps_base=1
        r.use_border=False;r.use_sequencer=False;r.use_motion_blur=False;r.use_persistent_data=True
        r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=12
        r.filepath='//../09_Animations/TASK07/_work/frames/f_'
        e=a.eevee;e.taa_render_samples=32;e.taa_samples=4;e.use_raytracing=False;e.use_fast_gi=False
        e.use_shadows=True;e.shadow_ray_count=1;e.shadow_step_count=4
        for o in a.objects:
            if o.type=='LIGHT' and o.data.type=='POINT':o.data.use_shadow=False
        a['TASK07']='光影泉山 | 24 fps | DAY 1–1200 / SUNSET 1201–1320 / NIGHT 1321–1440'
        c=D.collections.new('COL_Cameras · 07 '+a.name);a.collection.children.link(c)
        for j,(title,lens,p,q,u,v,arc) in enumerate(shots):
            f=frame(j)
            if not a.frame_start<=f<=a.frame_end:continue
            label='%02d '%(j+1)+title
            cam=obj(c,'CAM_07_'+label,D.cameras.new(label));cam.data.lens=lens
            cam.data.sensor_width=36;cam.data.clip_start=.22;cam.data.clip_end=4200
            tar=obj(c,'EMPTY_CamTarget_07_'+label,None);tar.empty_display_size=.6
            tr=cam.constraints.new('TRACK_TO');tr.target=tar;tr.track_axis='TRACK_NEGATIVE_Z';tr.up_axis='UP_Y'
            for d in [0,12,24,36,48,60,72,84,96,108,119]:
                t=d/119;h=t-.135*sin(2*pi*t)/(2*pi)
                if j==3:
                    ang=radians(-38+47*h)
                    cam.location=(-75+111*cos(ang),111*sin(ang),39+11*h)
                else:cam.location=V(p).lerp(V(q),h)+V(arc)*(4*h*(1-h))
                tar.location=V(u).lerp(V(v),h)
                for o in [tar,cam]:o.keyframe_insert('location',frame=f+d)
            for o in [tar,cam]:keys(o,o.name)
            a.timeline_markers.new(label,frame=f).camera=cam
            if f==a.frame_start:a.camera=cam
        a.frame_set(a.frame_start)
    # Animate the two existing bump frequencies. Keep the original water surface and UVs.
    for m in D.materials:
        nt=m.node_tree
        if not nt:continue
        for n in list(nt.nodes):
            if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value>0:
                n.inputs['Transmission Weight'].default_value=.08 if '波纹' in m.name else .06
            if '波纹' in m.name and n.type=='TEX_NOISE' and n.inputs['Scale'].default_value>1:
                slot=n.inputs['Vector']
                if not slot.is_linked:continue
                move=nt.nodes.new('ShaderNodeVectorMath');move.operation='ADD';move.label='玉泉河 · 水流'
                move.location=n.location-V((210,0));nt.links.new(slot.links[0].from_socket,move.inputs[0]);nt.links.new(move.outputs[0],slot)
                speed=.19 if n.inputs['Scale'].default_value>2 else -.105
                for f in (1,1440):
                    move.inputs[1].default_value=(.022*f/24,speed*f/24,0)
                    move.inputs[1].keyframe_insert('default_value',frame=f)
                keys(nt,'涟漪')
    # Wind about the planted pivot. Shared, staggered actions only on near trees.
    wind={}
    for o in s.objects:
        if not o.get('tree') or o.animation_data or o.parent:continue
        x,y,z=o.location
        if not (-417<x<90 and -200<y<153):continue
        k=int(x*.16+y*.09)%12
        if k in wind:
            o.animation_data_create().action=wind[k];continue
        for f in range(-23,1480,12):
            phi=2*pi*f/(91+k*3)+k*.52
            o.delta_rotation_euler=(.004*sin(phi),.0055*sin(phi*.77+.6),0)
            o.keyframe_insert('delta_rotation_euler',frame=f)
        keys(o,'微风%02d'%k);wind[k]=o.animation_data.action
    for scr in D.screens:
        for area in scr.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
                sp.overlay.show_overlays=False;sp.clip_end=5000;sp.region_3d.view_perspective='CAMERA'
    bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
    print('TASK07',len(wind),[len(a.timeline_markers) for a in scenes],flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True)
    
