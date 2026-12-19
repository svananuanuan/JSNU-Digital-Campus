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

bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
s=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0
dev,gpu=device();print('DEVICE',dev,gpu,flush=True)
sites=[o for o in s.objects if o.type=='MESH']
plants=[o for o in sites if 'zone_id' in o]
assert len(plants)==9407 and len([o for o in s.objects if 'building_id' in o])==100
terrain=next(o for o in sites if 'sample_count' in o)
def ground(x,y):return terrain.ray_cast((x,y,300),(0,0,-1))[1].z
# A single material per inherited slot, with no external textures. World distances in metres.
def rgb(h):
    return tuple((a/255)**2.2 for a in bytes.fromhex(h))+(1,)
def value(slot,v):
    if isinstance(v,bpy.types.NodeSocket):nt.links.new(v,slot)
    else:slot.default_value=v
def new(t,params={},**kwargs):
    n=nt.nodes.new(t)
    for k,v in kwargs.items():setattr(n,k,v)
    for k,v in params.items():value(n.inputs[k],v)
    return n
def tidy():
    # Automatically arrange shader graphs in columns for later inspection.
    level={};incoming={}
    for link in nt.links:incoming.setdefault(link.to_node,[]).append(link.from_node)
    def visit(n,d):
        if level.get(n,-1)>=d:return
        level[n]=d
        for v in incoming.get(n,[]):visit(v,d+1)
    for n in nt.nodes:
        if n.type.startswith('OUTPUT'):visit(n,0)
    columns=Counter()
    for n,d in level.items():
        n.location=(-d*265,-columns[d]);n.width=207
        columns[d]+=225+26*len(n.inputs)
def mathop(op,a,b=0,c=None,clamp=False):
    data={0:a,1:b}
    if c!=None:data[2]=c
    return new('ShaderNodeMath',data,operation=op,use_clamp=clamp).outputs[0]
def mul(x,y):return mathop('MULTIPLY',x,y)
def add(x,y):return mathop('ADD',x,y)
def scale(p,f):return new('ShaderNodeVectorMath',{0:p,1:f},operation='MULTIPLY').outputs[0]
def noise(p,f,d=3,r=.56):
    return new('ShaderNodeTexNoise',{0:p,'Scale':f,'Detail':d,'Roughness':r}).outputs[0]
def mix(f,a,b,mode='MIX'):
    return new('ShaderNodeMixRGB',{0:f,1:a,2:b},blend_type=mode).outputs[0]
def tint(c,g):return tuple(min(i*g,1) for i in c[:3])+(1,)
def modulate(c,f,amount):return mix(amount,c,f,'MULTIPLY')
def ramp(x,lo,hi,left,right):
    n=new('ShaderNodeValToRGB',{0:x})
    for a,t,c in zip(n.color_ramp.elements,[lo,hi],[left,right]):a.position=t;a.color=c
    return n.outputs[0]
def attrib(name,domain='GEOMETRY'):
    return new('ShaderNodeAttribute',attribute_type=domain,attribute_name=name).outputs['Fac']
def rampfac(x,m,n):return mathop('MULTIPLY_ADD',x,1/(n-m),-m/(n-m),True)
def bump(h,d,st=.23):
    value(bs.inputs['Normal'],new('ShaderNodeBump',{'Strength':st,'Distance':d,'Height':h}).outputs[0])
def comb(x,y,z):return new('ShaderNodeCombineXYZ',{0:x,1:y,2:z}).outputs[0]
def project(p,norm):
    x,y,z=new('ShaderNodeSeparateXYZ',{0:p}).outputs
    nx,ny,nz=new('ShaderNodeSeparateXYZ',{0:norm}).outputs
    horizontal=mathop('GREATER_THAN',mathop('ABSOLUTE',nz),.72)
    tangent=mathop('SUBTRACT',mul(x,ny),mul(y,nx))
    return mix(horizontal,comb(tangent,z,0),comb(x,y,0))
