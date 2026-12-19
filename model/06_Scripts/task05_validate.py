import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from task05_site import *
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
O=R/'08_Renders'/'TASK05';O.mkdir(parents=True,exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if '--preview' in args or '--render' in args:
    s=load(master);p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU' if any(d.use for d in p.devices) else 'CPU';s.cycles.denoiser='OPENIMAGEDENOISE'
    s.render.use_persistent_data=True;test='--preview' in args
    if test:s.render.resolution_percentage=40;s.cycles.samples=4
    for i in range(1,7):
        if any(t.isnumeric() for t in args) and str(i) not in args:continue
        s.frame_set(1+10*(i-1));assert s.camera.name.startswith('%02d_'%i)
        s.render.filepath=str(tmp/('v%d.png'%i) if test else O/(s.camera.name+'.png'))
        print('CAM',s.camera.name,flush=True)
        bpy.ops.render.render(write_still=True,scene=s.name)
    sys.exit(0)


def resources(s):
    assert not bpy.data.libraries and not any(i.is_missing for i in bpy.data.meshes)
    assert not [i for i in bpy.data.images if i.source=='FILE' and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()]
    assert not any(i.is_missing for i in [*bpy.data.objects,*bpy.data.materials])
    assert all(o.data.materials and all(o.data.materials) for o in s.objects if o.type=='MESH' and o.visible_get() and o.data.name.startswith('QS05'))
def protected(s):
    a={o.name:signature(o) for o in s.objects if o.type in ['MESH','CURVE','EMPTY'] and not (o.data and o.data.name.startswith('QS05'))}
    assert len([o for o in s.objects if o.get('building_id')])==100
    assert len([o for o in s.objects if o.get('landmark_id')])==7
    return a
def checkcopy(s):
    resources(s);assert s.unit_settings.scale_length==1 and s.unit_settings.system=='METRIC'
    a=protected(s);delta=[n for n in before if n not in a or a[n]!=before[n]]
    assert not delta,delta[:10]
    return sorted((o.name,o.data.name,unpack(o.location),unpack(o.scale),unpack(o.rotation_euler)) for o in s.objects if o.type=='MESH' and o.data.name.startswith('QS05'))
def tab(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
s=load(base);before=protected(s)
src={k:signature(a) for k,a in [(o['building_id'],o) for o in s.objects if 'building_id' in o]}
s=load(L/'Landscape_Assets'/'QS05_Assets.blend');resources(s)
catalog=Counter(o['kind'] for o in s.objects if o.get('kind'))
s=load(dest);test=checkcopy(s)
s=load(master);assert checkcopy(s)==test
assert all(signature(o)==src[o['building_id']] for o in s.objects if 'building_id' in o)
site=Site(s);z=site.z
trees=[o for o in s.objects if 'tree' in o]
plants=[o for o in s.objects if 'zone_id' in o]
items=[o for o in s.objects if 'kind' in o and 'zone_id' not in o]
tally=Counter(o['kind'] for o in plants+items)
counts=Counter(o['zone_id'] for o in plants);tcounts=Counter(o['zone_id'] for o in trees)
print('TALLY',tally,counts,tcounts,flush=True)
# Bound every scaled canopy by its true maximum XY reach in the instance mesh.
mx={};trunk={}
for o in plants:
    if o.data not in mx:
        mx[o.data]=max(hypot(v.co.x,v.co.y) for v in o.data.vertices)
        trunk[o.data]=max([hypot(v.co.x,v.co.y) for v in o.data.vertices if v.co.z<.1]+[.15])
def foot(o):
    return Point(*o.location[:2])
def reach(o):return max(o.scale[:2])*mx[o.data]
def clearance(g,objects,rad):
    idx=sh.STRtree(list(sh.get_parts(g)))
    pts=sh.points(np.array([o.location[:2] for o in objects]))
    ii,dist=idx.query_nearest(pts,all_matches=False,return_distance=True)
    vals=[(float(v)-rad(objects[j]),objects[j].name) for j,v in zip(ii[0],dist)]
    return min(vals),[name for d,name in vals if d<-.001]
bc=clearance(site.blocks,trees,reach)
rc=clearance(site.paving,trees,lambda o:max(o.scale[:2])*trunk[o.data])
under=clearance(site.paving,trees,reach)
low=clearance(site.paving,[o for o in plants if 'tree' not in o],reach)
print('CLEAR',[(r[0],len(r[1]),r[1][:2]) for r in (bc,rc,under,low)],flush=True)
def terraincheck(o):
    x,y,h=o.location;return abs(z(x,y)+o['dz']-h)
gerr=max(terraincheck(o) for o in plants)
fac=[]
for o in items:
    x,y,h=o.location;p=Point(x,y);bridge='N6' in o['source']
    surf=z(x,y) if not bridge else max([hit(bv(a),x,y) for a in site.bridges if hit(bv(a),x,y)!=None]+[-100])
    gap=abs(surf-h)
    good=(not site.paving.contains(p) or bridge) and not site.blocks.contains(p) and gap<.035
    fac.append({'设施':o.name,'依据':o['source'],'估算XYZ':unpack(o.location),'支承面偏差m':round(gap,4),'检查':'通过' if good else '复查'})
print('FAC',len(fac),[v for v in fac if v['检查']!='通过'][:4],gerr,flush=True)
wa=bv(site.water);watercheck=[]
for t in np.linspace(0,river.length,ceil(river.length)+1):
    p=river.interpolate(t);h=hit(wa,p.x,p.y);watercheck.append(h is not None and abs(h-site.wz)<.001 and z(p.x,p.y)<h)
bridges=[]
for o in site.bridges:
    deck=bv(o);pts=np.array([v.co[:2] for v in o.data.vertices]);center=(pts.min(0)+pts.max(0))/2
    d=np.linalg.eigh(np.cov(pts.T))[1][:,-1];d=d if d[0]>0 else -d
    a=next(o1 for o1 in s.objects if '护缘' in o1.name and o.name[:3] in o1.name)
    data=a.data.splines[0].points;d=np.array(data[-1].co[:2])-np.array(data[0].co[:2]);d=d/np.linalg.norm(d)
    ds=[]
    for sign in (-1,1):
        p=center+sign*d*26.79
        h=hit(deck,*p)
        road=[hit(bv(j),*p) for j in site.roads if j.get('role')=='road']
        dif=min([abs(v-h) for v in road if v!=None]+[1e3])
        ds.append([round(dif,4),round(h-z(*p),4),round(river.distance(Point(p)),2)])
    pieces=[hit(deck,*(center+d*t)) for t in np.linspace(-26.89,26.89,109)]
    bridges.append(dict(name=o.name,ends=ds,number_sampled=len(pieces),valid=sum(v is not None and v>site.wz for v in pieces)))
print('BRIDGES',bridges,'RIVER',sum(watercheck),len(watercheck),flush=True)


# Compare planting elevations independently to the mesh below each root, including raised planting beds.
pads=[bv(o) for o in s.objects if o.name.startswith(('QS05 | 花池','QS05 | 东门圆形','QS05 | 林下草坪','QS05 | 东门轴线','QS05 | 敬文图书馆前'))]
support={}
for o in plants:
    x,y,h=o.location
    surf=max(v for v in [z(x,y),*[hit(b,x,y) for b in pads]] if v!=None)
    support[o.name]=h-surf
floating=[k for k,v in support.items() if v>.08];buried=[k for k,v in support.items() if v<-.34]
print('SUPPORT',len(floating),len(buried),min(support.values()),max(support.values()),flush=True)
cover=[]
for i in zones:
    layer=Counter(o['kind'] for o in plants if o['zone_id']==i)
    cover.append({'分区':F[i]['name'],'编号':'F%02d'%i,'乔木株数':tcounts[i],'灌木和地被实例':counts[i]-tcounts[i],**{k:layer[k] for k in sorted(set(o['kind'] for o in plants))}})
tab(L/'Vegetation'/'TASK05_zones.csv',cover)
tab(L/'Vegetation'/'TASK05_instances.csv',[dict(模型对象=o.name,形态=o['kind'],分区=F[o['zone_id']]['name'],共享网格=o.data.name,X估算m=round(o.location.x,3),Y估算m=round(o.location.y,3),Z估算m=round(o.location.z,3),模型冠幅上界m=round(2*reach(o),2),模型顶高估算m=round(o.scale.z,3),依据=o['source'],因道路限幅=bool(o.get('reduced_for_road'))) for o in plants])
tab(L/'Street_Furniture'/'TASK05_placements.csv',fac)
tab(L/'Water'/'TASK05_bridges.csv',[{'名称':j['name'],'端点':k+1,'桥面与道路高差m':a,'桥面高于地形m':b,'端点距河轴m':c,'测量范围':'仅模型，实际高程未知'} for j in bridges for k,(a,b,c) in enumerate(j['ends'])])
plaza=[o for o in bpy.data.collections['QS05 · 03 广场与庭院'].objects]
tab(L/'Plazas'/'TASK05_surfaces.csv',[{'分区':o.name,'参考':o['source'],'几何面数':len(o.data.polygons),'精度':'照片和总图估算'} for o in plaza])
counts2=Counter(o['kind'] for o in plants if 'tree' in o)
assets=[dict(类型=k,共享网格变体=catalog[k],主场景实例=tally[k],状态='区域估算' if tally[k] else '样件，待定位',单位='株' if k in counts2 else '实例或丛') for k in catalog]
for o in s.objects:
    if o.type=='MESH' and o.data.name.startswith('QS05') and 'kind' not in o:
        assets.append(dict(类型=o.name,共享网格变体=1,主场景实例=o.get('count',1),状态=o.get('source','估算'),单位='处' if o.get('count') else '组合网格'))
tab(L/'TASK05_assets.csv',assets)
metrics=dict(blender=bpy.app.version_string,protected_objects=len(before),source=base.name,building_records=100,landmarks=7,reopened=[dest.name,master.name,'QS05_Assets.blend'],instances=len(plants),plant_meshes=len(set(o.data.name for o in plants)),tree_count=len(trees),categories=tally,areas=cover,trees_with_road_adjustment=sum(bool(o.get('reduced_for_road')) for o in trees),canopy_building_min_m=bc[0][0],canopy_road_min_m=under[0][0],trunk_road_min_m=rc[0][0],low_road_min_m=low[0][0],canopy_building_flags=bc[1],canopy_road_flags=under[1],trunk_road_flags=rc[1],low_road_flags=low[1],root_error_m=gerr,root_offsets_m=[min(support.values()),max(support.values())],unsupported=floating,deep=buried,river_level_m=site.wz,river_length_m=river.length,axis_pass=sum(watercheck),axis_total=len(watercheck),bridges=bridges,furniture=len(fac),furniture_flags=[v for v in fac if v['检查']!='通过'])
if (tmp/'before.json').exists():
    baseline=json.loads((tmp/'before.json').read_text())
    mismatch=[n for n,v in baseline.items() if not (R/n).exists() or hashlib.sha256((R/n).read_bytes()).hexdigest()!=v]
    print('BASELINE',len(baseline),mismatch[:10],flush=True);assert not mismatch
    metrics['original_hashes']=len(baseline)
if '--geo' not in args:
    files=sorted(O.glob('*.png'));assert len(files)==6;metrics['images']={}
    for i,p in enumerate(files,1):
        raw=p.read_bytes();im=bpy.data.images.load(str(p),check_existing=False)
        assert p.name.startswith('%02d_'%i) and list(im.size)==[1920,1080]
        assert b'cycles.ViewLayer.samples\x0032' in raw
        a=np.empty(1920*1080*4,dtype='f');im.pixels.foreach_get(a)
        assert np.isfinite(a).all() and a.reshape(-1,4)[:,:3].std()>.04
        metrics['images'][p.name]=hashlib.sha256(raw).hexdigest()
        bpy.data.images.remove(im)
(L/'TASK05_validation.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),'utf8')
assert all(tcounts[i]>0 for i in range(1,9)) and max(e[0] for b in bridges for e in b['ends'])<.10
assert all(a['valid']==a['number_sampled'] for a in bridges) and all(watercheck)
assert not metrics['furniture_flags'] and not any(a[1] for a in [bc,rc,under,low])
assert not floating and not buried and gerr<.01
print('TASK05 AUDIT OK')

