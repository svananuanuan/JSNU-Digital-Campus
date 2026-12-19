import sys,importlib,ast
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import core62 as c
from core62 import *
assert sha(OLD)=='921764e57a62b906549979b05704790d04b23de8b5f6f3387939fa23c417be21'
s=load(OLD);c.init(s);rr=c.obj
ed={};partial='--partial' in sys.argv
modules=['west62','dining62','dorm62','north62','south62','east62','housing62']
for name in modules:
    if partial and name not in sys.argv:continue
    if not (S/(name+'.py')).exists():continue
    print('START',name,flush=True)
    module=importlib.import_module(name)
    q=module.apply(s,rr) if name=='west62' else module.apply()
    assert not set(q)&set(ed)
    ed.update(q)
    print('CHANGED',list(q),flush=True)
import court62
court62.apply(ed)
if not partial or 'site' in sys.argv:
    import site62
    site62.apply(s)
    import hill62
    hill62.apply()
bpy.context.view_layer.update()
shots={};col=group('04 | 配准相机',c.top)
for k,r in ed.items():
    ref=r['ref'];r['eye']=tuple(r['eye']);r['target']=tuple(r['target'])
    if ref not in shots:shots[ref]=dict(r,key=ref,ids=[])
    shots[ref]['ids'].append(k)
for r in rows(M/'Refined_Buildings/cameras.csv'):
    if r['ref'] in ['A07','A09','A04','S04_1','A08','A01']:
        shots[r['ref']]=dict(key=r['ref'],ref=r['ref'],eye=ast.literal_eval(r['eye_est']),target=ast.literal_eval(r['look_est']),hfov=float(r['hfov_est']),ids=[],change=r['shot'],limit='沿用原拟合机位检查场地关系')
if (A/'poses.json').exists():
    for k,r in data(A/'poses.json').items():
        if k in shots:
            shots[k].update(r)
            for ident in shots[k]['ids']:ed[ident].update(r)
def fmt(r):
    path=next(iter((D/'Web').glob(r['ref']+'.*')),None)
    if r['ref']=='H36':path=D/'Web/H35.jpg'
    if not path:path=D.parent/'TASK06_1_VR/Quanshan'/(r['ref']+'.jpg')
    assert path.exists(),r
    im=bpy.data.images.load(str(path),check_existing=False);w,h=im.size[:];bpy.data.images.remove(im)
    r['path']=path.relative_to(R).as_posix()
    return [1920,round(1920*h/w)] if w>=h else [round(1920*w/h),1920]
for i,(k,r) in enumerate(shots.items()):
    r['size']=fmt(r);n='62 · '+k+' | '+' '.join(r['ids']);a=cam(s,col,n,r)
    if r['size'][1]>r['size'][0]:a.data.sensor_fit='HORIZONTAL'
    r['camera']=a.name;r['frame']=240+10*i;s.timeline_markers.new(n,frame=r['frame']).camera=a
for k,r in ed.items():
    r['ref_path']=shots[r['ref']]['path']
    rr[k]['QS62_change']=r['change'];rr[k]['QS62_limit']=r['limit'];rr[k]['QS62_ref']=r['ref']
s.frame_end=max(r['frame'] for r in shots.values());key='A17' if 'A17' in shots else next(iter(shots))
s.frame_set(shots[key]['frame']);s.camera=bpy.data.objects[shots[key]['camera']]
s.render.resolution_percentage=100;s.render.resolution_x,s.render.resolution_y=shots[key]['size']
s.render.filepath='//../08_Renders/TASK06_2/';s['QS62']='主场景 DAY，240 帧起每十帧为实景比对机位。原始估算字段沿用，各栋以 QS62 标记及分级表为准。'
if (A/'grades.csv').exists():
    for r in rows(A/'grades.csv'):
        o=rr[r['编号']];o['QS62_grade']=r['真实性'];o['QS62_evidence']=r['证据'];o['QS62_review']=r['待核']
bpy.context.view_layer.update()
save(A/'edits.json',ed);save(A/'shots.json',list(shots.values()))
if partial:
    path=O/'Preview/draft.blend'
else:
    path=NEW
    lib=bpy.data.collections.new('QS62 | 逐栋重建')
    for k in sorted(ed):
        a=group(k+' · '+rr[k].get('name',k),lib)
        for o in [rr[k]]+list(rr[k].children_recursive):
            if not o.hide_render:a.objects.link(o)
    if c.grouped.objects:lib.children.link(c.grouped)
    bpy.data.libraries.write(str(A/'QS62_Architecture.blend'),{lib},fake_user=True,compress=True)
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,copy=True)
print('SAVED',path.stat().st_size,len(ed),len(shots),flush=True)
