import bpy,os,sys,math,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1];D=R/'03_Model'
tmp=Path(os.environ['TEMP'])/'QS03'
out=R/'08_Renders'/'TASK03';out.mkdir(exist_ok=True,parents=True)
ids=dict(zip('F18 T02 L01 L03 F26 AXIS T09 L04'.split(),'东门 钟楼 敬文图书馆 体育馆 启雕塑 标志性建筑组合 静远楼 游泳馆'.split()))
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
def render(s,k):
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU' if any(d.use for d in p.devices) else 'CPU'
    s.cycles.denoiser='OPENIMAGEDENOISE'
    if '--preview' in sys.argv:
        s.render.resolution_percentage=40;s.cycles.samples=4
        s.render.filepath=str(tmp/(k+'.png'))
    else:s.render.filepath=str(out/('%02d_%s.png'%(list(ids).index(k)+1,ids[k])))
    print('RENDER',k,flush=True)
    bpy.ops.render.render(write_still=True,scene=s.name)
if '--preview' in sys.argv or '--render' in sys.argv:
    load(D/'JSNU_Campus_TASK03.blend')
    for k in ids:
        if any(x in ids for x in sys.argv) and k not in sys.argv:continue
        render(next(s for s in bpy.data.scenes if s.get('study')==k),k)
    sys.exit(0)


from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import numpy as np
def get(s,k):
    return next(o for o in s.objects if o.get('building_id')==k or o.get('feature')==k)
def signature(o):
    result=[o.type,tuple(v for row in o.matrix_world for v in row)]
    if o.type=='MESH':
        vs=np.empty(len(o.data.vertices)*3,dtype='f');o.data.vertices.foreach_get('co',vs)
        ix=np.empty(len(o.data.loops),dtype='i');o.data.loops.foreach_get('vertex_index',ix)
        result+= [hashlib.sha256(vs.tobytes()+ix.tobytes()).hexdigest()]
    if o.type=='CURVE':result.append([list(p.co) for spl in o.data.splines for p in spl.points])
    return result
def key(o):return o.get('building_id') or o.get('feature')
def stats(s,k):
    root=get(s,k);obs=[o for o in s.objects if o.parent==root]
    assert obs and root.get('landmark_id')==k and not root.hide_render
    assert all(o.type=='MESH' and not o.hide_render and o.data.materials and all(o.data.materials) for o in obs)
    dg=bpy.context.evaluated_depsgraph_get();faces=tri=0;zs=[];bad=0
    for o in obs:
        mesh=o.evaluated_get(dg).data;faces+=len(mesh.polygons);tri+=len(mesh.loop_triangles)
        zs.extend([min((o.matrix_local@V(v)).z for v in o.bound_box),max((o.matrix_local@V(v)).z for v in o.bound_box)])
        bad+=sum(1 for p in o.data.polygons if p.area<1e-9)
    return dict(xyz=list(root.location),rot_z_deg=round(math.degrees(root.rotation_euler.z),3),mesh_count=len(obs),
        base_faces=sum(len(o.data.polygons) for o in obs),evaluated_faces=faces,evaluated_triangles=tri,top_local=max(zs),tiny_faces=bad)
def bvh(obs):
    vs=[];polys=[]
    for o in obs:
        a=len(vs);m=o.matrix_world
        vs.extend([m@v.co for v in o.data.vertices])
        polys.extend([tuple(a+j for j in p.vertices) for p in o.data.polygons])
    return BVHTree.FromPolygons(vs,polys)
def resources():
    assert not bpy.data.libraries
    assert not any(i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file() for i in bpy.data.images)
    assert not any(i.is_missing for i in list(bpy.data.objects)+list(bpy.data.materials))
subjects=set(ids)-{'AXIS'}
report={};load(D/'JSNU_Campus_Master.blend');s=bpy.context.scene
baseline={o.name:signature(o) for o in s.objects if key(o) not in subjects}
anchors={k:tuple(get(s,k).location) for k in subjects-{'F26'}}
for k in ids:
    if k=='AXIS':continue
    load(next((D/'Landmarks').glob('*/'+k+'_*.blend')))
    s=bpy.context.scene;print('REOPEN',k,s.name,flush=True)
    assert s.get('study')==k and s.camera and s.render.engine=='CYCLES'
    report[k]=stats(s,k);resources()
