import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from task05_site import *
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
s=load(base);site=Site(s);z=site.z;wz=site.wz
print('AREA',site.paving.area,site.blocks.area,flush=True)


for f in ('Vegetation','Water','Plazas','Street_Furniture','Landscape_Assets'):(L/f).mkdir(exist_ok=True,parents=True)
def col(n,parent):
    a=bpy.data.collections.new(n);parent.children.link(a);return a
land=col('12_LANDSCAPE · TASK05',bpy.data.collections['JSNU_CAMPUS'])
veg,wat,plaza,street,cam=[col('QS05 · '+n,land) for n in ('01 植被与地被','02 玉泉河与桥岸','03 广场与庭院','04 公共设施','05 摄影机')]
clusters={i:col('QS05 · F%02d '%i+F[i]['name'],veg) for i in zones}
def obj(c,n,d,p=(0,0,0)):
    o=bpy.data.objects.new(n,d);c.objects.link(o);o.location=p;return o
def color(h):return (*(pow(c/255,2.2) for c in bytes.fromhex(h)),1)
def mat(n,h,rough=.64,metal=0,sc=0,depth=0,light=.0):
    a=bpy.data.materials.new('Q5 · '+n);a.use_nodes=True;a.diffuse_color=color(h)
    nt=a.node_tree;N=nt.nodes.new;link=nt.links.new;bs=next(v for v in nt.nodes if v.type=='BSDF_PRINCIPLED');i=bs.inputs
    i['Base Color'].default_value=color(h);i['Roughness'].default_value=rough;i['Metallic'].default_value=metal
    if light:i['Emission Color'].default_value=color(h);i['Emission Strength'].default_value=light
    if sc:
        v=N('ShaderNodeTexCoord');ns=N('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=sc;ns.inputs['Detail'].default_value=3
        link(v.outputs['Object'],ns.inputs[0])
        mul=N('ShaderNodeValToRGB')
        for a0,g in zip(mul.color_ramp.elements,[.51,1.35]):a0.color=tuple(x*g for x in color(h)[:3])+(1,)
        link(ns.outputs[0],mul.inputs[0]);link(mul.outputs[0],i['Base Color'])
        if depth:
            b=N('ShaderNodeBump');b.inputs['Strength'].default_value=.32;b.inputs['Distance'].default_value=depth
            link(ns.outputs[0],b.inputs['Height']);link(b.outputs[0],i['Normal'])
    return a
stone=mat('河岸砌石','948578',.72,0,7,.074)
pale=mat('浅花岗岩','DED5C1',.56,0,19,.022)
con=mat('清水混凝土','AAA598',.75,0,8,.025)
paver=mat('广场灰石','C4C3BA',.56,0,12,.011)
graph=mat('深色铺装','566067',.54,0,16,.01)
pink=mat('赭红磨光石','954F41',.28,0,14,.005)
pink2=mat('暖色拼花','B87958',.29,0,10,.006)
steel=mat('拉丝金属','717979',.34,.72)
bronze=mat('深灰喷涂金属','273B40',.46,.54)
wood=mat('防腐木','97613B',.57,0,5,.013)
opal=mat('灯罩','FFF1CA',.23,light=.22)
grass=mat('细叶草坪','779948',.87,0,3.4,.034)
bark=mat('灰褐树皮','5D4935',.9,0,7,.024)
leaves=[mat('叶簇%02d'%i,h,.81,light=.079) for i,h in enumerate('203F28 34572B 4A6C30 567B31 73933A 88A446 48642C 2C5138 668545 517C49 839E51 8B3E33 C8554B DCA646 F0D2A1'.split())]
water=mat('玉泉河 · 波纹反射','2D6262',.117,.22,1.62,.039)
nt=water.node_tree;bs=next(a for a in nt.nodes if a.type=='BSDF_PRINCIPLED')
bs.inputs['IOR'].default_value=1.333;bs.inputs['Coat Weight'].default_value=.61;bs.inputs['Coat Roughness'].default_value=.075
bs.inputs['Transmission Weight'].default_value=.09
noise=next(a for a in nt.nodes if a.type=='TEX_NOISE')
mapping=nt.nodes.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.inputs[1].default_value=(.84,3.45,1)
nt.links.new(next(a for a in nt.nodes if a.type=='TEX_COORD').outputs['Object'],mapping.inputs[0]);nt.links.new(mapping.outputs[0],noise.inputs[0])
site.water.data.materials[0]=water
# Use the original M06 canopy attribute for the base material without changing any original vertex.
soil=site.tm.data.materials[0].copy();site.tm.data.materials[0]=soil;soil.name='Q5 · M06 绿地与场地'
nt=soil.node_tree;mix=next(a for a in nt.nodes if a.type=='MIX_RGB')
mix.inputs[1].default_value=color('B9B19C');mix.inputs[2].default_value=color('547433')
mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.use_clamp=True;mul.inputs[1].default_value=1.81
nt.links.new(next(a for a in nt.nodes if a.type=='ATTRIBUTE').outputs['Fac'],mul.inputs[0]);nt.links.new(mul.outputs[0],mix.inputs[0])
for a in s.objects:
    if 'proxy_count' in a or ('护缘' in a.name and '桥' in a.name) or a.name.startswith(('环形铺装','中心铺装')):
        a.hide_render=True;a.hide_viewport=True
class Kit:
    def __init__(self):self.v=[];self.f=[];self.d=[]
    def geo(self,v,f,m):
        j=len(self.v);self.v.extend(v);self.f.extend(tuple(j+i for i in t) for t in f);self.d.extend([m]*len(f))
    def loft(self,rings,m,cap=True,closed=True):
        n=len(rings[0]);last=n*(len(rings)-1)
        faces=[(i+l,i+(l+1)%n,i+(l+1)%n+n,i+l+n) for i in range(0,last,n) for l in range(n if closed else n-1)]
        if cap:faces.extend([tuple(reversed(range(n))),tuple(range(last,last+n))])
        self.geo(sum(rings,[]),faces,m)
    def box(self,x,y,z,w,d,h,m,a=0):
        c=cos(a);ss=sin(a)
        self.loft([[(x+i*w*c-j*d*ss,y+i*w*ss+j*d*c,z+k*h) for i,j in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]] for k in [-.5,.5]],m)
    def tube(self,p,q,r,m,n=7,tip=None):
        p,q=V(p),V(q);ax=(q-p).normalized();a=ax.orthogonal().normalized();b=ax.cross(a)
        line=[a*cos(2*pi*i/n)+b*sin(2*pi*i/n) for i in range(n)]
        self.loft([[tuple(x+t*h) for t in line] for x,h in [(p,r),(q,r if tip==None else tip)]],m)
    def orb(self,p,r,h,m,n=8):
        self.loft([[(p[0]+r*sf*cos(2*pi*j/n),p[1]+r*sf*sin(2*pi*j/n),p[2]+dh*h) for j in range(n)] for sf,dh in [(.29,-1),(.85,-.61),(1,.14),(.69,.77),(.22,1)]],m)
    def mesh(self,name):
        me=bpy.data.meshes.new('QS05 · '+name);me.from_pydata(self.v,[],self.f);me.update()
        table=dict.fromkeys(self.d)
        for i,m in enumerate(table):me.materials.append(m);table[m]=i
        me.polygons.foreach_set('material_index',[table[m] for m in self.d])
        return me
    def emit(self,c,n,source):
        o=obj(c,'QS05 | '+n,self.mesh(n));o['source']=source;o['estimated']=True;return o