def masonry(u,w,h,seam,offset):
    n=new('ShaderNodeTexBrick',{0:u,'Scale':1.,'Mortar Size':seam,'Mortar Smooth':.76,'Brick Width':w,'Row Height':h,'Color1':(.94,.94,.94,1),'Color2':(.75,.75,.75,1),'Mortar':(.43,.43,.43,1)},offset=offset,offset_frequency=2)
    return n.outputs[0]
def isglass(n):return any(x in n for x in ('幕墙','反射玻璃'))
# Randomised pane grouping by actual glass polygon. Only affected glass slots are emissive at night.
for me in set(o.data for o in sites):
    slots=[j for j,a in enumerate(me.materials) if isglass(a.name)]
    if not slots:continue
    attr=me.attributes.new('Q6_room','FLOAT','FACE');buf=np.zeros(len(me.polygons),'f')
    for f in me.polygons:
        if f.material_index not in slots:continue
        x,y,z=f.center
        seed=sin(round(x*2)*1.112+round(y*2)*3.823+math.floor(z/2.8)*6.173+len(me.name))*6512.71
        buf[f.index]=seed%1
    attr.data.foreach_set('value',buf)
# Add tuft detail to existing shared plants. Root transforms and normalized crown bounds stay fixed.
rng=np.random.default_rng(61719)
def foliage(me,kind):
    if kind in ('花丛','草丛'):return
    pts=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',pts);pts=pts.reshape(-1,3)
    ids=np.empty(len(me.polygons),'i');me.polygons.foreach_get('material_index',ids)
    bark=next((i for i,m in enumerate(me.materials) if '树皮' in m.name),-1)
    hi=kind in ['庭荫乔木','行道乔木','垂枝树','小乔木','常绿塔形树']
    cap=26700 if hi else 1600 if kind=='林冠' else 760
    select=np.where(ids!=bark)[0];use=rng.choice(select,cap,replace=True)
    center=np.array([me.polygons[i].center[:] for i in use],dtype='f')
    jitter=rng.normal(0,[.049,.049,.017] if hi else [.065,.065,.052],center.shape)
    center+=jitter
    phi=rng.random(cap)*(pi*2);sn=np.sin(phi);cs=np.cos(phi)
    sz=rng.uniform(.013,.04,cap) if hi else rng.uniform(.041,.094,cap)
    a=np.stack((sn,cs,rng.uniform(-.42,.31,cap)),axis=1)*sz[:,None]
    if kind=='垂枝树':a[:,2]-=sz*.82
    b=np.stack((cs*.43,-sn*.43,rng.uniform(-.17,.17,cap)),axis=1)*sz[:,None]
    leaf=np.stack((center-a,center-b,center+a,center+b),axis=1).reshape(-1,3)
    # never exceed TASK05 clearance cylinder
    leaf[:,:2]/=np.maximum(1,np.linalg.norm(leaf[:,:2],axis=1)[:,None]*1.004)
    leaf[:,2]=np.clip(leaf[:,2],.024,.999)
    v=me.vertices;loops=me.loops;polys=me.polygons;nv=len(v);nl=len(loops);nf=len(polys)
    v.add(4*cap);loops.add(4*cap);polys.add(cap)
    v.foreach_set('co',np.concatenate((pts,leaf)).astype('f').ravel())
    ix=np.empty(len(loops),'i');loops.foreach_get('vertex_index',ix);ix[nl:]=np.arange(nv,nv+4*cap);loops.foreach_set('vertex_index',ix)
    starts=np.empty(nf+cap,'i');polys.foreach_get('loop_start',starts);starts[nf:]=np.arange(nl,nl+4*cap,4);polys.foreach_set('loop_start',starts)
    polys.foreach_set('material_index',np.concatenate([ids,ids[use]]).astype('i'))
    polys.foreach_set('use_smooth',np.ones(nf+cap,dtype=bool))
    me.update(calc_edges=True)
    assert not me.validate(verbose=False),me.name
    me['QS06_sprays']=cap
    att=me.attributes.new('Q6_core','FLOAT','FACE')
    att.data.foreach_set('value',np.r_[np.ones(nf),np.zeros(cap)].astype('f'))
