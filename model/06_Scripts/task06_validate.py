"""TASK06 | Blender 5.0.1 | run in background on the source project."""
import bpy,os,sys,math,csv,json,hashlib,time,tempfile
from pathlib import Path
from mathutils import Vector as V
from math import sin,cos,pi,radians,atan2
import numpy as np
from collections import Counter
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
R=Path(__file__).resolve().parents[1];D=R/'03_Model';M=R/'05_Materials'/'TASK06';M.mkdir(parents=True,exist_ok=True)
source=D/'Landscape'/'JSNU_Campus_Master.blend';output=D/'JSNU_Campus_TASK06.blend'
tmp=Path(tempfile.gettempdir())/'QS06';tmp.mkdir(exist_ok=True)
def device():
    p=bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX','CUDA','HIP','ONEAPI','METAL'):
        try:
            p.compute_device_type=kind;p.refresh_devices()
            avail=[d for d in p.devices if d.type==kind]
            if avail:
                for d in p.devices:d.use=d.type==kind
                return kind,avail[0].name
        except (TypeError,RuntimeError):pass
    return 'CPU','CPU'
def table(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

import subprocess
O=R/'08_Renders'/'TASK06';O.mkdir(exist_ok=True,parents=True)
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
modes=('DAY','SUNSET','NIGHT')
def read(path):return json.loads(path.read_text('utf-8-sig')) if path.exists() else {}
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
def render():
    bpy.ops.wm.open_mainfile(filepath=str(output),load_ui=False)
    dev,gpu=device()
    test='--preview' in args
    wanted=[int(x) for x in args if x.isdigit()]
    p=M/'render_metrics.json';records=read(p)
    monitor=None;log=tmp/'gpu.csv'
    if not test:
        try:
            log.write_text('')
            if os.name=='nt':
                # WDDM. Flush each sample separately to avoid stdio buffering in nvidia-smi -f.
                cmd="$p=Get-Process -Id "+str(os.getpid())+";while(!$p.HasExited){nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | Add-Content -Encoding ascii -LiteralPath $env:Q6_GPU;Start-Sleep -Milliseconds 410}"
                monitor=subprocess.Popen(['powershell.exe','-NoProfile','-Command',cmd],creationflags=subprocess.CREATE_NO_WINDOW,env=dict(os.environ,Q6_GPU=str(log)))
            else:
                monitor=subprocess.Popen(['nvidia-smi','--query-gpu=memory.used,memory.total','--format=csv,noheader,nounits','-lms','500','-f',str(log)])
            time.sleep(1)
        except OSError:pass
    def usage():
        return [[int(n) for n in row.split(',')] for row in log.read_text().splitlines() if row.count(',')==1 and row.replace(',','').replace(' ','').isdigit()] if monitor and log.exists() else []
    try:
        for mode in modes:
            s=bpy.data.scenes[mode];bpy.context.window.scene=s
            s.cycles.device='GPU' if dev!='CPU' else 'CPU'
            s.render.use_persistent_data=True
            if test:
                s.render.resolution_percentage=30;s.cycles.samples=5;s.cycles.adaptive_min_samples=2
            for marker in sorted(s.timeline_markers,key=lambda x:x.frame):
                i=int(marker.camera.name[:2])
                if wanted and i not in wanted:continue
                s.frame_set(marker.frame);assert s.camera==marker.camera
                path=tmp/f'v{i}.png' if test else O/(s.camera.name+'.png')
                s.render.filepath=str(path)
                a=len(usage());start=time.perf_counter()
                bpy.ops.render.render(write_still=True,scene=s.name)
                sec=round(time.perf_counter()-start,2)
                mem=usage()
                print('SHOT',i,sec,len(mem),flush=True)
                if not test:
                    records[str(i)]=dict(camera=s.camera.name,scene=mode,frame=s.frame_current,seconds=sec,backend=dev,gpu=gpu,baseline=mem[0][0] if mem else None,total=mem[0][1] if mem else None,peak=max((q[0] for q in mem[a:]),default=None),samples=s.cycles.samples,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    save(p,records)
    finally:
        if monitor:monitor.terminate();monitor.wait()
if '--render' in args or '--preview' in args:
    render();sys.exit(0)


def sig(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for buf in iter(lambda:f.read(1024*1024),b''):h.update(buf)
    return h.hexdigest()
def geometry(d,counts=None):
    h=hashlib.sha256()
    if isinstance(d,bpy.types.Mesh):
        for i,(items,k,dim,dt) in enumerate([(d.vertices,'co',3,'f'),(d.loops,'vertex_index',1,'i'),(d.polygons,'loop_start',1,'i'),(d.polygons,'material_index',1,'i')]):
            a=np.empty(len(items)*dim,dt);items.foreach_get(k,a)
            h.update(a[:counts[i]*dim] if counts else a)
    elif isinstance(d,bpy.types.Curve):
        for spline in d.splines:
            h.update(str((spline.type,spline.use_cyclic_u,d.bevel_depth)).encode())
            for pt in spline.points:h.update(np.array(pt.co,'f'))
            for pt in spline.bezier_points:h.update(np.array([pt.co,pt.handle_left,pt.handle_right],'f'))
    return h.hexdigest()
def snapshot(sc,pre=None):
    out={};seen={};sizes={};cols={}
    for c in bpy.data.collections:
        for ob in c.objects:cols.setdefault(ob,[]).append(c.name)
    for o in sc.objects:
        if pre and o.name not in pre[0]:continue
        d=o.data;sha=None
        if o.type in ('MESH','CURVE'):
            if d not in seen:
                if 'zone_id' in o:sizes[d.name]=(len(d.vertices),len(d.loops),len(d.polygons),len(d.polygons))
                seen[d]=geometry(d,pre[1].get(d.name) if pre else None)
            sha=seen[d]
        out[o.name]=(o.type,d.name if d else None,tuple(np.array(o.matrix_basis if o.type=='LIGHT' else o.matrix_world).ravel()),sha,
                     tuple(sorted(cols.get(o,[]))),
                     tuple(str(o.get(k,'')) for k in ('building_id','landmark_id','record_json','zone_id','kind','source','coord_space','estimated','radius_m')),
                     o.hide_render if o.type!='LIGHT' else None)
    return out,sizes
result={}
def audit():
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    src=bpy.context.scene
    before=snapshot(src);owners=set(bpy.data.objects.keys())
    bounds={c.name:c.hide_render for c in bpy.data.collections}
    bpy.ops.wm.open_mainfile(filepath=str(output),load_ui=False)
    day=bpy.data.scenes['DAY'];new=snapshot(day,before)
    differences=[n for n,v in before[0].items() if v!=new[0].get(n)]
    missing=owners-set(bpy.data.objects.keys())
    print('DELTA',len(differences),differences[:8],list(missing)[:4],flush=True)
    if differences:print('CHANGE',[(before[0][n],new[0].get(n)) for n in differences[:1]],flush=True)
    assert not differences and not missing
    assert all(bpy.data.collections[n].hide_render==hidden for n,hidden in bounds.items())
    ids=[o['building_id'] for o in day.objects if 'building_id' in o]
    plants=[o for o in day.objects if 'zone_id' in o];meshes=set(o.data for o in plants)
    assert len(ids)==len(set(ids))==100 and len(plants)==9407 and len(meshes)==34
    mats={m for o in day.objects if o.type=='MESH' for m in o.data.materials}
    assert all(m and m.node_tree and any(n.type=='OUTPUT_MATERIAL' and n.inputs[0].is_linked for n in m.node_tree.nodes) for m in mats)
    lib=M/'QS06_Materials.blend'
    with bpy.data.libraries.load(str(lib)) as (a,b):names=set(a.materials)
    assert names=={m.name for m in mats if 'Q6_family' in m}
    lost=[i.name for i in bpy.data.images if i.source in ('FILE','TILED','MOVIE','SEQUENCE') and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()]
    assert not lost and not bpy.data.libraries[:]
    result.update(version=bpy.app.version_string,original_objects=len(owners),source_scene_objects=len(before[0]),retained=len(new[0]),missing_or_changed=differences,
        source_hash=sig(source),blend_bytes=output.stat().st_size,blend_sha256=sig(output),
        mesh_and_curve_count=sum(v[0] in ('MESH','CURVE') for v in new[0].values()),building_ids=len(ids),
        landmarks=sum('landmark_id' in o for o in day.objects),plant_count=len(plants),shared_meshes=len(meshes),
        canopy_meshes_enriched=sum('QS06_sprays' in m for m in meshes),leaf_faces_added=sum(m.get('QS06_sprays',0) for m in meshes),
        library_materials=len(names),campus_materials=len(mats),missing_images=lost,
        image_nodes=sum(n.type=='TEX_IMAGE' for m in mats for n in m.node_tree.nodes))
    dev,gpu=device();profiles={}
    frames=[]
    for j,key in enumerate((*modes,'DAY')):
        sc=bpy.data.scenes[key];bpy.context.window.scene=sc
        assert bpy.context.scene==sc and bpy.data.collections['JSNU_CAMPUS'] in list(sc.collection.children)
        assert sc.world.name.endswith(key) and sc.compositing_node_group and sc.view_settings.view_transform=='AgX'
        assert abs(sc.view_layers[0]['QS6_night']-dict(DAY=0,SUNSET=.17,NIGHT=1)[key])<1e-5
        assert sc.render.engine=='CYCLES' and sc.cycles.use_denoising and sc.cycles.use_adaptive_sampling and not sc.cycles.use_animated_seed
        for mark in sc.timeline_markers:
            sc.frame_set(mark.frame);assert sc.camera==mark.camera
        lights=Counter(o.data.type for o in sc.objects if o.type=='LIGHT' and not o.hide_render)
        profiles[key]=dict(lights=dict(lights),cameras=len(sc.timeline_markers),EV=round(sc.view_settings.exposure,3))
        if '--quick' in args:continue
        sc.frame_set(1);sc.camera=bpy.data.objects['06_教学楼与林荫道路']
        sc.render.resolution_percentage=20;sc.cycles.samples=5;sc.cycles.adaptive_min_samples=2
        sc.cycles.device='GPU' if dev!='CPU' else 'CPU'
        sc.render.filepath=str(tmp/('switch%d.png'%j))
        bpy.ops.render.render(write_still=True,scene=key)
        im=bpy.data.images.load(sc.render.filepath,check_existing=False)
        a=np.empty(len(im.pixels),'f');im.pixels.foreach_get(a);frames.append(a.reshape(-1,4)[:,:3])
        bpy.data.images.remove(im)
    result.update(switch=profiles)
    if frames:
        dif=[float(np.abs(x-frames[0]).mean()) for x in frames[1:]]
        print('SWITCH',dif,flush=True)
        result.update(same_view_linear_RGB_mean_delta=dif)
        assert min(dif[:2])>.005 and dif[2]<.001
    manifest=read(M/'original_sha256.json') or read(tmp/'before.json')
    if manifest:
        drift=[k for k,v in manifest.items() if not (R/k).is_file() or sig(R/k)!=v]
        print('HASH',len(manifest),drift[:5],flush=True)
        assert not drift
        result.update(unchanged_files=len(manifest))
        if not (M/'original_sha256.json').exists():save(M/'original_sha256.json',manifest)
    if '--quick' not in args:
        metrics=read(M/'render_metrics.json');checks=[]
        assert set(metrics)==set(map(str,range(1,11)))
        for key,row in sorted(metrics.items(),key=lambda t:int(t[0])):
            path=O/(row['camera']+'.png')
            assert sig(path)==row['sha256']
            im=bpy.data.images.load(str(path),check_existing=False)
            assert list(im.size)==[2560,1440]
            pix=np.empty(len(im.pixels),'f');im.pixels.foreach_get(pix)
            pix=pix.reshape(-1,4)[:,:3]
            assert np.isfinite(pix).all() and pix.std()>.01
            white=float(np.mean(pix.min(1)>.99));black=float(np.mean(pix.max(1)<.00031))
            assert white<.05 and black<.08
            checks.append(dict(image=path.name,width=im.size[0],height=im.size[1],near_black=black,near_white=white))
            bpy.data.images.remove(im)
        result.update(images=checks)
    save(tmp/'structure.json' if '--quick' in args else M/'validation.json',result)
    print('AUDIT',result,flush=True)
audit()
