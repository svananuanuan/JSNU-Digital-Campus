import bpy,sys,json,math,csv,hashlib,os,tempfile,time
from pathlib import Path as P
from mathutils import Matrix,Vector as V
from math import sin,cos,pi,radians,atan2
from collections import Counter,defaultdict
import numpy as np
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
R=P.cwd();T=P(tempfile.gettempdir())/'QS061';T.mkdir(exist_ok=True)
M=R/'03_Model';A=M/'Refined_Buildings';D=R/'00_Reference'/'TASK06_1_VR';O=R/'08_Renders'/'TASK06_1'
orig=M/'JSNU_Campus_TASK06.blend';output=M/'JSNU_Campus_TASK06_1.blend'
for d in [D,A,O/'Final',O/'VR_Comparison']:d.mkdir(parents=True,exist_ok=True)
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.window.scene=bpy.data.scenes['DAY'];bpy.context.view_layer.update()
    return bpy.context.scene
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def roots(s):return {o.get('landmark_id') or o.get('building_id'):o for o in s.objects if o.get('building_id') or o.get('landmark_id')}
def details(s):
    objs=roots(s);records={}
    children=defaultdict(list)
    for o in s.objects:
        if o.parent:children[o.parent].append(o)
    for k,o in sorted(objs.items()):
        meshes=[a for a in [o]+children[o] if a.type=='MESH' and not a.hide_render]
        records[k]=dict(name=o.name,xyz=list(o.location),angle=o.rotation_euler.z,faces=sum(len(a.data.polygons) for a in meshes),parts={a.name:len(a.data.polygons) for a in meshes},tags={n:str(o[n]) for n in ['zone','note','geometry','position_type','coord_space','name','levels_proxy','TASK04_levels_est','height_m_est','TASK04_top_est','landmark_id','facade','photos','feature'] if n in o})
    return records


def sig(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def snapshot(s):
    return {o.name:tuple(np.array(o.matrix_world).ravel()) for o in s.objects if 'building_id' in o or 'landmark_id' in o or 'zone_id' in o or 'sample_count' in o or o.get('role')=='road'}
def stat(s):
    allme=[a.data for a in s.objects if a.type=='MESH' and not a.hide_render]
    return dict(distinct_meshes=len(set(allme)),unique_polygons=sum(len(a.polygons) for a in set(allme)),instance_polygons=sum(len(a.polygons) for a in allme),mesh_objects=len(allme))
s=load(orig);src=snapshot(s);old=details(s);pre=stat(s);names=set(bpy.data.objects.keys())
s=load(output);after=details(s);post=stat(s)
# Force evaluation of objects saved with viewport visibility disabled. This session is never saved.
hidden=[o for o in s.objects if o.get('VR_review')]
assert len(hidden)==4 and all(o.hide_render for o in hidden)
for o in hidden:o.hide_viewport=False
bpy.context.view_layer.update();updated=snapshot(s)
for o in hidden:o.hide_viewport=True
assert set(old)==set(after) and len(old)==102
assert not names-set(bpy.data.objects.keys())
drift=[name for name in src if src[name]!=updated.get(name)]
assert not drift,drift[:5]
assert len([a for a in s.objects if 'zone_id' in a])==9407
log=json.loads((A/'edits.json').read_text('utf8'))
changes={k for k in after if old[k]['parts']!=after[k]['parts']}
assert changes==set(old)&set(log),(changes^set(log))&set(old)
extra=[o for o in s.objects if o.name not in names and o.type=='MESH']
assert all(len(a.data.polygons) and len(a.data.materials) and all(m is not None for m in a.data.materials) for a in extra)
assert not [i.name for i in bpy.data.images if i.source in ['FILE','MOVIE','TILED','SEQUENCE'] and not i.packed_file and not P(bpy.path.abspath(i.filepath)).is_file()]
assert not bpy.data.libraries[:]
for mode in ['DAY','SUNSET','NIGHT']:
    scene=bpy.data.scenes[mode];assert len(roots(scene))==102 and all(a.name in scene.objects for a in extra)
cols=defaultdict(list)
for a in s.objects:
    if a.parent:cols[a.parent].append(a)
for k,o in roots(s).items():
    record=after[k];items=[a for a in [o]+cols[o] if a.type=='MESH' and not a.hide_render]
    pts=np.array([a.matrix_world@V(q) for a in items for q in a.bound_box])
    record.update(before_faces=old[k]['faces'],bbox_est=np.round(np.ptp(pts,axis=0),2).tolist(),openings=o.get('original_openings_processed','UNKNOWN'),changed=k in changes)
save(A/'model.json',after)
for row in csv.DictReader((A/'cameras.csv').open(encoding='utf-8-sig')):
    s.frame_set(int(row['frame']));assert s.camera.name==row['camera']
library=A/'QS61_Architecture.blend'
with bpy.data.libraries.load(str(library)) as (data,target):
    assert 'QS61 | 建筑装配' in data.collections
    target.collections=['QS61 | 建筑装配']
assets=target.collections[0]
assert len(assets.children)==91
assert all(a.data is not None for a in assets.all_objects if a.type=='MESH')
check=A/'baseline.json'
if not check.exists():check.write_bytes((T/'hash.json').read_bytes())
baseline=json.loads(check.read_text('utf8'))
different=[k for k,v in baseline.items() if not (R/k).exists() or sig(R/k)!=v]
assert not different,different
result=dict(version=bpy.app.version_string,source_files_checked=len(baseline),source_blends=sum(k.endswith('.blend') for k in baseline),modified_originals=different,old_roots=len(src),changed_transform=drift,master_bytes=output.stat().st_size,master_sha256=sig(output),library_bytes=library.stat().st_size,library_collections=len(assets.children),before=pre,after=post,objects_added=len(extra),refined_records=len(changes),building_changes=len(changes-{'F18','F26'}),plant_instances=9407,cameras_verified=16,shared_scenes=3,unavailable_images=0)
save(A/'validation.json',result);print('PASS',result)

