"""Distant canopy envelope. Woodland limits from M06, S03_3, H10. No individual tree positions inferred."""
from core62 import *
from mathutils import noise
def apply():
    rng=np.random.default_rng(2062)
    # Limits at each northing. Preserve the western clearing, south road, eastern campus and pond.
    cuts=[(-445,-1430,-1325),(-400,-1470,-1110),(-360,-1480,-1070),(-300,-1460,-1005),(-230,-1470,-1010),(-180,-1450,-1040),(-140,-1410,-985),(-119,-1370,-883),(-98,-1354,-842),(-36,-1378,-830),(39,-1360,-790),(65,-1480,-756),(120,-1495,-755),(220,-1480,-762),(290,-1390,-816),(314,-1320,-945)]
    cy,west,east=zip(*cuts)
    n=3.2;vs=[];fs=[];idx={};pts={}
    for j in range(242):
        y=-448+n*j
        x1,x2=np.interp(y,cy,west),np.interp(y,cy,east)
        for i in range(max(0,int((x1+1500)/n)-2),int((x2+1500)/n)+3):
            u=-1500+i*n+rng.uniform(-.96,.96);v=y+rng.uniform(-.96,.96)
            p=ground.ray_cast((u,v,250),(0,0,-1))[0]
            if p is None:continue
            gap=min(u-x1,x2-u,314-v,v+445,(hypot((u+1062)*.64,v-251)-42))
            weight=max(0,min(1,(gap+3)/16))
            top=10+6*noise.noise((u*.037,v*.037,2.48))+4*noise.noise((u*.12,v*.12,3.9))+rng.uniform(-1.3,1.3)
            z=p.z-4+weight*max(6,top+4)
            idx[i,j]=len(vs);vs.append((u,v,z));pts[i,j]=weight
            ring=((i-1,j-1),(i,j-1),(i,j),(i-1,j))
            if all(q in idx for q in ring) and any(pts[q]>0 for q in ring):
                fs.append(tuple(idx[q] for q in ring))
    used=sorted(set(i for f in fs for i in f));mapping={j:i for i,j in enumerate(used)}
    me=bpy.data.meshes.new('西山 · 林冠等高包络')
    me.from_pydata([vs[i] for i in used],[],[tuple(mapping[i] for i in f) for f in fs]);me.update();assert not me.validate()
    me.polygons.foreach_set('use_smooth',np.ones(len(fs),dtype=bool))
    material=bpy.data.materials.new('QS62 · 山地林冠');material.use_nodes=True
    nd=material.node_tree;N=nd.nodes.new;link=nd.links.new
    bs=next(o for o in nd.nodes if o.type=='BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value=.88;bs.inputs['Specular IOR Level'].default_value=.18
    pos=N('ShaderNodeNewGeometry');pos.location=(-920,0)
    def tex(scale,y):
        t=N('ShaderNodeTexNoise');t.location=(-700,y)
        link(pos.outputs['Position'],t.inputs['Vector']);t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=5
        return t.outputs[0]
    r=N('ShaderNodeValToRGB');r.location=(-370,310);e=r.color_ramp.elements
    e[0].position=.29;e[0].color=(.008,.026,.009,1);e[1].position=.72;e[1].color=(.14,.204,.041,1)
    e.new(.49).color=(.031,.086,.021,1);link(tex(.099,300),r.inputs[0]);link(r.outputs[0],bs.inputs['Base Color'])
    b=N('ShaderNodeBump');b.location=(-315,-170);b.inputs['Strength'].default_value=.66;b.inputs['Distance'].default_value=.75
    link(tex(1.8,-165),b.inputs['Height']);link(b.outputs[0],bs.inputs['Normal'])
    me.materials.append(material);o=make(top_collection(),'西山 · 远景混合林冠带',me);o['QS62_src']='S03_3 H10 M06 仅林缘轮廓和原地形，树高估算'
    print('Woodland',len(fs),flush=True)
def top_collection():
    return bpy.data.collections['18 | TASK06.2 · 实景重建']
