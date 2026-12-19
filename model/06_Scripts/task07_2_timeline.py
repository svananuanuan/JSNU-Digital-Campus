"""Attach the edit, using the same Blender scene cameras. Does not rewrite the source."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from task07_2_build import *
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
D=bpy.data
name='光影师大 · 60s'
assert not D.scenes.get(name)
m=D.scenes.new(name);setup(m);m.render.use_sequencer=True;m.view_settings.view_transform='Standard';m.view_settings.look='None'
m.render.filepath='//../09_Animations/TASK07_2/Preview/edit_'
seq=m.sequence_editor_create().strips
for sid in ('DAY','SUNSET','NIGHT'):
 sc=D.scenes[sid];sc.cycles.denoising_use_gpu=True
 st=seq.new_scene(sid,sc,1,sc.frame_start);st.scene_input='CAMERA'
 print('CUT',sid,st.frame_final_start,st.frame_final_end,flush=True)
 assert st.frame_final_end==sc.frame_end+1
 for mark in sc.timeline_markers:m.timeline_markers.new(mark.name,frame=mark.frame)
def fade(strip,points):
 strip.blend_type='ALPHA_OVER'
 for frame,v in points:
  strip.blend_alpha=v;strip.keyframe_insert('blend_alpha',frame=frame)
for key,start,end,points in [(4,204,288,[(211,0),(229,1),(267,1),(287,0)]),(20,1362,1440,[(1368,0),(1386,1),(1418,1),(1439,0)])]:
 path=A/'Storyboard'/f'title{key}.png'
 st=seq.new_image('片头' if key==4 else '片尾',str(path),3,start)
 st.directory=bpy.path.relpath(str(path.parent)+os.sep);st.frame_final_duration=end-start+1
 fade(st,points)
sound=seq.new_sound('向晴',str(A/'Audio/向晴.wav'),4,1);sound.sound.filepath=bpy.path.relpath(str(A/'Audio/向晴.wav'))
for label,start,n,kk in [('开场',1,14,[(1,1),(14,0)]),('淡出',1415,26,[(1415,0),(1440,1)]),('片名衬底',204,85,[(204,.23),(288,.23)])]:
 st=seq.new_effect(label,'COLOR',2 if start==204 else 5,start,length=n);st.color=(0,0,0);fade(st,kk)
note=D.texts.new('光影师大 · 使用说明')
note.write('泉山校区 24 fps / 1–1440。场景「光影师大 · 60s」含总剪辑，逐镜编辑请选择 DAY、SUNSET 或 NIGHT。\n总剪辑引用相对路径 Audio 和 Storyboard，请保持目录结构。正式成片用 FFmpeg 从 PNG 序列直接编码。')
m.frame_set(246);bpy.context.window.scene=D.scenes['DAY'];D.scenes['DAY'].frame_set(246)
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
m=bpy.data.scenes[name];assert len(m.timeline_markers)==20
for st in m.sequence_editor.strips:
 if st.type=='SOUND':assert Path(bpy.path.abspath(st.sound.filepath)).is_file()
 if st.type=='IMAGE':assert Path(bpy.path.abspath(st.directory),st.elements[0].filename).is_file()
print('REOPEN OK',len(m.sequence_editor.strips))