def deck(b,g,delta,m,step=2.0):
    if g.is_empty or g.area<.0001:return
    x,y,u,v=g.bounds
    l,r=np.meshgrid(np.arange(x-.01,u+.02,step),np.arange(y-.01,v+.02,step))
    t=sh.box(l.ravel(),r.ravel(),l.ravel()+step,r.ravel()+step)
    t=sh.get_parts(sh.intersection(t,g));t=t[sh.get_type_id(t)==3]
    tris=sh.get_coordinates(sh.constrained_delaunay_triangles(t)).reshape(-1,4,2)[:,:3,:]
    dif=tris[:,1:]-tris[:,0:1];flip=dif[:,0,0]*dif[:,1,1]<dif[:,0,1]*dif[:,1,0];tris[flip]=tris[flip,::-1,:]
    v,idx=np.unique(tris.reshape(-1,2).round(4),axis=0,return_inverse=True)
    f=idx.reshape(-1,3);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
    b.geo([(x,y,z(x,y)+delta) for x,y in v],f,m)
def border(b,shape,lo,hi,m,step=1.6):
    for a in sh.get_parts(shape):
        if a.geom_type!='Polygon':continue
        for ring in [a.exterior,*a.interiors]:
            pts=list(ring.segmentize(step).coords)[:-1]
            b.loft([[(x,y,z(x,y)+dz) for x,y in pts] for dz in (lo,hi)],m,False)
def bed(b,g,h,m=grass):
    if g.is_empty:return
    deck(b,g,h,con);border(b,g,-.06,h,stone)
    deck(b,g.buffer(-.18),h+.021,m)


rng=random.Random(54122);u=rng.uniform;choice=rng.choice
assets={}
def leafcloud(b,x,y,v,r,h,pal,rich):
    # Irregular core plus sprays of leaves. No alpha textures or billboard planes.
    n=7 if rich else 5;turn=u(0,6)
    b.loft([[(x+cos(turn+2*pi*i/n)*r*sf*u(.67,1.22),y+sin(turn+2*pi*i/n)*r*sf*u(.67,1.22),v+h*(dz+u(-.16,.16))) for i in range(n)] for sf,dz in [( .48,-.84),(1,-.28),(.89,.4),(.37,.88)]],choice(pal[:3]))
    for j in range(21 if rich else 5):
        a=j*2.4+turn;dz=u(-.9,1);rr=u(.87,1.18)*sqrt(1-.78*dz*dz)
        p=V((x+cos(a)*rr*r,y+sin(a)*rr*r,v+h*dz))
        l=V((cos(a),sin(a),u(-.92,1.12)))*r*u(.17,.36);d=V((-sin(a),cos(a),u(-.44,.44)))*r*u(.081,.184)
        b.geo([p-l,p-d,p+l,p+d,p+V((0,0,.11*h))],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],choice(pal))
