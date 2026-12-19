"""TASK04 · Blender 5.0.1. Open only, render the actual campus and compare to preserved TASK03."""
import bpy,os,math,sys,json,csv,tempfile,hashlib,struct
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from collections import Counter
R=Path(__file__).resolve().parents[1];D=R/'03_Model';B=D/'Buildings';O=R/'08_Renders'/'TASK04';O.mkdir(parents=True,exist_ok=True)
tmp=Path(tempfile.gettempdir())/'QS04'
assert bpy.app.version[:3]==(5,0,1)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def load(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    return bpy.context.scene
master=B/'JSNU_Campus_Master.blend'
if '--preview' in sys.argv or '--render' in sys.argv:
    s=load(master);test='--preview' in sys.argv
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU' if any(d.use for d in p.devices) else 'CPU'
    s.cycles.denoiser='OPENIMAGEDENOISE';s.render.use_persistent_data=True
    if test:s.render.resolution_percentage=40;s.cycles.samples=4
    for i in range(6):
        args=sys.argv[sys.argv.index('--')+1:]
        if any(str(j) in args for j in range(1,7)) and str(i+1) not in args:continue
        s.frame_set(1+10*i)
        assert s.camera.name.startswith('%02d_'%(i+1)),s.camera.name
        s.render.filepath=str(tmp/('v%d.png'%i) if test else O/(s.camera.name+'.png'))
        print('CAM',s.camera.name,flush=True)
        bpy.ops.render.render(write_still=True,scene=s.name)
    sys.exit(0)


db={b['id']:b for b in read(R/'02_Buildings/building_inventory.json')}
pl={b['id']:b for b in csv.DictReader((D/'TASK02_placements.csv').open(encoding='utf-8-sig'))}
U={k for k,v in pl.items() if v['placement'][0]=='U'}
def props(o):return {p:o[p] for p in o.keys() if not p.startswith('TASK04') and isinstance(o[p],(str,float,int))}
def matx(o):return tuple(x for v in o.matrix_world for x in v)
def buildings(s):
    rows=[o for o in s.objects if o.get('building_id')]
    assert len(rows)==100 and set(o['building_id'] for o in rows)==set(db)
    return {o['building_id']:o for o in rows}
def signature(o):
    h=hashlib.sha256(repr(matx(o)).encode())
    if o.type=='MESH':
        me=o.data
        for g,field,count,typ in [(me.vertices,'co',3,'f'),(me.loops,'vertex_index',1,'i'),(me.polygons,'material_index',1,'i'),(me.polygons,'loop_total',1,'i')]:
            a=np.empty(len(g)*count,dtype=typ);g.foreach_get(field,a);h.update(a.tobytes())
        h.update(str([m.name for m in me.materials]).encode())
    if o.type=='CURVE':
        h.update(str([[tuple(p.co) for p in a.points] for a in o.data.splines]).encode())
    return h.hexdigest()
def resources():
    assert not bpy.data.libraries
    assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()]
    assert not any(i.is_missing for i in [*bpy.data.objects,*bpy.data.materials])
def validmesh(o):
    assert o.type=='MESH' and o.data.materials and all(o.data.materials),o.name
    assert not o.hide_render and o.visible_get(),o.name
    assert not any(m.name.startswith('01 ·') for m in o.data.materials)
    assert not any(m.use_nodes and not any(n.type=='OUTPUT_MATERIAL' for n in m.node_tree.nodes) for m in o.data.materials)
def group(o):
    return [a for a in [o,*o.children] if a.type=='MESH']
def sig(o):return sorted(signature(a) for a in group(o))
s=load(D/'JSNU_Campus_TASK03.blend');orig=buildings(s)
marks={o['landmark_id'] for o in s.objects if 'landmark_id' in o}
keys=set(db)-marks-U
initial={k:(tuple(o.location),props(o),matx(o)) for k,o in orig.items()}
keep={o.name:signature(o) for o in s.objects if o.type in ['MESH','CURVE','EMPTY'] and o.get('building_id') not in keys}
assert len(keys)==85 and len(U)==10 and len(marks)==7
def check(s):
    resources()
    assert s.unit_settings.system=='METRIC' and s.unit_settings.scale_length==1
    rows=buildings(s)
    review=next(scene for scene in bpy.data.scenes if '审阅' in scene.name)
    assert {o['building_id'] for o in review.objects if 'building_id' in o}==U
    assert rows['L06']['TASK04_original_mesh'] in bpy.data.meshes
    assert len([o for o in s.objects if o.get('building_id') and o.visible_get()])==90
    for k,o in rows.items():
        assert db[k]==json.loads(o['record_json']) and db[k]['campus']=='泉山校区'
        assert matx(o)==initial[k][2] and props(o)==initial[k][1],k
        assert o.visible_get()==(k not in U),k
        if k in keys:
            assert len(o.users_collection)==1 and o.users_collection[0]['building_id']==k
            assert set(group(o))==set(o.users_collection[0].objects)
            for a in group(o):validmesh(a)
    diff=[n for n,h in keep.items() if n not in s.objects or signature(s.objects[n])!=h]
    assert not diff,diff
    assert {o['landmark_id'] for o in s.objects if 'landmark_id' in o}==marks
    assert len([o for o in s.objects if 'landmark_id' in o])==7
    assert len([o for o in s.objects if o.type=='MESH' and o.visible_get() and any(a and a.name.startswith('01 ·') for a in o.data.materials) and o.get('building_id')])==0
    return rows
