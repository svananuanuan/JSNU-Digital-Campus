"""Check the door normal against R122 and render both TASK06.2 variants from the road."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from core62 import *
C=O/'Comparison';result={}
for label,path in [('prior',O/'Preview/C05_prior'/NEW.name),('corrected',NEW)]:
    s=load(path);o=roots(s)['C05'];xf=mtx(*o.location,78)
    a=next(m for m in o.children if m.type=='MESH')
    xyz=np.array([tuple(xf.inverted()@a.matrix_world@v.co) for v in a.data.vertices])
    sign=xyz[(abs(xyz[:,0])<3.5)&(xyz[:,2]>5.46)&(xyz[:,2]<6.68)]
    median=float(np.median(sign[:,1]))
    assert (median<-15 if label=='corrected' else median>11),median
    line=next(x for x in s.objects if x.get('road_id')==122)
    pts=[xf.inverted()@line.matrix_world@V(t.co[:3]) for t in line.data.splines[0].points]
    y=next(a.y-a.x*(b.y-a.y)/(b.x-a.x) for a,b in zip(pts,pts[1:]) if a.x*b.x<0 and a.y<0)
    assert -32<y<-29
    if label=='corrected':
        u=xf@V((0,y,100))
        found=[]
        for m in s.objects:
            if m.get('role')=='road':
                g=BVHTree.FromObject(m,bpy.context.evaluated_depsgraph_get())
                t=g.ray_cast(m.matrix_world.inverted()@u,(0,0,-1))[0]
                if t:found.append(m.name)
        assert found
        result.update(road_mesh=found,street_axis=list((xf@V((0,y,0))).xy),distance_from_landing_m=round(-y-17,2))
    result[label]=dict(sign_local_y=round(median,2),street_local_y=round(y,2))
    print('ROAD CHECK',result,flush=True)
    p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='OPTIX';p.refresh_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    s.cycles.device='GPU';s.cycles.samples=18;s.cycles.adaptive_min_samples=5;s.cycles.use_denoising=True
    s.render.resolution_x=1440;s.render.resolution_y=960;s.render.resolution_percentage=100
    s.frame_set(320);c=s.camera
    c.location=xf@V((28,-61,44));c.rotation_euler=(xf@V((0,-11,5))-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.lens=28;s.render.filepath=str(C/('C05_R122_'+label+'.png'));s.render.image_settings.file_format='PNG'
    bpy.ops.render.render(write_still=True,scene=s.name)
    assert s.camera==c
    if label=='corrected':
        with bpy.data.libraries.load(str(A/'QS62_Architecture.blend')) as (src,tgt):
            tgt.collections=[next(n for n in src.collections if n.startswith('C05 · '))]
        lib=tgt.collections[0]
        replica=next(m for m in lib.objects if m.parent)
        assert len(replica.data.vertices)==len(a.data.vertices)
        assert all((x.co-z.co).length<1e-6 for x,z in zip(replica.data.vertices,a.data.vertices))
        result['library_match']=True
save(A/'C05_check.json',result)