def plantasset(kind,variant):
    b=Kit();rich=kind!='林冠'
    pal=[leaves[j] for j in {'行道乔木':[1,2,3,4,8],'庭荫乔木':[0,1,6,2,3],'林冠':[1,2,6,0,8],'垂枝树':[6,3,8,4,5],'常绿塔形树':[0,7,1,7],'小乔木':[3,4,8,9,10],'灌木':[1,2,3,6,4],'红叶灌木':[11,11,6,11],'花丛':[2,3,4,8],'草丛':[2,3,8,4]}[kind]]
    if variant%2:pal=pal[1:]+pal[:1]
    shrub=kind in ['灌木','红叶灌木','花丛','草丛']
    if shrub:
        if kind in ['草丛','花丛']:
            for j in range(72):
                a=u(0,6.28);r=u(0,.61);x=r*cos(a);y=r*sin(a)
                b.geo([(x-.048*sin(a),y+.048*cos(a),-.04),(x+.048*sin(a),y-.048*cos(a),-.04),(x+.31*cos(a),y+.31*sin(a),u(.4,.91))],[(0,1,2)],choice(pal))
            if kind=='花丛':
                for j in range(22):
                    a=u(0,6.28);r=u(.06,.74);b.orb((r*cos(a),r*sin(a),u(.61,.93)),.083,.062,leaves[12+variant%3],5)
        else:
            for j in range(15):
                r=u(.07,.6);a=j*2.4;leafcloud(b,cos(a)*r,sin(a)*r,.63-r*.38,.394,.43,pal,True)
    else:
        pine=kind=='常绿塔形树';willow=kind=='垂枝树'
        trunk=[(0,0,-.04),(.018,-.027,.26),(-.018,.03,.46),(.083,.05,.7),(.04,.11,.96)]
        for j in range(4):b.tube(trunk[j],trunk[j+1],.066-.013*j,bark,8,.054-.013*j)
        N=83 if pine else 23 if rich else 14
        for j in range(N):
            t=j/N;a=j*2.399+u(-.27,.27);dx=cos(a);dy=sin(a)
            level=.18+.79*t if pine else (.46 if kind=='行道乔木' else .38)+(.434 if kind=='行道乔木' else .492)*t
            rad=(1-t)**.79*u(.56,.82) if pine else u(.46,.81)*sqrt(max(.011,1-(1.75*t-.72)**2))
            if willow: level-=.13
            start=V((.01,.01,max(.145,level-(.047 if pine else .198))))
            mid=V((rad*.6*dx,rad*.6*dy,level-u(.015,.088)));end=V((rad*dx,rad*dy,level))
            b.tube(start,mid,.013 if pine else .025,bark,5,.009 if pine else .016)
            b.tube(mid,end,.011 if pine else .016,bark,5,.005)
            for j2 in range(3 if pine else 7 if rich else 4):
                a2=j2*2.4+a;dr=u(.04,.24) if not pine else u(.01,.13)
                p=mid.lerp(end,u(.1,1.23))+V((cos(a2)*dr,sin(a2)*dr,u(-.043,.069)))
                if rich and not pine:b.tube(mid,p,.007,bark,4,.002)
                scale=u(.13,.23) if not pine else u(.093,.216)*(1-.64*t)
                leafcloud(b,*p,scale,scale*(.34 if pine else .53),pal,rich and not pine)
                if willow and j2%2==0:
                    l=u(.18,.375);rr=u(.027,.08)
                    for v in range(3):
                        o=p+V((dx*rr*v,dy*rr*v,-v*l/3))
                        leafcloud(b,*o,rr,l*.38,pal,False)
    me=b.mesh(kind+' '+str(variant))
    maxr=max(hypot(v.co.x,v.co.y) for v in me.vertices);mh=max(v.co.z for v in me.vertices)
    for v in me.vertices:v.co.x/=maxr;v.co.y/=maxr;v.co.z/=mh
    me.update();assets.setdefault(kind,[]).append(me)
for t,mn in zip('行道乔木 庭荫乔木 林冠 小乔木 垂枝树 常绿塔形树 灌木 红叶灌木 花丛 草丛'.split(),[4,4,5,4,4,3,3,2,3,2]):
    for j in range(mn):plantasset(t,j)
print('NURSERY',flush=True)
# Site furniture supported by photographic evidence. Other generic samples stay outside geography.
def fixture(kind,b):
    me=b.mesh(kind);assets[kind]=[me]
b=Kit();b.tube((0,0,-.21),(0,0,4.94),.093,bronze,12,.056)
for h,r,d in [(.14,.19,.31),(.51,.125,.49),(4.32,.108,.14),(4.87,.12,.17)]:b.tube((0,0,h-d/2),(0,0,h+d/2),r,steel,12)
for j in range(5):
    x=.43*cos(j*pi/2) if j<4 else 0;y=.43*sin(j*pi/2) if j<4 else 0;h=4.89 if j<4 else 5.22
    b.tube((0,0,4.35),(x,y,h),.036,bronze);b.orb((x,y,h+.15),.156,.21,opal)
    b.tube((x,y,h-.052),(x,y,h+.02),.116,bronze)
fixture('多头灯',b)
b=Kit();b.tube((0,0,-.2),(0,0,3.84),.065,bronze,10,.044);b.tube((0,0,3.56),(0,0,3.88),.09,opal,12,.285);b.tube((0,0,3.88),(0,0,3.97),.297,bronze,16,.134)
fixture('步道灯',b)
b=Kit();b.box(0,0,.47,.76,.442,1,steel);b.box(0,0,.982,.803,.48,.083,graph)
for sign in [-1,1]:
    b.box(sign*.185,-.223,.786,.294,.022,.139,bronze);b.box(sign*.185,-.223,.338,.29,.022,.571,graph)
fixture('分类箱',b)
b=Kit()
for y in (-.18,0,.18):b.box(0,y,.45,1.78,.148,.067,wood)
for h in (.68,.84):b.box(0,.235,h,1.78,.063,.123,wood)
for x in (-.71,.71):
    for y in (-.18,.18):b.box(x,y,.19,.08,.08,.46,bronze)
    b.box(x,.29,.63,.065,.062,.67,bronze);b.box(x,0,.392,.092,.65,.072,bronze)
fixture('长椅',b)
b=Kit()
for i in range(5):
    x=i*.65-1.3
    for y in (-.41,.41):b.tube((x,y,-.05),(x,y,.74),.029,steel)
    b.tube((x,-.41,.74),(x,.41,.74),.029,steel)