for me,kind in {o.data:o['kind'] for o in plants}.items():foliage(me,kind)
print('LEAVES OK',flush=True)


# Palette based on P00, P06, P19, P21, P40, W1, W4 and W9. Values are look-development choices.
palette={'灰色道路':'636564','步道':'AAA49B','岸线和路缘':'A79F92','广场石材':'B4AFA5','清水混凝土':'999790',
 '跑道':'B66050','球场':'528781','场地草坪':'598242','细叶草坪':'739442','叶簇00':'294227','叶簇01':'38552B',
 '叶簇02':'456028','叶簇03':'50732E','叶簇04':'698737','叶簇05':'829A3C','叶簇07':'2D503C','叶簇11':'893834',
 '象牙白石材':'D9C7A5','灰白抹灰':'DEDCD0','浅砂岩':'CDB69A','暖色花岗岩':'CEB28F','水磨石':'AAA69C',
 '磨光黑花岗岩':'26282B','青灰花岗岩':'808384','钟楼陶土红':'A65138','暗红陶板':'8F4535','赭色面砖':'9D543D',
 '浅灰防水层':'87847A','深灰屋面':'575554','绿色幕墙':'155A51','淡蓝幕墙':'467889','灰褐树皮':'5C4838',
 '蓝色钟盘':'10447B','金属题字':'E8B461','金属压顶':'5E6566','拉丝钢':'B9BDBA','浅色铝板':'E1E2D9',
 '展示底板':'718253','河岸砌石':'8D877A','浅花岗岩':'D3C9B7','窗洞背衬':'181C20'}