s=load(D/'JSNU_Campus_TASK04.blend');rows=check(s);model={k:sig(rows[k]) for k in keys}
s=load(master);rows=check(s)
assert all(model[k]==sig(rows[k]) for k in keys)
summary={'version':bpy.app.version_string,'ids':len(rows),'same_transform_and_fields':100,'preserved_mesh_curve_empty_objects':len(keep),'landmarks':sorted(marks),'review_only':sorted(U),'new':{},'collisions':[]}
dg=bpy.context.evaluated_depsgraph_get()
terrain=next(o for o in s.objects if 'sample_count' in o)
g=BVHTree.FromObject(terrain,dg)
def height(x,y):
    hit=g.ray_cast((x,y,200),(0,0,-1))[0];assert hit;return hit.z
def samples(pts):
    for p,q in zip(pts,pts[1:]+pts[:1]):
        n=max(1,math.ceil(math.dist(p,q)/1.25))
        for i in range(n):yield p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n
def bounds(obs):
    x,y,z=zip(*(a.matrix_world@Vector(v) for a in obs for v in a.bound_box))
    return (min(x),min(y),min(z),max(x),max(y),max(z))
def tree(obs):
    pts=[];fs=[]
    for o in obs:
        ev=o.evaluated_get(dg);m=ev.matrix_world;me=ev.data;j=len(pts)
        pts.extend(m@a.co for a in me.vertices)
        fs.extend(tuple(j+i for i in p.vertices) for p in me.polygons)
    return BVHTree.FromPolygons(pts,fs)
roots={k:o for k,o in rows.items() if k not in U}
roots.update({o['landmark_id']:o for o in s.objects if 'landmark_id' in o})
bb={k:bounds(group(o)) for k,o in roots.items()};cache={};pairs=0
for k,a in bb.items():
    for j,b in bb.items():
        if j<=k:continue
        pairs+=1
        if any(a[i+3]<b[i] or b[i+3]<a[i] for i in range(3)):continue
        for l in (j,k):
            if l not in cache:cache[l]=tree(group(roots[l]))
        hits=cache[k].overlap(cache[j])
        if hits:summary['collisions'].append([k,j,len(hits)])
summary['pairs']=pairs
print('PAIRS',pairs,summary['collisions'],flush=True)
sys.path.append(os.environ.get('QS_DEPS',str(tmp.parent/'QS02_blender'/'packages')))
import shapely as sh
for k in sorted(keys):
    o=rows[k];obs=group(o);x,y,z=o.location;floor=bb[k][2]
    q=sh.from_wkt(o['TASK04_geometry'])
    pts=[(x+a,y+b) for ring in [q.exterior,*q.interiors] for a,b in samples(list(ring.coords)[:-1])]
    pts.extend((o.matrix_world@v.co)[:2] for v in o.data.vertices if v.co.z<0)
    high=[height(*p) for p in pts]
    gap=floor-min(high);bury=max(high)-z
    if gap>.10 or bury>.2:print('TERRAIN',k,gap,bury,flush=True)
    obsfaces=sum(len(a.data.polygons) for a in obs)
    st=dict(group=o['TASK04_group'],mode=pl[k]['placement'][0],LOD=o['TASK04_LOD'],windows=o['TASK04_windows'],entries=o['TASK04_entries'],faces=obsfaces,meshes=len(obs),triangles=sum(len(a.data.loop_triangles) for a in obs),position=list(o.location),offset_m=0,ground_samples=len(pts),ground_max_above_base_m=round(bury,4),max_bottom_gap_m=round(gap,4),levels_est=o['TASK04_levels_est'],est_top=round(bb[k][5]-z,3),notes=o['TASK04_review'],refs=o['TASK04_refs'])
    assert abs(st['est_top']-o['TASK04_top_est'])<.005,k
    summary['new'][k]=st
summary['terrain_flags']=[k for k,r in summary['new'].items() if r['ground_max_above_base_m']>.2 or r['max_bottom_gap_m']>.10]
summary['reopened']=['JSNU_Campus_TASK04.blend','Buildings/JSNU_Campus_Master.blend']
for k,row in summary['new'].items():
    f=B/row['group']/(k+'.blend')
    sc=load(f);resources()
    root=next(a for a in sc.objects if 'building_id' in a)
    assert sc.camera and sc.unit_settings.scale_length==1 and props(root)==initial[k][1]
    assert sig(root)==model[k],k
    for a in group(root):validmesh(a)
    summary['reopened'].append(f.relative_to(D).as_posix())
print('REOPEN',len(summary['reopened']),flush=True)
if '--geometry' not in sys.argv:
    summary['images']={}
    pics=sorted(O.glob('*.png'));assert len(pics)==6
    for i,p in enumerate(pics):
        raw=p.read_bytes()
        assert raw.startswith(b'\x89PNG') and b'cycles.ViewLayer.samples\x0024' in raw
        im=bpy.data.images.load(str(p),check_existing=False)
        assert list(im.size)==[1920,1080] and p.name.startswith('%02d_'%(i+1))
        buf=np.empty(4*1920*1080,'f');im.pixels.foreach_get(buf)
        assert np.isfinite(buf).all() and np.std(buf.reshape(-1,4)[:,:3])>.036
        summary['images'][p.name]=hashlib.sha256(raw).hexdigest()
        bpy.data.images.remove(im)
if (tmp/'before.json').exists():
    old=read(tmp/'before.json')
    assert all(hashlib.sha256((R/n).read_bytes()).hexdigest()==v for n,v in old.items())
    summary['original_hashes_verified']=len(old)
(B/'TASK04_validation.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
print('CHECKED',summary['terrain_flags'],summary['collisions'])
assert not summary['terrain_flags'] and not summary['collisions']