fixture('自行车架',b)
b=Kit();b.box(0,0,1.38,.091,.091,2.88,bronze)
for j in range(3):b.box((-1)**j*.337,0,2.09+.244*j,1.144,.123,.203,graph)
fixture('方向牌',b)
b=Kit();b.orb((0,0,.4),1.26,.8,stone,9)
fixture('景观石',b)
for v in assets['景观石'][0].vertices:v.co.x*=u(.9,1.4);v.co.y*=u(.5,.86);v.co.z+=u(-.148,.144)
b=Kit()
for i in range(4):b.box(0,i*.39,.079*(i+1),3,.39,.158*(i+1),con)
fixture('石阶样段',b)
def furniture(k,x,y,h=0,rot=0,src='P06 W4',basez=None):
    o=obj(street,'Q5 | '+k,assets[k][0],(x,y,z(x,y)+h if basez is None else basez))
    o.rotation_euler.z=rot;o['kind']=k;o['source']=src;o['estimated']=True
    return o


occupied=defaultdict(list);trees=[];furn=[];lawnpolys=[]
def mark(k,x,y,rot,source):
    if site.blocks.distance(Point(x,y))>1.1 and site.paving.distance(Point(x,y))>.83:
        furniture(k,x,y,rot=rot,src=source);furn.append(Point(x,y).buffer(.79))
def plant(k,x,y,r,h,src,dz=0,tree=False):
    i=zone(x,y)
    o=obj(clusters[i],'F%02d · '%i+k,choice(assets[k]),(x,y,z(x,y)+dz))
    o.scale=(r,r*u(.81,1),h);o.rotation_euler.z=u(0,6.28);o['kind']=k;o['radius_m']=r;o['zone_id']=i;o['source']=src;o['estimated']=True;o['dz']=dz
    if tree:o['tree']=True;trees.append(o)
    return o
def circle(p,r):return Point(p).buffer(r,quad_segs=44)
def arc(p,a,d,r0,r1):
    t=np.linspace(a,d,32)
    return Polygon([(p[0]+r*cos(j),p[1]+r*sin(j)) for r,seq in [(r0,t),(r1,t[::-1])] for j in seq])
def tiles(b,g,h,pitch=1.5):
    deck(b,g,h,paver)
    x,y,r,t=g.bounds
    strips=unary_union([box(x,j,r,j+.021) for j in np.arange(y,t,pitch)]+[box(i,y,i+.021,t) for i in np.arange(x,r,pitch)])
    deck(b,g.intersection(strips),h+.012,graph,2.9)
# Vertical kerb faces bridge the existing exposed pavement edges to ground. Keep XY and road mesh intact.
b=Kit()
verge=next(o for o in site.s.objects if o.get('role')=='verge')
me=verge.data
ei=np.empty(len(me.loops),'i');me.loops.foreach_get('edge_index',ei)
for index in np.flatnonzero(np.bincount(ei,minlength=len(me.edges))==1):
    p,q=(me.vertices[j].co.copy() for j in me.edges[int(index)].vertices)
    if (p-q).length<.008:continue
    zp=z(p.x,p.y);zq=z(q.x,q.y)
    if zp is None or zq is None:continue
    b.geo([p,q,(q.x,q.y,zq-.06),(p.x,p.y,zp-.06)],[(0,1,2,3)],con)
b.emit(street,'路缘与地形接缝','TASK02 步行路缘 · 原位收边')
# Round forecourt, spoke paving, separate stone lips and four inset planting sectors.
b=Kit();a=(0,0);square=circle(a,32)
tiles(b,square,.33,1.68);border(b,square,.14,.33,con)
for radius,w,material in [(9.67,1.04,graph),(11.18,.28,graph),(18.88,.51,graph),(26.02,.65,graph),(31.7,.23,con)]:
    deck(b,circle(a,radius+w/2).difference(circle(a,radius-w/2)),.361,material)
deck(b,circle(a,10.85),.353,pink)
for r in [2.8,6.8,8.36,9.62,10.22]:deck(b,circle(a,r+.13).difference(circle(a,r-.13)),.373,graph)
for j in range(16):
    ang=j*pi/8
    poly=Polygon([(r*cos(ang+v),r*sin(ang+v)) for r,v in [(.47,0),(4.42,.176),(8.34,0),(4.42,-.176)]])
    deck(b,poly,.368,pink2 if j%2 else graph)
    for rr in [8.35,10.21]:
        for t in np.linspace(ang,ang+pi/8,8,endpoint=False):
            x,y=rr*cos(t),rr*sin(t);b.box(x,y,z(x,y)+.378,.242,.045,.015,steel,t)
islands=[]
for i in range(4):
    r=arc(a,i*pi/2+.33,(i+1)*pi/2-.33,19.6,25.5)
    r=r.difference(site.roadsafe.buffer(.22))
    if r.area<5:continue
    bed(b,r,.588);islands.append(r)
    for t in np.linspace(i*pi/2+.36,(i+1)*pi/2-.36,21):
        x,y=24.78*cos(t),24.78*sin(t)
        if r.contains(Point(x,y)):plant('草丛',x,y,.48,u(.13,.23),'W2 W8',.60)
b.emit(plaza,'东门圆形广场 · 拼花与弧形绿岛','F22 W1 W2 W4 W8')
b=Kit();ctr=xy(25)[0];pl=circle(ctr,24)
tiles(b,pl,.33,2.4);border(b,pl,.1,.33,con)
for r in (7,17,22.7):deck(b,circle(ctr,r+.3).difference(circle(ctr,r-.3)),.354,graph)
b.emit(plaza,'西区环形广场 · 同心石带','F25 M06')
b=Kit()
# Front square connector paving and the courtyard aligned on the earlier F26 candidate.
for patch in [box(-62,-11,-30,12),box(30,-12,48,12),box(-227,-6,-181,44)]:
    q=patch.difference(square.buffer(.09)).difference(site.blocks.buffer(.17)).difference(site.roadsafe.buffer(.13))
    tiles(b,q,.139,1.85)