climates={'DAY':0.,'SUNSET':.17,'NIGHT':1.}
legend=[]
def buildmat(mat):
    global nt,bs
    n=mat.name.split(' · ')[-1]
    c=rgb(palette[n]) if n in palette else tuple(mat.diffuse_color)
    mat.diffuse_color=c;mat.use_nodes=True;nt=mat.node_tree;nt.nodes.clear()
    bs=new('ShaderNodeBsdfPrincipled');I=bs.inputs;outputnode=new('ShaderNodeOutputMaterial')
    geo=new('ShaderNodeNewGeometry');p=geo.outputs['Position'];normal=geo.outputs['Normal']
    rnd=new('ShaderNodeObjectInfo').outputs['Random'];basecol=c;rough=.73;metal=0.;sh=bs.outputs[0]
    kind='细石与灰泥';size='细颗粒'
    if '叶簇' in n or '树叶' in n:
        kind='枝叶与花丛';size='同株色差和双面透光'
        rough=.68
        f=add(mul(rnd,.34),mul(noise(p,4.85,3),.66))
        basecol=ramp(f,.12,.86,tint(c,.56),tint(c,1.74))
        bump(noise(scale(p,(2,1,3)),9,2),.008,.21)
        I['Subsurface Weight'].default_value=0
        tr=new('ShaderNodeBsdfTranslucent',{0:mix(.22,basecol,(.183,.255,.085,1),'SCREEN')})
        sh=new('ShaderNodeMixShader',{0:.27,1:sh,2:tr.outputs[0]}).outputs[0]
        I['Specular IOR Level'].default_value=.245
        clump=noise(p,6.8,3)
        # Perforate the original coarse canopy only. Keep twig tips and blades opaque.
        holes=mul(attrib('Q6_core'),mathop('LESS_THAN',clump,.541))
        sh=new('ShaderNodeMixShader',{0:holes,1:sh,2:new('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]
    elif '树皮' in n or '防腐木' in n:
        kind='木质';size='竖向 0.04–0.16 m';rough=.89
        f=noise(scale(p,(1,1,.148)),12,4)
        basecol=ramp(f,.235,.775,tint(c,.41),tint(c,1.74))
        bump(f,.039,.37)
    elif isglass(n):
        kind='窗玻璃';size='每片窗格独立反射与亮窗遮罩'
        if '反射玻璃' in n:c=rgb(['26404C','1E323D','455860','293E40','394C54','1C292A'][int(n[-1])])
        glassid=attrib('Q6_room');frac=attrib('QS6_night','VIEW_LAYER')
        basecol=mix(glassid,tint(c,.61),tint(c,1.41))
        rough=add(.074,mul(glassid,.094));metal=.12
        I['Coat Weight'].default_value=.49;I['Coat Roughness'].default_value=.058
        I['Transmission Weight'].default_value=.31;I['IOR'].default_value=1.49
        bump(noise(p,.52,2),.012,.085)
        lit=mathop('GREATER_THAN',glassid,.703)
        # Per-room colour temperatures. Use the view-layer gain for all linked instances.
        value(I['Emission Color'],mix(mathop('GREATER_THAN',glassid,.88),rgb('FFD29A'),rgb('FFF5DF')))
        value(I['Emission Strength'],mul(mul(lit,frac),add(.06,mul(noise(p,.54),mul(glassid,.93)))))
    elif '波纹' in n:
        kind='河水';size='0.10–1.5 m 双向波纹'
        I['IOR'].default_value=1.333;I['Transmission Weight'].default_value=.45
        I['Coat Weight'].default_value=.62;I['Coat Roughness'].default_value=.064
        f=noise(scale(p,(1.35,4.8,1)),2.16,3)
        slow=noise(scale(p,(.51,1.72,1)),1.25,2)
        basecol=mix(noise(p,.05),rgb('123733'),rgb('326563'))
        bump(add(mul(f,.21),slow),.063,.31);rough=add(.046,mul(f,.084))
    elif '灯罩' in n or n in ('蓝色钟盘','金属题字'):
        kind='灯罩与标识';size='暖灯与标识补光'
        value(I['Emission Strength'],mul(attrib('QS6_night','VIEW_LAYER'),8.5 if n=='灯罩' else .42))
        I['Emission Color'].default_value=rgb('FFD298') if n=='灯罩' else c
        rough=.255;metal=.86 if n=='金属题字' else .05
    elif n in ('浅色铝板','拉丝钢','镜面钢','金属压顶','深色窗框','深灰喷涂金属','拉丝金属','朱红烤漆'):
        kind='金属与烤漆';size='0.002–0.015 m'
        metal=.89 if n in ('镜面钢','拉丝钢','拉丝金属','金属压顶') else .29
        rough=add(.126 if n=='镜面钢' else .25,mul(.122,noise(scale(p,(1,1,.09)),74,2)))
        if n in ('拉丝钢','镜面钢','拉丝金属'):I['Anisotropic'].default_value=.32 if 'Anisotropic' in I else 0.
        I['Coat Weight'].default_value=.35 if n=='朱红烤漆' else .12
    elif '绿地与场地' in n or n in ('场地草坪','细叶草坪','花土','展示底板'):
        kind='草地与土壤';size='草簇 0.1 m 和斑驳 8–60 m'
        f=noise(p,.098,5);fine=noise(p,7,3);rough=.92
        cover=ramp(add(mul(f,.75),mul(noise(p,.028),.25)),.18,.76,rgb('334728'),rgb('95A859'))
        if '绿地与场地' in n:
            mask=attrib('M06_canopy')
            strength=rampfac(add(mul(mask,1.78),mul(noise(p,.154),.44)),.15,.78)
            pave=mix(noise(p,.36),rgb('A2967F'),rgb('C7C1B2'))
            x,y,z=new('ShaderNodeSeparateXYZ',{0:p}).outputs
            border=mathop('MINIMUM',mathop('MINIMUM',add(x,2057.9),add(mul(x,-1),173)),mathop('MINIMUM',add(y,882.5),add(mul(y,-1),471.9)))
            edge=rampfac(border,15,115)
            basecol=mix(edge,mix(.52,cover,rgb('777F69')),mix(strength,pave,cover))
            shadow=new('ShaderNodeLightPath').outputs['Is Shadow Ray']
            sh=new('ShaderNodeMixShader',{0:mul(shadow,mathop('SUBTRACT',1,edge)),1:sh,2:new('ShaderNodeBsdfTransparent').outputs[0]}).outputs[0]
        elif n=='展示底板':basecol=mix(.52,cover,rgb('777F69'))
        elif n!='花土':basecol=mix(.64,cover,c)
        basecol=modulate(basecol,fine,.32);bump(fine,.038,.4)
    elif n in ('灰色道路','跑道','球场'):
        kind='沥青与运动面';size='0.02 m 骨料和大尺度磨耗'
        n1=noise(p,.135,5);n2=noise(p,42,3)
        basecol=ramp(n1,.2,.8,tint(c,.56),tint(c,1.49))
        basecol=modulate(basecol,n2,.45);rough=add(.61,mul(n1,.26));bump(n2,.014,.38)
    else:
        fine=noise(p,23,3);wear=noise(p,.43,4)
        # Vertical anisotropic runoff plus material-dependent mortar in a metric projection.
        rain=noise(scale(p,(3.1,3.1,.23)),1.39,4)
        streak=mul(rampfac(rain,.52,.79),rampfac(wear,.26,.65))
        basecol=ramp(wear,.18,.82,tint(c,.84),tint(c,1.086))
        basecol=modulate(basecol,mathop('SUBTRACT',1,streak),.26)
        rough=add(.593,mul(fine,.241))
        stamp=None
        if n in ('赭色面砖','暗红陶板','钟楼陶土红'):
            kind='陶砖与面砖';size='0.24 × 0.07 m'
            stamp=masonry(project(p,normal),.24,.07,.0026,.5)
        if n in ('浅花岗岩','暖色花岗岩','青灰花岗岩','浅砂岩','岸线和路缘','河岸砌石','磨光黑花岗岩','步道','深色铺装','广场石材','广场灰石','水磨石','清水混凝土'):
            w,h=(.87,.31) if n=='河岸砌石' else (1.17,.585) if n in ['浅砂岩','暖色花岗岩','磨光黑花岗岩'] else (.82,.41) if n in ('步道','广场灰石','岸线和路缘') else (1.64,.82)
            kind='铺装与干挂石材';size='%.3f × %.3f m'%(w,h)
            stamp=masonry(project(p,normal),w,h,.0048,.5 if n in ('河岸砌石','步道') else 0)
        if '屋面' in n or '防水' in n:
            kind='屋面';size='1 m 搭缝和水斑'
            stamp=masonry(p,6.6,1,.011,.5);basecol=modulate(basecol,rampfac(noise(p,.245),.22,.67),.31)
        if stamp!=None:
            basecol=modulate(basecol,stamp,.48)
            bump(add(mul(fine,.27),mul(stamp,.61)),.021,.28)
        else:bump(fine,.009,.21)
        if n in ('磨光黑花岗岩','赭红磨光石','暖色拼花'):
            rough=.238;I['Coat Weight'].default_value=.314
    value(I['Base Color'],basecol);value(I['Roughness'],rough);value(I['Metallic'],metal)
    nt.links.new(sh,outputnode.inputs[0]);tidy()
    mat['Q6_family']=kind;mat['Q6_approx']=size
    legend.append({'材质':mat.name,'类别':kind,'尺度或用途_估算':size,'粗糙度':rough if isinstance(rough,float) else '节点变化','金属度':metal,'节点':len(nt.nodes)})
# Neutralise the non-geographic exhibition cut in camera and shadow rays.
cut=next(o for o in sites if '展示切面' in o.name)
mat=bpy.data.materials.new('QS6 · 展示切面淡出');mat.use_nodes=True
nt=mat.node_tree;nt.nodes.clear()
new('ShaderNodeOutputMaterial',{0:new('ShaderNodeBsdfTransparent').outputs[0]});tidy()
cut.data.materials[0]=mat
for mat in sorted({m for o in sites for m in o.data.materials if m},key=lambda m:m.name):
    if mat!=cut.data.materials[0]:buildmat(mat)
table(M/'materials.csv',legend)
print('MATERIALS',len(legend),flush=True)


for a in s.objects:
    if a.type=='LIGHT':a.hide_render=True;a.hide_viewport=True
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
def create(c,n,d,loc):
    a=bpy.data.objects.new(n,d);c.objects.link(a);a.location=loc;return a
def stage(scene,n):
    c=bpy.data.collections.new(n);scene.collection.children.link(c);return c
def light(c,title,loc,kind,energy,col,r=1,direction=None):
    data=bpy.data.lights.new(title,kind);data.energy=energy;data.color=col
    if kind=='SUN':data.angle=r
    if kind in ('POINT','SPOT'):data.shadow_soft_size=r
    if kind=='AREA':data.shape='DISK';data.size=r
    a=create(c,title,data,loc);a['art_estimate']=True
    if direction:a.rotation_euler=V(direction).to_track_quat('-Z','Y').to_euler()
    return a
def sky(sc,c,mode):
    global nt
    day=mode=='DAY';night=mode=='NIGHT'
    elev,az,energy,angle,col,gain={
      'DAY':(40,-44,5.12,.027,(1,.887,.756),.053),
      'SUNSET':(8.3,-162,3.56,.052,(1,.494,.201),.102),
      'NIGHT':(33,-50,.174,.13,(.44,.627,1),.215)}[mode]
    theta=radians(az);h=radians(elev);sun=V((cos(theta)*cos(h),sin(theta)*cos(h),sin(h)))
    light(c,mode+' | 方向光',sun*250,'SUN',energy,col,angle,-sun)
    world=bpy.data.worlds.new('QS6 | '+mode);world.use_nodes=True;sc.world=world;nt=world.node_tree;nt.nodes.clear()
    v=new('ShaderNodeTexCoord').outputs['Generated']
    vz=new('ShaderNodeSeparateXYZ',{0:v}).outputs[2]
    cloudvec=new('ShaderNodeVectorMath',{0:v,3:mathop('DIVIDE',1,add(mathop('MAXIMUM',vz,0),.064))},operation='SCALE').outputs[0]
    cumulus=noise(scale(cloudvec,(1.5,2,1)),.74,7,.606)
    high=noise(scale(cloudvec,(1.7,4.2,1)),1.27,5,.62)
    clouds=mul(rampfac(add(mul(cumulus,.72),mul(high,.28)),.49,.596),rampfac(vz,.01,.19))
    if night:
        skycol=ramp(vz,0,.46,rgb('6682A0'),rgb('122A58'))
        skycol=mix(mul(clouds,.32),skycol,rgb('4F637C'))
    else:
        skytex=new('ShaderNodeTexSky',sky_type='MULTIPLE_SCATTERING')
        skytex.sun_elevation=h;skytex.sun_rotation=theta-pi/2;skytex.sun_disc=False
        skytex.air_density=1.06;skytex.aerosol_density=1.08 if day else 1.75
        skycol=skytex.outputs[0]
        if day:
            skycol=mix(.27,skycol,(.29,.54,1,1),'MULTIPLY')
            cloudlight=mix(high,(6.2,7.3,8.58,1),(14.2,14.15,13.81,1))
        else:
            skycol=mix(.48,skycol,(1,.56,.38,1),'MULTIPLY')
            cloudlight=mix(high,(1.24,.99,1.,1),(5.4,2.76,1.46,1))
        skycol=mix(mul(clouds,.78),skycol,cloudlight)
        # Soft, directional sky glow, with the physical key supplying direct light.
        dot=new('ShaderNodeVectorMath',{0:v,1:tuple(sun)},operation='DOT_PRODUCT').outputs['Value']
        disc=mathop('POWER',mathop('MAXIMUM',dot,0),160 if day else 44)
        skycol=mix(disc,skycol,(4,3.8,3.5,1) if day else (6.9,2.15,.36,1),'ADD')
    bg=new('ShaderNodeBackground',{0:skycol,1:gain})
    new('ShaderNodeOutputWorld',{0:bg.outputs[0]});tidy()
    if mode!='DAY':
        factor=.32 if not night else 1.
        for o in [o for o in sites if o.get('kind') in ('多头灯','步道灯')]:
            multi=o['kind']=='多头灯'
            loc=o.location+V((0,0,4.65 if multi else 3.56))
            light(c,'灯下照明 · '+o.name,loc,'POINT',factor*(365 if multi else 172),(1,.665,.334),.51)
        # Only light existing architectural subjects. No geometry was added to represent fixtures.
        for title,at,target,watts,w in [
          ('钟楼东面',(-44,-13,10),(-69,0,22),4900,8),('钟面',(-58,6,43),(-74,0,45),1250,4),
          ('启',(-194,23,5),(-202,26,4),407,3),('校名石',(53,3,-.33),(47,3,-1.1),316,4),
          ('图书馆',(-15,87,10),(-18,112,14),3100,10),('静远楼',(-215,21,21),(-226,56,12),1670,13),
          ('河东',(-294,32,8),(-267,39,6),1650,10),('教学南面',(-239,-69,9),(-238,-51,8),1120,7)]:
            light(c,'建筑补光 · '+title,at,'AREA',watts*factor,(1,.712,.443),w,V(target)-V(at))
def config(sc,mode):
    sc.name=mode;sc['QS6_Mode']=mode;sc['QS6_night']=climates[mode]
    sc.view_layers[0]['QS6_night']=climates[mode]
    sc['光照依据']='示意日照，非特定日期' if mode=='DAY' else '艺术化估算 · 朝向、时间、亮窗与灯位非实测'
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
    sc.render.engine='CYCLES';sc.render.resolution_percentage=100;sc.render.resolution_x=2560;sc.render.resolution_y=1440
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=24
    cy=sc.cycles;cy.device='CPU' if dev=='CPU' else 'GPU'
    cy.samples=80 if mode=='NIGHT' else 56;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE'
    cy.use_adaptive_sampling=True;cy.adaptive_threshold=.031 if mode=='NIGHT' else .037;cy.adaptive_min_samples=8
    cy.transparent_max_bounces=14;cy.use_animated_seed=False;cy.max_bounces=5;cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.transmission_bounces=3
    cy.caustics_reflective=False;cy.caustics_refractive=False;cy.sample_clamp_indirect=3.8
    cy.use_preview_denoising=True;cy.preview_samples=24
    sc.render.film_transparent=False;sc.render.filepath='//../08_Renders/TASK06/'
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    sc.view_settings.exposure={'DAY':.13,'SUNSET':.61,'NIGHT':1.57}[mode]
    sky(sc,stage(sc,'13 | '+mode+' · 环境光照'),mode)
# All modes reference JSNU_CAMPUS. Separate lamp collections, worlds and view-layer attributes.
scenes={'DAY':s}
for title in ('SUNSET','NIGHT'):
    a=bpy.data.scenes.new(title);a.collection.children.link(bpy.data.collections['JSNU_CAMPUS']);scenes[title]=a
for mode,sc in scenes.items():config(sc,mode)
shots=[
 ('DAY','01_校园整体航拍',(75,-2330,1750),(-816,-184,0),44,0),
 ('DAY','02_东门',(111,-1,4.7),(45,2,4.1),35,.031),
 ('DAY','03_钟楼及启雕塑',(-17,-144,87),(-126,-1,14),38,0),
 ('DAY','04_敬文图书馆',(-7,38,10),(-9,103,13),25,.01),
 ('DAY','05_玉泉河',(-359,-163,6.3),(-334,-42,7.16),35,.029),
 ('DAY','06_教学楼与林荫道路',(-162,-50,3.4),(-164,53,7.5),32,.028),
 ('SUNSET','07_黄昏校园整体',(-1330,-2260,1230),(-886,-191,0),41,0),
 ('SUNSET','08_黄昏标志性建筑',(62,2,-.43),(-57,0,12),26,.027),
 ('NIGHT','09_校园夜景',(-369,-198,22),(-293,-5,13),38,.032),
 ('DAY','10_启雕塑近景',(-191,21,-1.15),(-202,28,3.41),15.2,.005)]
cc=stage(s,'14 | TASK06 · 摄影机')
for sc in list(scenes.values())[1:]:sc.collection.children.link(cc)
for mode,sc in scenes.items():
    lst=[shot for shot in shots if shot[0]==mode];sc.frame_start=1;sc.frame_end=(len(lst)-1)*10+1
    for j,(_,title,eye,focus,f,shift) in enumerate(lst):
        d=bpy.data.cameras.new(title);a=create(cc,title,d,eye)
        a.rotation_euler=(V(focus)-V(eye)).to_track_quat('-Z','Y').to_euler();d.lens=f;d.clip_end=8500;d.clip_start=.13;d.shift_y=shift;d.dof.focus_distance=(V(eye)-V(focus)).length
        sc.timeline_markers.new(title,frame=1+10*j).camera=a
    sc.frame_set(1);sc.camera=cc.objects[lst[0][1]]
def air(sc):
    global nt
    # Distance haze, minimal in near views, with an upper limit at the survey margins.
    sc.view_layers[0].use_pass_z=True
    nt=bpy.data.node_groups.new('QS6 | '+sc.name+' · 空气透视','CompositorNodeTree')
    sc.compositing_node_group=nt
    nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rl=new('CompositorNodeRLayers',scene=sc);rl.layer=sc.view_layers[0].name
    col,strength,limit={'DAY':((.48,.63,.84,1),.000013,.12),'SUNSET':((.35,.188,.13,1),.000021,.18),'NIGHT':((.021,.041,.085,1),.00026,.28)}[sc.name]
    factor=new('ShaderNodeMath',{0:rl.outputs['Depth'],1:strength},operation='MULTIPLY').outputs[0]
    fac=new('ShaderNodeMath',{0:factor,1:limit},operation='MINIMUM').outputs[0]
    mixnode=new('ShaderNodeMix',{0:fac,6:rl.outputs['Image'],7:col},data_type='RGBA')
    out=new('NodeGroupOutput',{0:mixnode.outputs[2]})
    for j,n in enumerate(nt.nodes):n.location=(j*285,0)
    sc.render.use_compositing=True
for sc in scenes.values():air(sc)
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.clip_end=9000;sp.clip_start=.13;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
            sp.region_3d.view_distance=670;sp.region_3d.view_location=(-242,-42,4);sp.region_3d.view_rotation=V((-.51,1,-.84)).to_track_quat('-Z','Y')
table(M/'shots.csv',[{'scene':sc.name,'frame':t.frame,'camera':t.camera.name,'lens_mm':t.camera.data.lens,'EV':round(sc.view_settings.exposure,3)} for sc in scenes.values() for t in sc.timeline_markers])
bpy.context.window.scene=s;bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,copy=True)
bpy.data.libraries.write(str(M/'QS06_Materials.blend'),{m for m in bpy.data.materials if 'Q6_family' in m},fake_user=True,compress=True)
print('TASK06 SAVED',flush=True)