load(D/'JSNU_Campus_TASK03.blend');s=bpy.context.scene
resources()
print('SCENES',s.name,list(bpy.data.scenes.keys()))
assert s.get('edition')=='TASK03' and {a.get('study') for a in bpy.data.scenes if 'study' in a}==set(ids)
diff=[n for n,v in baseline.items() if n not in s.objects or signature(s.objects[n])!=v]
print('UNCHANGED EXCEPT',diff[:10],flush=True)
assert not diff
bid=[o['building_id'] for o in s.objects if 'building_id' in o]
assert len(bid)==len(set(bid))==100
ordinary={key(o):bvh([o]) for o in s.objects if o.type=='MESH' and 'building_id' in o}
canopy=next(o for o in s.objects if 'proxy_count' in o)
trees=bvh([canopy.evaluated_get(bpy.context.evaluated_depsgraph_get())]);print('trees',len(canopy.data.vertices),canopy['proxy_count'])
ground=bvh([next(o for o in s.objects if 'sample_count' in o)])
for k,r in report.items():
    root=get(s,k);assert sum(key(o)==k for o in s.objects)==1 and stats(s,k)==r,(k,r,stats(s,k))
    if k in anchors:
        r['anchor_error_m']=(root.location-V(anchors[k])).length
        assert r['anchor_error_m']<1e-5 and root['source_proxy_label'] not in s.objects
    else:r['anchor_error_m']='UNKNOWN'
    obs=[o for o in s.objects if o.parent==root]
    bm=bvh(obs)
    r['proxy_conflicts']=[n for n,t in ordinary.items() if bm.overlap(t)]
    r['tree_intersections']=len(bm.overlap(trees))
    def surface(x,y):
        pt=root.matrix_world@V((x,y,150))
        return ground.ray_cast(pt,(0,0,-1))[0].z-root.location.z
    r['ground_relative_origin_m']=round(surface(0,0),3)
    print(k,r,flush=True)


    assert not r['tree_intersections'] and not r['proxy_conflicts']
    x,y={'L01':(-11,-37),'T02':(0,-12),'T09':(2,-25),'L04':(0,-39),'F18':(0,-2.4),'F26':(0,-2.3),'L03':(0,-63)}[k]
    print('ground',k,[round(surface(x+j,y),2) for j in [-6,0,6]])


    r['entrance_ground_relative_m']=[round(surface(x+j,y),3) for j in [-6,0,6]]
    # Front elevation sample rays. Check the foremost hit actually belongs to glazing,
    # instead of a wall, frame, stair or back panel. Coordinates in model space.
    sample={
        'F18':[(15.13,2.74)],
        'L01':[(-11.05,6),(-46.21,12.92),(1.06,7.92)],
        'T02':[(.34,2.66),(-1.9,15.24)],
        'L03':[(.84,5.66),(1.16,12.33)],
        'T09':[(2.17,2.08),(-1.97,11.13)],
        'L04':[(.33,2.13),(-3.77,9.3)]}
    r['front_glazing_rays']=[]
    for x,z in sample.get(k,[]):
        hits=[]
        for o in obs:
            m=o.matrix_world.inverted()@root.matrix_world
            ok,p,n,idx=o.ray_cast(m@V((x,-100,z)),(m.to_3x3()@V((0,1,0))).normalized())
            if ok:
                dat=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
                hits.append((round((m.inverted()@p).y,3),dat.materials[dat.polygons[idx].material_index].name))
        y,mat=min(hits);print('RAY',k,x,z,y,mat)
        r['front_glazing_rays'].append([x,z,y,mat])
    assert all(any(t in mat for t in ['玻璃','幕墙']) for x,z,y,mat in r['front_glazing_rays']),k
assert all(not bvh([o for o in s.objects if o.parent==get(s,i)]).overlap(bvh([o for o in s.objects if o.parent==get(s,j)])) for i in subjects for j in subjects if i<j and (get(s,i).location-get(s,j).location).length<80)
outcome=dict(blender=bpy.app.version_string,main_scene=s.name,building_id_count=len(bid),preserved_object_geometry=len(baseline),masked_tree_indices=list(canopy.get('TASK03_mask',[])),landmarks=report)
if '--geometry' not in sys.argv:
    files={}
    assert all(r['tiny_faces']==0 for r in report.values())
    for i,(k,title) in enumerate(ids.items(),1):
        path=out/('%02d_%s.png'%(i,title))
        assert b'cycles.ViewLayer.samples\x0032' in path.read_bytes()
        im=bpy.data.images.load(str(path),check_existing=False)
        assert list(im.size)==[1920,1080]
        px=np.empty(4*1920*1080,dtype=np.float32);im.pixels.foreach_get(px)
        assert np.isfinite(px).all() and np.std(px.reshape(-1,4)[:,:3])>.04
        files[k]=dict(name=path.name,pixels=list(im.size),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        bpy.data.images.remove(im)
    outcome['renders']=files
    (D/'Landmarks'/'TASK03_validation.json').write_text(json.dumps(outcome,ensure_ascii=False,indent=2),'utf8')
print('QA OK')