court=box(-222,-3,-183,43)
for line in [[(-223,5),(-184,44)],[(-222,46),(-182,6)]]:
    deck(b,LineString(line).buffer(1.06).intersection(court).difference(site.blocks.buffer(.29)).difference(site.roadsafe.buffer(.4)),.157,graph)
b.emit(plaza,'东门轴线与启雕塑庭院铺装','W7 W9 P21 W2')
for x,y in [(35,15),(35,-15),(-29,27),(-29,-26),(-51,10),(-51,-11)]:mark('多头灯',x,y,0,'W4 P06 V4')
for x,y in [(35,13),(35,-13)]:mark('分类箱',x,y,-pi/2,'P06 P40 · 箱型待核')
for x,y in [(-179,20),(-178,42),(-215,47),(-215,-2)]:mark('步道灯',x,y,0,'W3 W7')
# Library forecourt approach. Keep the F11/R104 crossing and all steps clear.
b=Kit()
g=box(-27,65,2,99).difference(site.roadsafe.buffer(.06)).difference(site.blocks.buffer(.18))
tiles(b,g,.115,1.74);border(b,g,-.035,.115,con)
b.emit(plaza,'敬文图书馆前石材步行面','W1 W2 P40')
# Preserve existing river XY and Z. Dress its actual outline without narrowing the water surface.
b=Kit();shore=list(lake.segmentize(1.95).exterior.coords)
for (x,y),(r,t) in zip(shore,shore[1:]):
    if hypot(x-r,y-t)<.012:continue
    h1=max(wz+.41,min(wz+1.35,z(x,y)+.63));h2=max(wz+.41,min(wz+1.35,z(r,t)+.63))
    b.loft([[(x,y,wz-1.23),(r,t,wz-1.23)],[(x,y,h1),(r,t,h2)]],stone,False,False)
    b.tube((x,y,h1),(r,t,h2),.149,pale,8)
    b.tube((x,y,wz+.134),(r,t,wz+.134),.061,stone)
    b.tube((x,y,wz),(x,y,h1),.015,graph,5)
    # Tie wall back into the existing bank above the waterline.
    def rear(x,y):
        v=river.interpolate(river.project(Point(x,y)));a=x+(x-v.x)*.161;c=y+(y-v.y)*.161
        return a,c,z(a,c)+.04
    b.geo([(x,y,h1),(r,t,h2),rear(r,t),rear(x,y)],[(3,2,1,0)],stone)
b.emit(wat,'F17 · 沿岸石砌墙和压顶','P00 P03 N6 W9')
def along(t,dist=0):
    t=max(0,min(t,river.length));x,y=river.interpolate(t).coords[0];a=river.interpolate(max(0,t-.26));d=river.interpolate(min(river.length,t+.26))
    phi=atan2(d.y-a.y,d.x-a.x)
    return (x-dist*sin(phi),y+dist*cos(phi))
pathlines=[]
for side in [1,-1]:
    line=LineString([along(t,side*(24.7+1.22*sin(.067*t)+.59*sin(.13*t))) for t in np.arange(6,river.length-6,1.5)])
    line=line.intersection(river.buffer(33).difference(lake.buffer(3.1)))
    pathlines.append(line)
path=unary_union(pathlines).buffer(1.12,quad_segs=5).difference(site.blocks.buffer(.88)).difference(site.paving.buffer(.024))
b=Kit();deck(b,path,.132,con,1.54);deck(b,path.buffer(-.17),.149,pale,1.54)
for line in pathlines:
    for item in sh.get_parts(line):
        for t in np.arange(0,item.length,1.16):
            a=item.interpolate(t);c=item.interpolate(t+.1)
            if not path.contains(a):continue
            phi=atan2(c.y-a.y,c.x-a.x)
            for j in range(-1,2):
                x,y=a.x-j*.44*sin(phi),a.y+j*.44*cos(phi)
                if path.contains(Point(x,y)):b.box(x,y,z(x,y)+.158,.279,.279,.025,stone if j else graph,phi+pi/4)
b.emit(wat,'滨水步行带 · 镶拼石径','P03 W9 · 示意路径')
for bid,bridge in enumerate(site.bridges,23):
    b=Kit();me=bridge.data;surf=bv(bridge)
    rail=next(a for a in s.objects if '护缘' in a.name and bridge.name[:3] in a.name)
    rr=list(rail.data.splines[0].points);u0,u1=rr[0].co,rr[-1].co;phi=atan2(u1.y-u0.y,u1.x-u0.x)
    C=np.array([v.co[:2] for v in me.vertices]);cx,cy=(C.min(axis=0)+C.max(axis=0))*.5;ww=bridge['estimated_width']*.5
    def point(a,v,h=0):
        x=cx+a*cos(phi)-v*sin(phi);y=cy+a*sin(phi)+v*cos(phi)
        ht=hit(surf,x,y)
        return (x,y,(ht if ht!=None else wz+1.87)+h)
    for sign in [-1,1]:
        for j in range(27):
            a=-26.97+1.998*j;d=a+1.998
            for h in [.24,.81,.98]:b.tube(point(a,sign*(ww-.29),h),point(d,sign*(ww-.29),h),.059 if h>.9 else .041,pale,8)
            for v in np.arange(a+.2,d,.252):
                b.tube(point(v,sign*(ww-.29),.21),point(v,sign*(ww-.29),.85),.028,pale,5)
        for j in range(28):
            x,y,h=point(-26.97+1.998*j,sign*(ww-.29))
            b.box(x,y,h+.5,.202,.202,1.17,pale,phi);b.box(x,y,h+1.1,.27,.27,.128,pale,phi)
        for a in (-15.5,15.5):
            x,y,h=point(a,sign*(ww-.31));furniture('多头灯',x,y,rot=phi,src='N6 P01',basez=h)
    # Separate arch spandrels under the unchanged deck. Span count and rise are schematic.
    for j in range(5):
        span=7.75
        x=(j-2)*span
        for a in (x-span/2,x+span/2) if j==0 else (x+span/2,):
            X,Y,H=point(a,0);b.box(X,Y,(H+wz-2.19)/2,.817,ww*2-.22,H-wz+1.89,stone,phi)
        for sign in [-1,1]:
            prev=None
            for a in np.linspace(0,pi,21):
                d=x+span/2*cos(a);v=sign*(ww-.085)
                p=point(d,v,-1.712+1.315*sin(a));q=point(d,v,-.010)
                if prev:
                    b.geo([prev[0],prev[1],q,p],[(0,1,2,3)],stone)
                    b.tube(prev[0],p,.102,pale,7)
                    b.geo([prev[0],p,point(d,0,-1.712+1.315*sin(a)),prev[2]],[(0,1,2,3)],con)
                prev=(p,q,point(d,0,-1.712+1.315*sin(a)))
    for a in (-23.1,23.1):
        X,Y,H=point(a,0);b.box(X,Y,(H+wz-2.1)/2,7.63,ww*2-.18,H-wz+2.015,stone,phi)
    o=b.emit(wat,'F%d · 拱券桥台和石栏'%bid,'P00 P01 N6 W9 · 拱数待核');o['deck']=bridge.name
