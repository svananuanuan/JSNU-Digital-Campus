"""Reopen independent project files, verify against TASK01, render and validate PNGs.
blender -b --factory-startup --python-exit-code 1 -P task02_validate.py -- --render
Use --preview for temporary, low-resolution test renders. No input .blend is saved.
"""
import bpy,sys,csv,json,os,math,tempfile,hashlib,time
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter
root=Path(__file__).resolve().parents[1];model=root/'03_Model';output=root/'08_Renders'/'TASK02'
output.mkdir(exist_ok=True,parents=True)
preview='--preview' in sys.argv
tmp=Path(tempfile.gettempdir())/'QS02_blender';tmp.mkdir(exist_ok=True)
def read(k):return json.loads((root/k).read_text(encoding='utf-8-sig'))
db={b['id']:b for b in read('02_Buildings/building_inventory.json')}
P=read('01_Site/site_plan.json');features={a['id']:a for a in P['features']}
def load(k):
    bpy.ops.wm.open_mainfile(filepath=str(model/('JSNU_Campus_'+k+'.blend')),load_ui=False)
    return next(s for s in bpy.data.scenes if s.get('edition')==k)
def render(s):
    gpu=False
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type='OPTIX';prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=='OPTIX'
            if d.use:gpu=True
    except Exception as e:print(e)
    s.cycles.device='GPU' if gpu else 'CPU'
    s.cycles.samples=4 if preview else 16
    s.render.resolution_percentage=50 if preview else 100
    s.render.use_persistent_data=True
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    for i in range(5):
        s.frame_set(1+10*i)
        assert s.camera.name.startswith('%02d_'%(i+1)),s.camera.name
        s.render.filepath=str((tmp if preview else output)/(s.camera.name+'.png'))
        print('RENDER',s.cycles.device,s.camera.name,flush=True)
        bpy.ops.render.render(write_still=True,scene=s.name)
if preview:
    render(load('Master'))


def tree(o):
    v=[o.matrix_world@a.co for a in o.data.vertices]
    return BVHTree.FromPolygons(v,[list(a.vertices) for a in o.data.polygons],all_triangles=False)
def h(t,x,y):
    co=t.ray_cast(Vector((x,y,420)),Vector((0,0,-1)),1000)[0]
    return -999 if co is None else co.z
def walks(p,step=2):
    for a,b in zip(p,p[1:]):
        n=max(1,math.ceil(math.dist(a,b)/step))
        for i in range(n):yield tuple(x+(y-x)*i/n for x,y in zip(a,b))
    yield tuple(p[-1])
def nonempty(im):
    px=np.empty(im.size[0]*im.size[1]*4,dtype='f')
    im.pixels.foreach_get(px)
    return bool(np.isfinite(px).all() and px.reshape(-1,4)[::37,:3].std()>.04)
