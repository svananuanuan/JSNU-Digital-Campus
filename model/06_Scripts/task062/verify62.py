import sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
def reportmesh(s):
    meshes=set(a.data for a in s.objects if a.type=='MESH' and not a.hide_render and not any('原候选 ·' in c.name for c in a.users_collection))
    return dict(meshes=len(meshes),unique_faces=sum(len(m.polygons) for m in meshes))
def extents(o):
    mm=[a for a in [o]+list(o.children_recursive) if a.type=='MESH' and not a.hide_render]
    v=np.array([a.matrix_world@V(q) for a in mm for q in a.bound_box])
    return mm,np.min(v,axis=0),np.max(v,axis=0)
def images():
    return [a.name for a in bpy.data.images if a.source in ('FILE','TILED','MOVIE','SEQUENCE') and not a.packed_file and not P(bpy.path.abspath(a.filepath)).exists()]
s=load(OLD)
old={k:list(v.location) for k,v in roots(s).items()};original=reportmesh(s)
s=load(NEW);rr=roots(s);ed=data(A/'edits.json');shots=data(A/'shots.json')
assert len(rr)==len(old)==102 and set(rr)==set(old)
moved={k:dict(old=old[k],new=list(o.location)) for k,o in rr.items() if (o.location-V(old[k])).length>.001}
assert set(moved)=={'H35'},moved
g=BVHTree.FromObject(next(o for o in s.objects if 'sample_count' in o),bpy.context.evaluated_depsgraph_get())
grades=rows(A/'grades.csv')
new=[];zero={};invalid=[];floating=[]
for r in grades:
    k=r['编号'];o=rr[k];mm,lo,hi=extents(o)
    assert o['QS62_grade']==r['真实性']
    if k in ed:
        assert r['对照']==ed[k]['ref'] and (R/ed[k]['ref_path']).exists()
        for a in mm:
            me=a.data
            if not (len(me.polygons) and len(me.materials) and all(me.materials)):invalid.append(a.name)
            area=np.zeros(len(me.polygons),'f');me.polygons.foreach_get('area',area)
            if (area<1.e-9).any():zero[a.name]=int((area<1.e-9).sum())
            assert np.all(np.isfinite(np.array(a.matrix_world)))
    dz=''
    if r['统计组']!='待落位':
        t=g.ray_cast((*o.location.xy,220),(0,0,-1))[0];dz=round(float(lo[2]-t.z),3) if t else ''
        if k in ed and dz!='' and dz>.2:floating.append([k,dz])
    new.append(dict(编号=k,名称=r['名称'],等级=r['真实性'],本期=r['本期处理'],根坐标=[round(f,3) for f in o.location],包围盒含基础=np.round(hi-lo,2).tolist(),最低点减原点地面估算=dz,面数=sum(len(a.data.polygons) for a in mm),网格=len(mm),对照=r['对照']))
assert not invalid,invalid
table(A/'geometry.csv',new)
for scene in ('DAY','NIGHT','SUNSET'):
    ss=bpy.data.scenes[scene];assert len(roots(ss))==102
    assert all(a.name in ss.objects for k in ed for a in rr[k].children_recursive)
assert not images() and not bpy.data.libraries[:]
for r in shots:
    s.frame_set(r['frame'])
    assert s.camera.name==r['camera'] and (s.camera.location-V(r['eye'])).length<.002
    f=s.camera.rotation_euler.to_quaternion()@V((0,0,-1))
    assert f.dot((V(r['target'])-s.camera.location).normalized())>.99999
    assert abs(s.camera.data.lens-18/tan(radians(r['hfov']*.5)))<.001
post=reportmesh(s)
lib=A/'QS62_Architecture.blend'
with bpy.data.libraries.load(str(lib)) as (src,tgt):
    assert 'QS62 | 逐栋重建' in src.collections
    tgt.collections=['QS62 | 逐栋重建']
pack=tgt.collections[0]
parts={c.name.split(' · ')[0]:c for c in pack.children if not c.name.startswith('02 | 宿舍合建长翼')}
assert set(parts)==set(ed) and len(pack.children)-len(parts) in (0,1),list(parts)
assert all(any(o.type=='MESH' for o in c.all_objects) for c in parts.values())
assert all(a.data is not None for a in pack.all_objects if a.type=='MESH')
assert not images()
baseline=data(M/'Refined_Buildings/baseline.json')
baseline['03_Model/JSNU_Campus_TASK06_1.blend']=data(M/'Refined_Buildings/validation.json')['master_sha256']
bad=[k for k,v in baseline.items() if not P(k).exists() or sha(P(k))!=v]
assert not bad,bad
validation=dict(version=bpy.app.version_string,old=original,after=post,roots=len(rr),moves=moved,master_bytes=NEW.stat().st_size,master_sha256=sha(NEW),library_bytes=lib.stat().st_size,library_sha256=sha(lib),asset_collections=len(pack.children),camera_checks=len(shots),missing_images=images(),missing_materials=invalid,scenes=['DAY','NIGHT','SUNSET'],hashes_checked=len(baseline),source_changes=bad,positive_base_clearance=floating,near_zero_area=zero)
save(A/'validation.json',validation);print('VERIFIED',str(validation)[:1700])