print('WATER',flush=True)


# Image-supported lawn blocks and borders. Do not claim ownership of residual open ground.
public=site.roadsafe.buffer(1.63).union(site.open).union(lake.buffer(2.8)).union(path.buffer(.2))
noflower=public.union(site.blocks.buffer(1.15))
b=Kit()
for x,y,dx,dy in [(-4,0,56,50),(-7,88,63,26),(-203,21,27,22),(-451,78,112,83),(-557,-198,34,119),(-865,-217,69,56),(-1340,-613,180,27)]:
    p=box(x-dx,y-dy,x+dx,y+dy).difference(noflower)
    if x==-4:p=p.difference(box(-65,-14,53,14)).difference(box(-14,-54,14,53))
    if x==-7:p=p.difference(box(-30,57,0,118)).difference(box(-66,97,58,121))
    if x==-203:p=p.difference(court)
    if x==-451:p=p.difference(site.blocks.buffer(5.4))
    if x in [-865,-1340]:p=p.difference(site.blocks.buffer(6))
    p=p.buffer(-1).buffer(1);deck(b,p,.062,grass,2.2);lawnpolys.append(p)
riparian=river.buffer(30).difference(lake.buffer(2.89)).difference(noflower)
deck(b,riparian,.069,grass,1.81);lawnpolys.append(riparian)
b.emit(veg,'林下草坪和河岸草带','M06 W2 P00 W7 P40')
b=Kit();beds=[]
def hedge(line,width,src,red=False,flowers=False):
    g=line.buffer(width*.5,cap_style=1).difference(noflower)
    for l in sh.get_parts(g):
        if l.area<1:continue
        bed(b,l,.284);beds.append(l)
    for t in np.arange(.1,line.length,.655):
        a=line.interpolate(t);d=line.interpolate(t+.09);phi=atan2(d.y-a.y,d.x-a.x)
        for side in ([-.25,.25] if width>=1.55 else [0]):
            x=a.x-side*width*sin(phi)+u(-.06,.06);y=a.y+side*width*cos(phi)+u(-.06,.06)
            if g.contains(Point(x,y)) and noflower.distance(Point(x,y))>.59:
                plant(('花丛' if flowers and side<0 else '红叶灌木' if red else '灌木'),x,y,.56,u(.36,.59) if flowers else u(.54,.81),src,.272)
for side in [-1,1]:
    hedge(LineString([(x,84+side*3.9+4.4*sin((x-5)*.174)) for x in np.arange(3,46,.67)]),1.91,'W1 W2 P40',red=side==1,flowers=side<0)
    hedge(LineString([(x,83+side*4+3*sin(x*.28)) for x in np.arange(-59,-29,.61)]),1.85,'W1 W2 P40',red=side==-1,flowers=side>0)
    hedge(LineString([(-202+side*17,6),(-202+side*17,34)]),1.68,'W3 W7 P21')
    hedge(LineString([(-52,side*15),(-37,side*18),(-31,side*22)]),1.5,'P06 W4')
    hedge(LineString([(-512,-108+side*4),(-480,-82+side*4)]),1.64,'P15 W10',flowers=True)
    hedge(LineString([(-370+side*4,188),(-382+side*4,209)]),1.38,'M06 W9')
for i in range(5):
    a=-24+i*3
    for sign in [-1,1]:
        hedge(LineString([(-11+sign*12,a+99),(-11+sign*12,a+101.9)]),1.03,'P40 W1')
b.emit(plaza,'花池 · 入口及庭院收边','W1 W2 W7 P40 P15')
# Clearance derived from actual meshes and the saved pavement. Entire crown clear of architecture.
bedmask=unary_union(beds)
avoid=site.open.union(lake.buffer(2.1)).union(site.roadsafe.buffer(1.66)).union(path.buffer(.79)).union(site.blocks.buffer(.82)).union(bedmask.buffer(.21)).union(unary_union(furn))
corridors=unary_union([box(-69,-11,76,12),box(-31,45,1,112),box(-213,-8,-195,49)])
for a in site.roots.values():
    if 'TASK04_door_xy_est' in a:corridors=corridors.union(Point(*a['TASK04_door_xy_est']).buffer(4.35))