def images(s):
    out={}
    for i in range(5):
        s.frame_set(1+10*i)
        file=output/(s.camera.name+'.png')
        if not file.exists():out[file.name]='MISSING';continue
        im=bpy.data.images.load(str(file),check_existing=False)
        out[file.name]=dict(size=list(im.size),image_ok=nonempty(im),sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        bpy.data.images.remove(im)
    return out
def verify():
    audit={'blender':bpy.app.version_string,'projects':{},'tests':{},'warnings':[]}
    tests=audit['tests']
    def check(n,v):tests[n]=bool(v)
    objects={};sets={};ss={}
    for edition in ('Site','Buildings','Master'):
        s=load(edition);obs=list(s.objects)
        bpy.context.view_layer.update()
        objects[edition]={o.name for o in obs}
        a=[o for o in obs if 'building_id' in o];ids=[o['building_id'] for o in a]
        sets[edition]={o['building_id']:list(o.location) for o in a}
        check(edition+' / 库与资源',not bpy.data.libraries and all(im.packed_file or im.source not in ('FILE','TILED') for im in bpy.data.images))
        check(edition+' / 材质',all(o.data.materials and all(m and m.use_nodes for m in o.data.materials) for o in obs if o.type in ('MESH','CURVE')))
        check(edition+' / 所有输入哈希',all(hashlib.sha256((root/k).read_bytes()).hexdigest()==v for k,v in json.loads(s['input_hashes']).items()))
        check(edition+' / 独立对象',len(ids)==len(set(ids))==(0 if edition=='Site' else 100))
        check(edition+' / 原始记录',all(db[o['building_id']]==json.loads(o['record_json']) and o.type=='MESH' and len(o.data.polygons)>0 for o in a))
        check(edition+' / 组织',len(s.collection.children['JSNU_CAMPUS'].children)==12 and len([o for o in obs if o.type=='CAMERA'])==5)
        check(edition+' / 计量',s.unit_settings.scale_length==1 and json.loads(s['frame'])==P['frame'])
        audit['projects'][edition]=dict(objects=len(obs),building_records=len(ids),materials=len(bpy.data.materials),size_bytes=(model/('JSNU_Campus_'+edition+'.blend')).stat().st_size)
        if edition!='Buildings':
            check(edition+' / M06打包',any(im.packed_file and list(im.size)==[3500,2200] for im in bpy.data.images))
        if edition!='Site':
            rev=next(sc for sc in bpy.data.scenes if sc!=s and '待定位' in sc.name)
            check(edition+' / 审阅隔离',len([o for o in rev.objects if 'building_id' in o])==10 and all(o.users_collection[0] and any(c.hide_render and c.hide_viewport for c in o.users_collection) for o in a if o['coord_space']=='REVIEW_ONLY'))
    check('独立工程合并一致',objects['Master']==objects['Site']|objects['Buildings'] and sets['Buildings']==sets['Master'])
    check('校区限定',all(o['campus']=='泉山校区' and not any(t in o.name for t in ('云龙','奎园','贾汪','潘安湖')) for o in a))
    check('状态分组',all(any(c.name.startswith('6 ·' if o['status']=='已确认' else '7 ·') for c in o.users_collection) for o in a))
    counter=Counter(o['status'] for o in a);audit['identities']=dict(counter)
    check('58/42及编号集合',counter=={'已确认':58,'待核实':42} and set(ids)==set(db))
    audit['placement']=dict(Counter(o['position_type'] for o in a))
    check('高度标记',all(o['height_m']=='UNKNOWN' and o['height_m_est']>0 and o['floors']=='UNKNOWN' for o in a))
    orig=[math.dist(o.location.xy,db[o['id']]['center_xy_m_est']) for o in a if db[o['id']]['center_xy_m_est']!='UNKNOWN']
    check('原49个XY保持',len(orig)==49 and max(orig)<.001);audit['xy_error_max_m']=max(orig)
    check('原39个屋面轮廓',sum(b['roof_xy_m_est']!='UNKNOWN' for b in db.values())==39 and all(all(min(math.dist(p,q) for q in json.loads(o['mass_envelope']))<.15 for p in db[o['id']]['roof_xy_m_est']) for o in a if db[o['id']]['roof_xy_m_est']!='UNKNOWN'))
    terrain=next(o for o in obs if 'sample_count' in o)
    dem=next(o for o in obs if o.name.startswith('DEM ·'))
    raw=np.loadtxt(root/'01_Site/terrain.csv',delimiter=',',skiprows=1,usecols=(0,1,2))
    initial=np.array([v.co[:] for v in dem.data.vertices]);initial[:,2]+=dem['datum_m']
    check('12354样本逐点复核',len(initial)==12354 and np.max(abs(initial-raw[np.lexsort((raw[:,0],raw[:,1]))]))<.001)
    terrain_z=np.array([v.co[2] for v in terrain.data.vertices]).reshape(517,847)
    tt=tree(terrain)
    grad=np.hypot(*np.gradient(terrain_z,2.62,2.64))
    delta=terrain_z[1:-1,1:-1]-(terrain_z[:-2,1:-1]+terrain_z[2:,1:-1]+terrain_z[1:-1,:-2]+terrain_z[1:-1,2:])*.25
    audit['terrain']=dict(n=terrain_z.size,z_range=[float(terrain_z.min()),float(terrain_z.max())],origin=h(tt,0,0),max_gradient=float(np.max(grad)),max_neighbor_residual_m=float(np.abs(delta).max()))
    check('地形拓扑、有限值、孤立突变与零点',len(terrain.data.polygons)==516*846 and np.isfinite(terrain_z).all() and np.abs(delta).max()<2 and abs(h(tt,0,0))<.03 and all(f.normal.z>0 for f in terrain.data.polygons))
    floating=[];cut=[];diffs=[]
    for o in a:
        if o['coord_space']=='REVIEW_ONLY':continue
        p=json.loads(o['mass_envelope']);terrainHits=[h(tt,*v) for v in walks(p+p[:1],1.5)]
        foot=min(v.co.z for v in o.data.vertices)+o.location.z
        over=max(terrainHits)-o.location.z;under=foot-min(terrainHits)
        diffs.append([o['id'],round(over,3),round(under,3),round(o.location.z-min(terrainHits),2)])
        if under>.1:floating.append(o['id'])
        if over>.2:cut.append(o['id'])
    audit['grade']=dict(checked=len(diffs),floating=floating,cut=cut,max_exposed_plinth_m=sorted(diffs,key=lambda d:-d[3])[:8])
    check('已落位白模基础与地形',len(diffs)==90 and not floating and not cut)
    bodies={o['id']:tree(o) for o in a if o['coord_space']!='REVIEW_ONLY'}
    collisions=[[k,j] for k,t in bodies.items() for j,v in bodies.items() if j>k and t.overlap(v)]
    audit['body_contacts']=collisions
    check('已落位独立白模网格间无交叠',not collisions)
    audit['trees']=int(next(o['proxy_count'] for o in obs if 'proxy_count' in o))
    check('无非有限坐标',all(np.isfinite(np.array(o.matrix_world)).all() and all(np.isfinite(list(v)).all() for v in o.bound_box) for o in obs))
    rt=[tree(o) for o in obs if o.get('role')=='road'];roadStats={};gaps=[]
    for o in obs:
        if 'road_id' not in o:continue
        i=o['road_id'];line=[list(q.co.xy) for q in o.data.splines[0].points]
        if i<100:check('F%02d / 轴线'%i,max(math.dist(p,q) for p,q in zip(line,features['F%02d'%i]['xy_m_est'],strict=True))<.001)
        bad=0;run=0;maxrun=0;diff=[]
        for x,y in walks(line,1):
            rz=max(h(g,x,y) for g in rt);dh=rz-h(tt,x,y)
            diff.append(dh)
            if dh<-.03:bad+=1;run+=1;maxrun=max(run,maxrun)
            else:run=0
        roadStats[i]=[len(diff),bad,maxrun,round(min(diff),3),round(max(diff),3)]
        if maxrun>2:gaps.append(i)
    audit['road_stats']=roadStats
    audit['road_sample_count']=sum(r[0] for r in roadStats.values())
    audit['points_below_or_missing']=sum(r[1] for r in roadStats.values())
    check('逐米轴线均有路面',not audit['points_below_or_missing'])
    check('实际路面轴线逐米抽样无连续断口',len(roadStats)>=8 and not gaps)
    w=next(o for o in obs if o.name.startswith('F17 |'));wt=tree(w)
    line=features['F17']['xy_m_est']
    d=[h(wt,x,y)-h(tt,x,y) for x,y in walks(line,1)]
    clear=[]
    for i in ('F23','F24'):
        x,y=features[i]['xy_m_est'][0]
        t=tree(next(o for o in obs if o.get('feature')==i and '桥面' in o.name))
        clear.append(h(t,x,y)-h(wt,x,y))
    audit['river']=dict(checks=len(d),depth_range=[min(d),max(d)],bridge_deck_above_water=clear)
    check('河道轴线、槽深及两桥净高差',json.loads(w['axis'])==line and min(d)>1 and max(d)<2.1 and min(clear)>1 and max(clear)<4)
    if '--render' in sys.argv:render(s)
    if '--geometry' not in sys.argv:
        audit['renders']=images(s)
        check('五机位 PNG 正常解码',len(audit['renders'])==5 and all(isinstance(v,dict) and v['size']==[1920,1200] and v['image_ok'] for v in audit['renders'].values()))
    audit['warnings']=['身份只按清单，独栋归属未核','C/D候选占位未测量，U类没有校园坐标','层数、楼高、河宽水深、岸坡与道路宽度为表现估算']
    audit['failed']=[k for k,v in tests.items() if not v]
    (model/'TASK02_validation.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
    print('QA RESULT',len(tests),audit['failed'],audit['terrain'],audit['grade'],audit['river'],flush=True)
    if audit['failed']:raise RuntimeError(audit['failed'])
if not preview:verify()