avoid=avoid.union(corridors)
region=territory.buffer(9).difference(avoid)
sh.prepare(region);sh.prepare(site.blocks)
exclusion={i:site.blocks.buffer(i+.3,quad_segs=4) for i in [2,3,4,5,6,7]}
for g in exclusion.values():sh.prepare(g)
def attempt(x,y,r,h,kind,src,spacing=.71):
    if not sh.contains_xy(region,x,y):return False
    if sh.contains_xy(exclusion[ceil(r)],x,y):return False
    a=int(x//10);b=int(y//10)
    for m in range(a-1,a+2):
        for l in range(b-1,b+2):
            if any((x-i)**2+(y-j)**2<((r+d)*spacing)**2 for i,j,d in occupied[(m,l)]):return False
    bottom=z(x,y)
    if bottom is None or max(abs(z(x+.26,y)-bottom),abs(z(x,y+.26)-bottom))>.37:return False
    occupied[(a,b)].append((x,y,r))
    plant(kind,x,y,r,h,src,tree=True)
    return True
for side in [-1,1]:
    for j in range(5):
        attempt(-57+u(-1.15,1),side*(13+j*5.05),u(2.55,3.71),u(13,19),'常绿塔形树','P06 W4',.68)
    for j in range(9):
        attempt(-47+j*10.97,side*(39+u(-3,4)),u(3.7,5.2),u(9.1,14.55),'庭荫乔木','W1 W2 P06')
    for j in range(4):
        attempt(-201+side*11.79,j*12+1,u(2.33,3.7),u(6,9),'小乔木','W9 W3 W7')
    for j in range(6):
        attempt(-13+side*(18.2+j*6.73),93+u(-1.5,2),u(2,2.79),u(4.8,7.93),'小乔木','W1 W2 P40')
    for t in np.arange(12,river.length-10,8.48):
        x,y=along(t+u(-1.32,1.32),side*u(20.51,22.32))
        kind=choice(['垂枝树','垂枝树','庭荫乔木','小乔木'])
        attempt(x,y,u(2.86,4.96),u(7,11.39),kind,'P00 P03 N6 W9')
for rid,(line,w) in site.lines.items():
    if rid in [101,102,103,104]:continue
    for side in [-1,1]:
        t=u(1,6)
        while t<line.length-1:
            p=line.interpolate(t);d=line.interpolate(t+.38);a=atan2(d.y-p.y,d.x-p.x)
            off=side*(w/2+u(2.99,4.78));x=p.x-sin(a)*off;y=p.y+cos(a)*off
            for extra in (0,2.05,4.1):
                if attempt(x-extra*side*sin(a),y+extra*side*cos(a),u(2.64,4.72),u(8.7,14.13),'行道乔木','R%03d M06 W2 W9 P07'%rid):break
            t+=u(7.12,10.25) if rid<100 else u(8.83,13.1)
print('AVENUES',len(trees),flush=True)
orig=next(o for o in s.objects if 'proxy_count' in o);v=orig.data.vertices
# Original M06 pixel samples and a second, sparser canopy pass over wooded hillside gaps.
for j in range(0,len(v),42):
    x,y,_=sum((v[j+i].co for i in range(7)),V())/7
    dist=river.distance(Point(x,y));idx=zone(x,y)
    kind='林冠' if idx in [6,7,8,36] or dist>141 and x<-340 else choice(['庭荫乔木','庭荫乔木','行道乔木','小乔木'])
    if dist<34 and u(0,1)<.69:kind='垂枝树'
    h=u(7.25,14.8) if kind!='小乔木' else u(5.5,8)
    attempt(x,y,u(3.38,5.58) if kind!='小乔木' else u(2.43,3.61),h,kind,'M06 · 绿色像素',.6)
img=next(i for i in bpy.data.images if i.size[0]==3500)
pixels=np.empty(3500*2200*4,'f');img.pixels.foreach_get(pixels);arr=pixels.reshape(2200,3500,4)[::-1]
def green(x,y):
    r,g,b=arr[int(813-y/.824164),int(2891+x/.827964),:3]
    return g>1.08*r and g>1.16*b and g>.009
for x in range(-1550,80,8):
    for y in range(-775,365,8):
        X=x+u(-3.59,3.59);Y=y+u(-3.59,3.59)
        if green(X,Y) and sh.contains_xy(region,X,Y):
            kind='林冠' if X<-555 or Y<-318 else choice(['庭荫乔木','小乔木','行道乔木'])
            attempt(X,Y,u(2.8,4.65),u(6.3,12.8),kind,'M06 · 补判绿像素',.69)
print('CANOPY',len(trees),flush=True)
# Ground-layer islands on M06 samples, no planted objects in the travel lanes.
for o in trees[::3]:
    x,y,_=o.location
    if o['zone_id']==36 or not green(x,y):continue
    a=u(0,6.28);k=choice(['灌木','灌木','草丛','红叶灌木'])
    for j in range(4):
        X=x+2.58*cos(a+j*.32);Y=y+2.58*sin(a+j*.32)
        if sh.contains_xy(region,X,Y) and avoid.distance(Point(X,Y))>1.08:plant(k,X,Y,u(.68,1.1),u(.51,1.25),'M06 P03 W7',.015)
for side in [-1,1]:
    for t in np.arange(12,river.length,2.77):
        x,y=along(t,side*u(21.61,22.92))
        if sh.contains_xy(region,x,y) and path.distance(Point(x,y))>1.12:plant(choice(['草丛','草丛','灌木']),x,y,u(.55,.91),u(.36,.92),'P03 N6',.05)
# Keep full projected crowns off the carried road surface, even for the lowest pendulous branches.
# Groundcover on plaza sectors is clipped to the planted area.
pts=[o for c in clusters.values() for o in c.objects if 'kind' in o]
idx=sh.STRtree(list(sh.get_parts(site.paving)))
ii,dd=idx.query_nearest(sh.points(np.array([o.location[:2] for o in pts])),all_matches=False,return_distance=True)
for j,distance in zip(ii[0],dd):
    o=pts[j];limit=max(.04,distance-.141)
    if o.scale.x>limit:
        k=limit/o.scale.x;o.scale.x*=k;o.scale.y*=k;o.scale.z*=max(.72,k**.45)
        o['radius_m']=limit;o['reduced_for_road']=True
# Groundcover follows the inside of the promenade, outside the coping.
for side in [-1,1]:
    for t in np.arange(11,river.length-8,1.16):
        if sin(.098*t+side)<-.35:continue
        x,y=along(t,side*(21.36+.28*sin(t*.657)))
        p=Point(x,y)
        if path.distance(p)>.87 and site.roadsafe.distance(p)>1.3 and site.blocks.distance(p)>1.8 and lake.distance(p)>2.47:
            plant('草丛',x,y,.78,u(.5,.97),'P03 N6',.014)
# Tree pit collars only on the mapped courtyard and boulevard margins.
b=Kit();cnt=0
for o in trees:
    if o['source']!='W9 W3 W7' and not (o['kind']=='行道乔木' and o['zone_id'] in (1,2,3) and o['source'].startswith('R')):continue
    x,y,_=o.location
    if site.roadsafe.distance(Point(x,y))<1.74:continue
    h=.217 if court.contains(Point(x,y)) else .122
    p=box(x-.96,y-.96,x+.96,y+.96).difference(box(x-.794,y-.794,x+.794,y+.794))
    deck(b,p,h,pale,.89);border(b,p,-.08,h,stone);cnt+=1
if b.v:b.emit(street,'树池 · 石缘','W3 W7 P07')['count']=cnt
print('PITS',cnt,flush=True)


s['edition']='TASK05';s['datum']='QS_LOCAL_01';s['landscape_note']='植物分布、铺装、桥岸构造为实景和 M06 区域估算，非实测'
s.name='00 | 泉山 · TASK05 景观'
for t in list(s.timeline_markers):s.timeline_markers.remove(t)
s.render.engine='CYCLES';s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.cycles.samples=32;s.cycles.use_denoising=True;s.cycles.max_bounces=4
shots=[
 ('01_校园整体绿化俯视',(-221,-2226,1680),(-710,-210,2),44,2080),
 ('02_东门及周边景观',(116,-3,9),(27,1,6.45),32,0),
 ('03_钟楼广场景观',(111,-9,103),(-26,0,16),24,0),
 ('04_图书馆周边景观',(8,17,31),(-9,111,10.35),28,0),
 ('05_玉泉河滨水景观',(-359,-162,10.5),(-330,-43,6.1),35,0),
 ('06_教学区与宿舍区环境',(-510,-245,239),(-332,42,12),38,0)]
def camera(c,title,a,b,f,w):
    d=bpy.data.cameras.new(title);o=obj(c,title,d,a);o.rotation_euler=(V(b)-V(a)).to_track_quat('-Z','Y').to_euler()
    d.clip_end=7200;d.lens=f
    if w:d.type='ORTHO';d.ortho_scale=w
    return o
for j,(n,a,d,f,w) in enumerate(shots):
    o=camera(cam,n,a,d,f,w);s.timeline_markers.new(n,frame=1+10*j).camera=o
s.frame_start=1;s.frame_end=51
def view(focus,dist,v):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.clip_end=8500;sp.clip_start=.096
            sp.region_3d.view_perspective='PERSP';sp.region_3d.view_location=focus;sp.region_3d.view_distance=dist
            sp.region_3d.view_rotation=V(v).to_track_quat('-Z','Y')
def save(file):
    bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,copy=True)
s.frame_set(21);s.camera=cam.objects[2];view((-103,47,0),359,(-.9,.46,-.74));s.render.filepath='//../08_Renders/TASK05/'
save(dest)
s.frame_set(1);s.camera=cam.objects[0];s['edition']='Master · TASK05';s.name='00 | 泉山 · MASTER 05';view((-697,-205,0),1665,(-.31,1,-1.17));s.render.filepath='//../../08_Renders/TASK05/'
save(master)
# Nongeographic asset board, including references for which no location has been established.
board=bpy.data.scenes.new('景观资产 · 非地理样本');board.world=s.world;board.unit_settings.system='METRIC'
board.render.engine='CYCLES';board.cycles.samples=20
board.collection.objects.link(next(o for o in s.objects if o.type=='LIGHT'))
board['note']='资产展示排版无地理意义。未定位设施仅供核对。'
samples=col('植物形态样本',board.collection);demo=col('设施 · 样段',board.collection);defer=col('待定位 · 无实景落点',board.collection)
pending={'长椅','自行车架','方向牌','景观石','石阶样段'}
for i,(k,seq) in enumerate(assets.items()):
    for j,me in enumerate(seq):
        vegetation=i<10
        a=obj(samples if vegetation else defer if k in pending else demo,k+' · '+str(j),me,
             (j*10,(i if i<10 else (i-10)//4-3)*10,0) if vegetation else ((i-10)%4*11,(i-10)//4*6-19,0))
        if vegetation:a.scale=(3.6,3.6,10 if i<6 else 3)
        a['kind']=k;a['status']='仅样本，待实景定位' if k in pending else '示意资产'
        a.asset_mark()
board.camera=camera(board.collection,'模型样板',(81,-100,123),(18,36,0),42,196)
bpy.data.libraries.write(str(tmp/'samples.blend'),{board},fake_user=True,compress=True)
bpy.ops.wm.read_factory_settings(use_empty=True);default=bpy.context.scene
with bpy.data.libraries.load(str(tmp/'samples.blend'),link=False) as (src,dst):dst.scenes=list(src.scenes)
bpy.context.window.scene=dst.scenes[0];bpy.data.scenes.remove(default)
view((19,32,1),148,(-.45,1,-.98));save(L/'Landscape_Assets'/'QS05_Assets.blend')

