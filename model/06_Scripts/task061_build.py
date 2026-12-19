import bpy,sys,json,math,csv,hashlib,os,tempfile,time
from pathlib import Path as P
from mathutils import Matrix,Vector as V
from math import sin,cos,pi,radians,atan2
from collections import Counter,defaultdict
import numpy as np
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
R=P.cwd();T=P(tempfile.gettempdir())/'QS061';T.mkdir(exist_ok=True)
M=R/'03_Model';A=M/'Refined_Buildings';D=R/'00_Reference'/'TASK06_1_VR';O=R/'08_Renders'/'TASK06_1'
orig=M/'JSNU_Campus_TASK06.blend';output=M/'JSNU_Campus_TASK06_1.blend'
for d in [D,A,O/'Final',O/'VR_Comparison']:d.mkdir(parents=True,exist_ok=True)
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.window.scene=bpy.data.scenes['DAY'];bpy.context.view_layer.update()
    return bpy.context.scene
def save(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
def roots(s):return {o.get('landmark_id') or o.get('building_id'):o for o in s.objects if o.get('building_id') or o.get('landmark_id')}
def details(s):
    objs=roots(s);records={}
    children=defaultdict(list)
    for o in s.objects:
        if o.parent:children[o.parent].append(o)
    for k,o in sorted(objs.items()):
        meshes=[a for a in [o]+children[o] if a.type=='MESH' and not a.hide_render]
        records[k]=dict(name=o.name,xyz=list(o.location),angle=o.rotation_euler.z,faces=sum(len(a.data.polygons) for a in meshes),parts={a.name:len(a.data.polygons) for a in meshes},tags={n:str(o[n]) for n in ['zone','note','geometry','position_type','coord_space','name','levels_proxy','TASK04_levels_est','height_m_est','TASK04_top_est','landmark_id','facade','photos','feature'] if n in o})
    return records

s=load(orig);obj=roots(s);campus=bpy.data.collections['JSNU_CAMPUS']
def group(name,parent):
    c=bpy.data.collections.new(name);parent.children.link(c);return c
refined=group('15 | TASK06.1 · 实景修订',campus)
hero=group('01 | 立面门厅与屋顶',refined)
normal=group('02 | 原窗洞与门框深化',refined)
site=group('03 | 广场与滨水',refined)
def mat(n):return next(m for m in bpy.data.materials if m.name.split(' · ')[-1]==n)
iv,al,ss,dk,ash,gr,br,rd,bl,g,mt,sg,shade,roof,clay,red,coal,pan,wood=[mat(n) for n in '象牙白石材 浅色铝板 拉丝钢 深色窗框 青灰花岗岩 暖色花岗岩 钟楼陶土红 朱红烤漆 磨光黑花岗岩 金属题字 拉丝金属 灰白抹灰 窗洞背衬 深灰屋面 暗红陶板 赭色面砖 深灰喷涂金属 反射玻璃~2 灰褐树皮'.replace('~','@').split() for n in [n.replace('@',' ')]]
def make(c,name,d,parent=None):
    a=bpy.data.objects.new(name,d);c.objects.link(a)
    if parent:a.parent=parent
    return a
log=defaultdict(list)
class Part:
    def __init__(self,k,label,src,c=hero):
        self.k=k;self.c=c;self.label=label;self.src=src;self.v=[];self.f=[];self.ms=[];self.at()
    def at(self,x=0,y=0,r=0,z=0):
        self.m=Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')
        return self
    def geo(self,v,f,m):
        i=len(self.v);self.v.extend(tuple(self.m@V(a)) for a in v)
        self.f.extend(tuple(i+j for j in a) for a in f);self.ms.extend([m]*len(f))
    def box(self,x,y,z,w,d,h,m):
        assert min(w,d,h)>0
        self.geo([(x+i*w*.5,y+j*d*.5,z+l*h*.5) for l in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def tube(self,a,b,r,m,n=10,r2=None):
        u=V(a);v=V(b);p=(v-u).normalized();i=p.orthogonal().normalized();j=p.cross(i)
        pts=[o+rad*(i*cos(2*pi*t/n)+j*sin(2*pi*t/n)) for o,rad in [(u,r),(v,r2 or r)] for t in range(n)]
        self.geo(pts,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(q,(q+1)%n,n+(q+1)%n,n+q) for q in range(n)],m)
    def row(self,x,y,z,w,d,h,n,m):
        for j in range(n+1):self.box(x+w*(j/n-.5),y,z,.049,d,h,m)
    def end(self,bevel=0):
        if not self.f:return
        name='SM_'+self.k+' · '+self.label
        me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
        ms={m:i for i,m in enumerate(dict.fromkeys(self.ms))}
        for m in ms:me.materials.append(m)
        me.polygons.foreach_set('material_index',[ms[m] for m in self.ms])
        assert not me.validate(),name
        ob=make(self.c,name,me,obj.get(self.k))
        ob['source_061']=self.src;ob['ref_id']=self.k;ob['estimated']=True;ob['scope']='据原模型及可见构造拟合，进深、分格和尺寸均为估算'
        if bevel:
            mod=ob.modifiers.new('小倒角','BEVEL');mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE'
        log[self.k].append([self.label,self.src,len(me.polygons)])
        return ob
def letters(b,text,x,y,z,w,h):
    data=bpy.data.curves.new('字稿','FONT');data.font=font;data.body=text;data.align_x='CENTER';data.align_y='CENTER'
    data.extrude=.033;data.bevel_depth=.004;data.resolution_u=5;data.bevel_resolution=1
    a=make(s.collection,'字稿',data);bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    vs=np.array([v.co[:] for v in me.vertices]);vs=(vs-vs.min(0))/np.ptp(vs,axis=0)-.5
    b.geo([(x+q*w,y-t*.081,z+r*h) for q,r,t in vs],[tuple(f.vertices) for f in me.polygons],g)
    bpy.data.objects.remove(a,do_unlink=True);bpy.data.curves.remove(data);bpy.data.meshes.remove(me)
font=bpy.data.fonts.load('C:/Windows/Fonts/STXINGKA.TTF')
def steps(b,w,y,z,n,d,h):
    for i in range(n):
        b.box(0,y-(i+.5)*d,z-i*h-.24,w,d+.001,.48,gr)
        b.box(0,y-(i+1)*d,z-i*h-.026,w,.035,.048,ash)
def glazed(b,x,y,z,w,h,n,m=pan,frame=ss):
    B=b.box
    B(x,y+.128,z,w,.057,h,shade)
    B(x,y+.072,z,w,.03,h,m)
    b.row(x,y,z,w,.136,h,n,frame)
    for f in [-.5,.24,.5]:B(x,y,z+h*f,w,.121,.056,frame)
def aircon(b,x,y,z):
    b.box(x,y,z,.84,.411,.61,al);b.tube((x-.09,y-.21,z),(x-.09,y-.225,z),.24,dk,20)
    for j in range(-5,6):
        u=.039*j;a=math.sqrt(.24**2-u*u)
        b.box(x-.09+u,y-.232,z,.014,.021,a*2,al)
    for sign in (-1,1):b.box(x+.28*sign,y,z-.34,.056,.56,.05,mt)
def door(b,x,y,z,w):
    glazed(b,x,y,z+1.78,w,3.56,8,pan,dk)
    for t in [-1,1]:
        b.tube((x+.11*t,y-.135,z+.86),(x+.11*t,y-.135,z+1.9),.028,ss)
        for h in [.86,1.9]:b.tube((x+.11*t,y-.135,z+h),(x+.11*t,y+.053,z+h),.024,ss)
def child(k,q):return next(a for a in obj[k].children if q in a.name)
def retire(o):
    o.hide_render=True;o.hide_viewport=True;o['retired_061']='有对应替代结构，原网格保留'


# Fit the actual window apertures from the inherited meshes, preserving bay pitch, wall angles and roof IDs.
inventory={r['ID']:r for r in csv.DictReader((M/'Buildings/TASK04_inventory.csv').open(encoding='utf-8-sig'))}
ordinary=[k for k,r in inventory.items() if r['定位分级']!='U' and 'landmark_id' not in obj[k] and k!='L06']
def inherited(k):
    part=Part(k,'原窗洞 · 立梃深度与收口','TASK04 | 形制估算，不作为楼号证据',normal)
    e=Part(k,'原门框 · 边梃和门槛','TASK04 | 原入口暂定',normal)
    o=obj[k];count=0;model=inventory[k];dorm=k.startswith('H')
    for a in o.children:
        entry='入口与台阶' in a.name
        if not ('门窗' in a.name or entry):continue
        b=e if entry else part;B=b.box;me=a.data
        for f in me.polygons:
            if len(f.vertices)!=4 or abs(f.normal.z)>.02:continue
            m=me.materials[f.material_index]
            if not ('玻璃' in m.name or '幕墙' in m.name):continue
            pt=[me.vertices[i].co for i in f.vertices];u=pt[1]-pt[0];h=(pt[2]-pt[1]).length;w=u.length
            if w<.53 or h<.73 or abs(u.z)>.002:continue
            x,y,z=f.center;theta=atan2(u.y,u.x);b.at(x,y,theta,z)
            n=4 if entry or w>2.93 else 2 if dorm else 3
            # Depth against inherited plane mullions. No new opening.
            for j in range(1,n):B((j/n-.5)*(w+.094),-.074,0,.057,.094,h,ss if entry else al if k in ('T07','T08','T04','T05','T06') else dk)
            if entry:
                for side in (-1,1):B(side*(w/2-.033),-.17,0,.065,.26,h,ss)
                B(0,-.17,-h/2+.018,w,.33,.039,ash)
                continue
            count+=1
            if dorm:
                B(0,-.245,-h/2-.057,w+.203,.139,.057,iv)
            elif k.startswith('C'):
                B(0,-.117,-h/2+.075,w,.071,.124,mt)
            elif k in ('T04','T05','T06','T07','T08','T20','T21','T22','T23','T24','T42'):
                for side in (-1,1):B(side*(w/2-.029),-.112,0,.048,.11,h,al)
                B(0,-.26,-h/2-.06,w+.16,.135,.053,iv)
            else:
                B(0,-.18,h/2+.027,w+.128,.113,.058,ash)
    part.end();e.end();o['original_openings_processed']=count
for k in ordinary:inherited(k)
print('WINDOWS',len(ordinary),len(log),flush=True)
# T21 | the north entrance looks across the east-west road to the old red faculty wings.
# Form a recessed strip inside the existing host, keeping original root and lateral extent.
def recess(k,x,y,t,w,depth,height):
    basis=Matrix.Translation((x,y,0))@Matrix.Rotation(t,4,'Z');inv=basis.inverted()
    for a in obj[k].children:
        if a.type!='MESH' or a.hide_render or '屋面' in a.name:continue
        for v in a.data.vertices:
            q=inv@v.co
            if abs(q.x)<w/2 and -1.45<q.y<depth+.6 and -.5<q.z<height:
                q.y+=depth*max(0,min(1,(depth+.6-q.y)/depth));v.co=basis@q
def centre():
    k='T21';src='S14_1 S14_2 S14_4 A16 S02_2 M06 | 北面拟合，朝向待核'
    t=pi-.0336;x=-1.1;y=42.55
    recess(k,x,y,t,34.5,3.4,19.51)
    b=Part(k,'弧形格栅幕墙 · 双塔砖翼',src);B=b.box
    def local(X=0,Y=0,r=0):return b.at(x+X*cos(t)-Y*sin(t),y+X*sin(t)+Y*cos(t),t+r)
    local()
    for side in (-1,1):
        local()
        B(13.66*side,1.72,9.57,8.65,3.96,19.03,br)
        B(16.66*side,-.32,9.58,2.61,.31,19.04,red)
        for j in range(3):
            for i in range(5):B(15.97*side,-.504,13.6+j*1.68+i*.305,3.79,.095,.078,clay)
        for j in range(22):
            a=(j+.5)*pi/44;xx=side*(10.94-2.77*cos(a));yy=2.5-2.92*sin(a)
            local(xx,yy,side*(a-pi/2))
            B(0,.16,9.55,.231,.43,19.07,br)
            for m in range(31):B(0,-.087,4.72+m*.438,.223,.119,.347,br)
    def xy(q):return 8.21*q,1.97-4.32*(1-q*q)
    for j in range(32):
        a,c=xy(j/16-1);d,e=xy((j+1)/16-1);w=math.hypot(d-a,e-c)
        local((a+d)/2,(c+e)/2,atan2(e-c,d-a))
        B(0,.18,12.18,w+.01,.16,13.83,shade)
        B(0,-.049,5.56,w+.013,.32,1.94,ash)
        if j in [15,16]:B(0,-.024,12.65,w+.03,.285,12.47,ash)
        else:
            for f in range(5):
                z=6.54+f*2.49
                B(0,.046,z+1.06,w,.07,1.89,pan);B(0,-.02,z+2.215,w,.164,.57,coal)
                for hh in [.18,1.44,1.97]:B(0,-.051,z+hh,w,.112,.048,mt)
                for q in range(4):B(0,-.124,z+2.03+.115*q,w,.115,.04,ash)
        B(-w*.5,-.18,12.66,.062,.39,12.52,ss);B(0,0,19.16,w+.017,.52,.234,mt)
    local();glazed(b,0,2.31,2.41,17,4.7,18,pan,coal);door(b,0,2,.37,5.65)
    for dx in (-6,-2.39,2.39,6):b.tube((dx,-2.27,.24),(dx,-2.27,4.28),.292,gr,28)
    B(0,-.09,4.075,13.96,5.73,.31,ash)
    for j in range(48):
        dx=(j-23.5)*.29;h=1.52-1.28*(dx/7)**2
        B(dx,-2.966,4.18+h/2,.291,.288,h,coal)
        b.tube((dx-.145,-3.11,5.72-1.28*((dx-.145)/7)**2),(dx+.145,-3.11,5.72-1.28*((dx+.145)/7)**2),.058,ss)
    letters(b,'分析测试中心',0,-3.181,4.777,8.49,.704)
    B(0,-.42,.04,16.43,6,.616,gr);steps(b,16.42,-3.42,.354,7,.34,.139)
    b.end(.009)
centre()
def physics():
    k='T07';src='S12_1 A14 S02_1 S12_2 | 门厅分层拟合'
    retire(child(k,'03 入口与台阶'))
    for a in obj[k].children:
        if '原门框' in a.name:retire(a)
    x,y,t=8.14,-19.15,.0219
    recess(k,x,y,t,26,4.1,11.55)
    b=Part(k,'三层凹廊 · 双柱与横梁',src);b.at(x,y,t);B=b.box
    for u in [-1,1]:
        B(11.85*u,1.65,5.67,2.83,4.78,11.32,iv)
        B(3.51*u,-.73,5.75,.705,.81,11.4,ash);B(3.51*u,-.747,.814,.754,.853,1.57,bl)
        B(3.51*u,-1.16,2.43,.61,.071,.92,g)
        for j in range(2):aircon(b,(14.12+j*1.25)*u,-.526,4.68)
    for j in range(2):
        z=3.84+j*3.74
        B(0,1.61,z,21,4.32,.263,ash);B(0,-.47,z+.298,21,.522,.894,ash)
        B(0,-.49,z+.77,21,.54,.055,ss)
        B(0,3.02,z+1.96,21,.31,3.69,sg)
        for q in [-1,0,1]:B(6.1*q,2.406,z+.867,3.69,.33,.083,iv)
        for q in [-1,0,1]:glazed(b,6.1*q,2.41,z+1.83,3.52,1.93,4,mat('反射玻璃 1'),al)
    B(0,1.33,11.31,26,4.67,.51,iv);B(0,-.61,11.54,26,.93,.34,al)
    for f in range(2):
        z=11.66+3.7*f
        for j in range(-2,3):
            X=j*4.72
            B(X,-.64,z+.591,4.726,1.08,1.18,sg)
            glazed(b,X,-1.06,z+2.24,4,2.12,5,mat('反射玻璃 4'),al)
            for u in [-1,1]:B(X+2.179*u,-.61,z+2.26,.36,1,2.16,sg)
            B(X,-.56,z+3.491,4.726,.98,.38,iv)
            B(X,-1.06,z+.122,4.72,.57,.158,al)
    glazed(b,0,2.25,1.92,20.9,3.73,20,pan,dk);door(b,0,2.01,.13,6)
    B(0,.359,-.055,22,5,.33,ash);steps(b,22,-2.14,.12,10,.286,.16)
    letters(b,'物理与电子工程学院',0,-.798,4.157,5.98,.536)
    for j in range(9):b.tube(((j-4)*2.26,.54,11.027),((j-4)*2.26,.54,11.081),.115,coal,12)
    b.end(.013)
physics()
print('PORTALS',flush=True)

# Red stepped wings and banks of horizontal windows on the group behind the clock.
for k in ['T04','T05','T06']:
    b=Part(k,'砖腰墙与水平压顶','S02_1 S02_2 S13_1 A15 | 院落分翼待核')
    a=child(k,'楼层及外墙');w=a.dimensions.x;d=a.dimensions.y
    for side in (-1,1):
        b.at(0,-side*d/2,0 if side==1 else pi)
        for j in range(1,obj[k]['TASK04_levels_est']):
            b.box(.09,-.049,j*3.8,w-.47,.185,.91,red)
            b.box(.09,-.114,j*3.8+.489,w-.44,.244,.077,al)
            b.box(.09,-.126,j*3.8-.461,w-.46,.198,.053,sg)
    b.end(.011)
# Chemistry entrance. Retain the existing provisional entrance alignment.
b=Part('T20','框景式院门与双层门套','S11_1 A13 | 入口沿用原模型')
b.at(-.27,-7.41,-.035);B=b.box
for j in range(2):
    y=-.94-j*.31;w=5.71+j*.76;h=4.76+j*.47
    for side in (-1,1):B(w/2*side,y,h/2,.337,.56,h,gr if j else ash)
    B(0,y,h,w+.338,.56,.34,gr if j else ash)
B(0,-1.46,3.953,5.46,.17,.531,coal)
B(0,-.57,4.7,5.75,1.42,.36,iv);steps(b,6,-1.59,.11,4,.33,.15)
for i in range(2):aircon(b,-4.33,-.331,3.37+i*.73)
b.end(.017)
# Art court, inner edges only. No assignment of a room or institute to an unconfirmed wing.
for k in ['T22','T23','T24']:
    a=child(k,'门窗');b=Part(k,'分层外廊栏板与扶手','S17_2 S17_4 S18_1 A18 A19 | 楼翼对应待核')
    for f in a.data.polygons:
        if '玻璃' not in a.data.materials[f.material_index].name or len(f.vertices)!=4:continue
        x,y,z=f.center
        if z<4.8:continue
        if k=='T22' and (abs(x)>26 or abs(y)>22 or f.normal.x*x+f.normal.y*y>0):continue
        if k!='T22' and f.normal.y<.91:continue
        u=a.data.vertices[f.vertices[1]].co-a.data.vertices[f.vertices[0]].co
        w=u.length/.72+.11
        if w>6.6:continue
        b.at(x,y,atan2(u.y,u.x),math.floor(z/3.8)*3.8)
        b.box(0,-.874,-.056,w,1.74,.19,sg)
        b.box(0,-1.656,.284,w,.184,.546,sg)
        for side in [-1,0,1]:b.box(side*(w/2-.052),-1.666,.761,.039,.058,.497,ss)
        for h in (.74,.99):b.box(0,-1.664,h,w,.067,.047,ss)
    b.end()
# The tower's deep crown, fascia, pillars, clock surround and stepped flag apron.
b=Part('T02','叠檐阴影线 · 门厅及旗台','A07 S04_1 A01 P06 N2');B=b.box
for i in range(9):
    x=(i-4)*3.92
    B(x,-8.91,18.47,.048,.153,24.56,red)
    for side in (-1,1):B(x+1.361*side,-8.914,18.47,.086,.223,24.69,br)
    B(x,-9.51,30.71,3.68,.61,.132,ash)
for j in range(10):
    x=(j-4.5)*3.92
    B(x,-9.534,31.14,.312,1.23,2.52,iv)
    B(x,-9.513,32.425,.366,1.34,.081,al)
for z,w,y in [(35.02,15.68,-7.54),(36.16,16.14,-7.69),(38.28,8.51,-4.31),(47.78,5.37,-3.24)]:
    B(0,y,z,w,.276,.126,gr)
for side in (-1,1):
    B(side*2.422,-3.22,44.49,.118,.23,5.294,gr)
    B(0,-3.22,44.49+side*2.575,4.91,.23,.125,gr)
    for j in range(12):B(side*2.432,-3.003,43.52+(j-5)*.73,.52,.12,.039,gr)
for i in range(21):B((i-10)*.87,-8.22,5.594,.08,3.12,.166,iv)
B(0,-10.148,6.346,18.23,.25,1.38,coal);B(0,-10.294,6.346,18.065,.065,1.219,rd)
for x in [-1,1]:B(x*8.97,-9.93,6.33,.113,.74,1.45,mt)
for i in range(3):B(0,-18.44,.08+i*.176,12.33-.61*i,3.74-.51*i,.185,mat('赭红磨光石'))
for i in [-1,0,1]:
    x=1.96*i;b.tube((x,-18.45,.46),(x,-18.45,19.91-abs(i)*1.11),.099,ss,16,.057)
    b.tube((x,-18.45,.423),(x,-18.45,.89),.19,ss,16,.14)
b.end(.009)
b=Part('L01','幕墙压条 · 入口包柱与梯段','S22_1 A02 A22 P40');B=b.box
for i in range(8):
    B(-11.38+(i-3.5)*1.84,-27.75,9.22,1.814,.27,1.04,ss)
B(-11.38,-27.92,10.233,15.16,.42,1.18,coal);B(-11.38,-28.164,10.23,14.955,.103,1.035,rd)
for i in range(18):B(-11.38+(i-8.5)*.849,-24.32,8.817,.05,6.59,.149,ss)
for i in range(29):
    for dx in [-2.62,2.62]:
        B(-11.38+dx,-26.81-(i+.5)*.365,4.475-i*.165,.62,.363,.031,coal)
    for side in (-1,1):
        B(-11.38+side*7.28,-26.81-(i+.5)*.365,4.48-i*.165,.372,.365,.46,gr)
for i in [-1,1]:
    B(-11.38+i*6.94,-23.91,6.65,.62,5.67,4.42,gr)
    b.tube((-11.38+i*2.36,-26.25,4.42),(-11.38+i*2.36,-26.25,8.93),.177,ss,24)
for x in [-10,-8,-6,-4,-2,0,2,4,6,8,10]:
    B(-11.38+x*.664,-21.66,17.1,.033,.08,12.11,mt)
for j in range(12):
    B(-11.38,-21.708,11.13+j*1.067,13.35,.081,.028,mt)
for j in range(4):
    B(-11.47,-20.22,24.91+j*.221,9.17,.085,.067,ss)
for side in (-1,1):B(-11.47+side*4.02,-20.21,25,.19,.17,1.54,mt)
for x,y,z in [(3.98,-31.77,10.98),(-33.46,-24.06,5.95)]:aircon(b,x,y,z)
for x,y,n,w in [(-42,-23.77,4,35.98),(22,-31.4,6,52)]:
    for j in range(4):
        for i in range(n):
            X=x+(i+.5-n/2)*w/n
            B(X,y-.095,1.68+j*4.95,w/n*.72,.35,.085,iv)
            B(X,y-.088,4.413+j*4.95,w/n*.73,.24,.074,gr)
b.end(.012)
# Entrance inscription landscaping: exchange the original rectangular hedge clusters for linked shrubs.
o=child('F18','03 低篱');retire(o)
b=Part('F18','花池压边与门柱石线','A09 S04_3 S01_5 P06');B=b.box
for side in (-1,1):
    for i in range(28):B((i-13.5)*.681,19+2.274*side,1.513,.674,.222,.091,mat('赭红磨光石'))
    for dx in [-.825,.825]:
        for dy in [-.838,.838]:
            x=side*8.54+dx
            for z,r,h in [(.88,.655,.10),(1.10,.599,.072),(6.93,.548,.081),(7.06,.632,.089)]:
                b.tube((x,dy,z),(x,dy,z+h),r,iv,32)
    for j in [-1,1]:B(side*15.66,j*2.696,4.37,5.947,.145,.093,gr)
b.end(.012)
b=Part('F26','启 · 卷页金属包边和石阶分缝','S05_1 A10 A12 P21');B=b.box
for z,w,d in [(.15,4.575,.06),(.791,4.523,.041),(.841,3.77,.039),(2.022,3.742,.052)]:
    B(0,0,z,w,w,d,bl)
for q in range(34):
    def edge(t):return (-1.03+2.26*t,-1.069-.23*sin(pi*t),11.94-9.29*t)
    b.tube(edge(q/34),edge((q+1)/34),.039,mat('镜面钢'),10)
for side in [-1,1]:
    for j in range(16):
        def edge(t):return (-.91+.22*t+side*(1.79 if side==1 else .43)+.12*sin(t*pi),-.59+.21*t,1.98+t*(11.24 if side==1 else 10.97))
        b.tube(edge(j/16),edge((j+1)/16),.055,ss,12)
b.end()
b=Part('T09','双翼窗带 · 分层窗台和外檐中轴','A03 A11 S05_1 S02_1');B=b.box
for sign in [-1,1]:
    for side in [-1,1]:
        b.at(2+side*7.61,-22.32*sign,(0 if sign==1 else pi)+sign*side*.086)
        for j in range(17):
            z=5.71+3.6*j
            B(0,-.197,z+1.17,15.13,.51,.083,iv)
            B(0,-.442,z+.181,15.29,.682,.081,ash)
            for i in [-1,1]:
                B(i*5.13,-.06,z+2.24,.316,.27,2.84,iv)
            B(0,-.135,z+2.789,15.18,.184,.071,al)
            for i in [-5,-2,1,4]:B(i*1.236,-.093,z+1.99,.049,.127,2.12,al)
    b.at(2,-22.65*sign,0 if sign==1 else pi)
    B(0,-.396,36.39,.462,1.11,61.32,iv)
    for j in range(17):
        B(0,-.834,7.42+j*3.6,.368,.4,2.91,gr)
        B(0,-.44,7.348+j*3.6,1.91,.841,.179,iv)
b.at()
for x in [-10.82,-6.37,10.37,14.82]:
    B(x,-22.41,2.944,.937,1.026,5.422,ash);B(x,-22.43,.678,.994,1.121,.85,bl)
for side in [-1,1]:
    B(2+side*5.74,-7.77,69.57,2.39,1.13,2.93,iv)
    for i in range(6):B(2+side*(3.75+i*.574),-8.072,69.31,.232,.267,1.44,coal)
b.end(.008)
print('LANDMARKS',flush=True)

b=Part('L03','双层檐带 · 径向吊顶与分格','A05 A25 S25_2 P15 N5')
for j in range(144):
    def edge(j,r,dz):
        a=j*pi/72;H=19.8+1.75*cos(3*a+.9)+.61*cos(2*a)
        return (57*r*sin(a),-59*r*cos(a),24.12+(H-23.44)*r*r+dz)
    for r in [.91,.995]:
        b.tube(edge(j,r,-.744),edge(j+1,r,-.744),.085,ss,8)
    a=j*pi/72
    if j%2==0:
        for q in range(4):b.tube(edge(j,.76+q*.06,-.72),edge(j,.82+q*.06,-.72),.104,al,8)
    b.at(43.19*sin(a),-44.19*cos(a),a)
    for h in (8.24,13.5):b.box(0,-.11,h,1.96,.257,.151,al)
    b.at()
for dx in [-13,-7.6,7.6,13]:
    for j in range(0,31,3):b.tube((dx,-52.92-j*.38,4.19-j*.163),(dx,-52.92-j*.38,5.25-j*.163),.046,ss)
    b.tube((dx,-52.92,5.25),(dx,-64.32,.36),.056,ss)
b.end()
b=Part('L04','拱肋 · 天窗收边与端檐','S01_1 S25_2 P26 P10')
for y in [-39.86,39.85]+[j for j in range(-25,26,5)]:
    for i in range(48):
        def pos(i):
            t=(i/48-.5)*3.31;return (30.035*sin(t),y,6.51+15.07*cos(t))
        b.tube(pos(i),pos(i+1),.108 if abs(y)>38 else .057,al,8)
for side in [-1,1]:
    for j in range(19):b.box(side*28.784,3.94*(j-9),4.22,.361,.252,6.98,iv)
b.end()
# Plantation adjustments: shared twig forks grow along existing scaffold branches in normalized coordinates.
veg=group('04 | 树冠内枝与入口绿篱',refined)
rng=np.random.default_rng(146)
qtrees=[a for a in s.objects if a.get('tree')]
templates={}
for a in qtrees:
    if a.data in templates:continue
    b=Part('G'+str(len(templates)),'共享枝杈','S06 S07 S08 S09 S10',veg)
    me=a.data;bar=next(i for i,m in enumerate(me.materials) if '树皮' in m.name)
    ends=[f.center.copy() for f in me.polygons if f.material_index==bar and len(f.vertices)==5 and f.center.z>.295 and math.hypot(f.center.x,f.center.y)>.25]
    for pt in ends:
        ang=atan2(pt.y,pt.x)
        for sign in (-1,1):
            q=ang+sign*rng.uniform(.59,1.45)
            end=pt+V((.116*cos(q),.116*sin(q),rng.uniform(-.052,.074)))
            if end.length_squared>2 or end.z>.96 or math.hypot(end.x,end.y)>.96:continue
            b.tube(pt,end,.0068,wood,5,.0021)
            mid=pt*.47+end*.53
            b.tube(mid,mid+V((.067*cos(q+1.1),.067*sin(q+1.1),.025)),.0033,wood,4,.001)
    if not b.f:templates[me]=None;continue
    branch=b.end();templates[me]=branch.data
    bpy.data.objects.remove(branch,do_unlink=True)
# Link on the near trees and keep the background meshes light.
forks=0
for a in qtrees:
    if not templates[a.data] or a.location.x<-315 or a.location.y>189 or a.location.y<-222:continue
    x=make(veg,'SM_枝杈 · '+a.name,templates[a.data],a);x['ref_id']='植株原位';forks+=1
shrubs=list({a.data for a in s.objects if a.get('kind')=='灌木'})
for j in range(56):
    for side in (-1,1):
        a=make(veg,'SM_F18 · 入口低篱',shrubs[j%len(shrubs)],obj['F18'])
        a.location=((j-27.5)*.32,19+side*1.399,1.399);a.scale=(.348,.698,rng.uniform(.36,.55));a['estimated']=True
# Plaza: true slotted annular grates, flag platform, and the two-post information screen.
terrain=next(o for o in s.objects if 'sample_count' in o)
def z(x,y):return terrain.ray_cast((x,y,200),(0,0,-1))[1].z
b=Part('F22','环形格栅与广场屏体','A08 S04_1 S04_4 A07',site)
for r in (8.35,10.21):
    for j in range(540):
        ang=j*pi/270;x,y=r*cos(ang),r*sin(ang)
        b.at(x,y,ang);b.box(0,0,z(x,y)+.404,.352,.021,.041,mt)
    b.at()
    for r0 in np.linspace(r-.171,r+.171,6):
        def arc(j):
            t=j*pi/120;x,y=r0*cos(t),r0*sin(t);return (x,y,z(x,y)+.416)
        for j in range(240):b.tube(arc(j),arc(j+1),.012,mt,5)
b.at(-48,16,pi/2,z(-48,16));B=b.box
for dx in (-2.82,2.82):B(dx,0,1.218,.619,.61,2.45,ash)
B(0,0,4.079,8.55,.637,4.87,gr);B(0,-.336,4.079,8.03,.1,4.365,coal)
b.end()
# South crossing has straight girders and intermediate columns in A04, arches only on the northern view.
bridges=[o for o in s.objects if o.get('feature') in ['F23','F24'] and o.type=='MESH' and o.get('estimated_width')]
assert len(bridges)==2
for i,a in enumerate(sorted(bridges,key=lambda a:a.bound_box[0][1])):
    k=a['feature'];old=next(o for o in s.objects if o.get('deck')==a.name)
    rail=next(o for o in s.objects if '护缘' in o.name and a.name[:3] in o.name)
    l=rail.data.splines[0].points;u=l[-1].co-l[0].co;theta=atan2(u.y,u.x)
    ctr=(V(a.bound_box[0])+V(a.bound_box[6]))*.5;W=a['estimated_width']
    def deck(x,y=0):
        p=(ctr.x+x*cos(theta)-y*sin(theta),ctr.y+x*sin(theta)+y*cos(theta),200)
        ok,h,_,_=a.ray_cast(p,(0,0,-1));return h.z if ok else ctr.z
    b=Part(k,'桥面与梁底收口','A04 A03 P00 N6 | 跨径估算',site);b.at(ctr.x,ctr.y,theta)
    if i==0:
        import bmesh
        bm=bmesh.new();bm.from_mesh(old.data);bm.faces.ensure_lookup_table()
        victims=list(bm.faces)[-(200*11+36+12):-12]
        assert len([f for f in victims if len(f.verts)==7])==400
        bmesh.ops.delete(bm,geom=victims,context='FACES');bm.to_mesh(old.data);bm.free();old.data.update()
        for dx in [-15,-7.5,0,7.5,15]:
            for y in (-W*.36,0,W*.36):b.tube((dx,y,deck(dx)-5.4),(dx,y,deck(dx)-.41),.423,ash,18)
            b.box(dx,0,deck(dx)-.71,.983,W-.47,.68,ash)
        for j in range(39):
            x=j-19;b.box(x,0,deck(x)-.24,1.004,W-.175,.418,mat('清水混凝土'))
            b.box(x,0,deck(x)+.019,1.004,.12,.028,gr)
    for x in (-18,-9,0,9,18):
        for y in [-W*.5+.29,W*.5-.29]:
            b.box(x,y,deck(x,y)+.106,.393,.45,.229,iv)
    b.end()
    print('BRIDGE',i,k,ctr,flush=True)
print('TWIGS',forks,flush=True)


# Second reference pass. Keep original estimates recoverable where an open approach is visible.
for name,proof in [('F01 · 小乔木.006','A10 S05_1'),('F01 · 庭荫乔木.091','A10 A12'),('F05 · 小乔木.097','A16 S14_1'),('F05 · 庭荫乔木.129','S14_2 A16')]:
    a=s.objects[name];a.hide_render=True;a.hide_viewport=True
    a['VR_review']=proof+' | 画面为开敞前场，隐藏推定树位，未删除'
    for sub in a.children:sub.hide_render=True;sub.hide_viewport=True
# Tapered lime wash on avenue trees, using actual tree scales.
b=Part('Grove','行道树根部涂白','S07 S08 S09 S10 S12_2 | 路侧范围估算',site)
for a in qtrees:
    if a.get('kind')!='行道乔木' or a.hide_render or not(-350<a.location.x<20 and -360<a.location.y<255):continue
    for i,j in [(0,.47),(.47,1.04)]:
        def trunk(h):
            f=(h/a.scale.z+.04)/.3
            return a.matrix_world@V((.018*f,-.027*f,h/a.scale.z)),(.066-.012*f)*a.scale.x
        u,ra=trunk(i);v,rb=trunk(j)
        b.tube(u,v,ra+.006,sg,10,rb+.004)
b.end()
# Distinctive features along the river.
for k in ['H01','H02','H03','H04','H05','H06','H07','H08','H09']:
    a=child(k,'门窗');b=Part(k,'寝室窗套与山墙挑板','A04 A25 S25_1 S25_3 M06 | 同区细部拟合')
    for f in a.data.polygons:
        if '玻璃' not in a.data.materials[f.material_index].name or len(f.vertices)!=4:continue
        x,y,z0=f.center;pts=[a.data.vertices[j].co for j in f.vertices];u=pts[1]-pts[0];w=u.length;h=(pts[2]-pts[1]).length
        b.at(x,y,atan2(u.y,u.x),z0)
        if w<1.55:
            if z0>16:
                b.box(0,-.212,1.39,3.35,.294,.61,red)
                b.box(0,-.263,1.744,3.51,.43,.104,iv)
            continue
        if k in ('H01','H02','H03','H04','H05'):
            for sign in (-1,1):b.box(sign*(w*.5+.116),-.146,.035,.153,.238,h+.37,sg)
            b.box(0,-.254,h/2+.07,w+.41,.345,.113,iv)
        else:
            for j in [-1,0,1]:b.box(.33*w*j,-.548,-h/2+.363,.029,.047,.47,ss)
            b.box(0,-.549,-h/2+.603,w+.14,.05,.049,ss)
    b.end()
# T21: west red elevation with vertical banks, existing glazed roof ends and fitted curb.
b=Part('T21','西面砖墙竖井与采光带','S02_2 A16 M06 | 西立面分格估算');B=b.box
b.at(-25.69,.06,-pi/2+.009)
for j in range(21):
    x=(j-10)*3.99
    B(x,-.414,9.56,1.694 if abs(j)<9 else 3.96,.43,18.93,br)
    if j in [-5,5]:B(x,-.714,9.56,.856,.59,18.91,ash)
for j in range(1,5):B(0,-.319,3.8*j,83.43,.69,.748,br)
B(0,-.426,18.63,83.68,.76,1.02,red)
B(0,-.49,19.235,83.89,.822,.194,iv)
for j in range(-9,9):
    X=(j+.5)*3.99
    for f in range(5):
        h=f*3.8+2.04
        B(X,-.819,h,2.296,.93,3.79,br)
        glazed(b,X,-1.39,h,1.36,1.99,2,pan,ash)
        B(X,-1.337,h-1.043,1.52,.244,.095,gr)
for side in (-1,1):
    B(side*20,-1.456,9.47,.88,.621,18.88,ash)
    B(side*20,-1.746,9.49,.31,.195,18.66,mt)
b.end(.01)
# Library stairs, curtain-wall subframe and limestone coping. Retain existing handrails.
a=child('L01','03 绿色玻璃')
b=Part('L01','四道梯带及中庭檐口','A22 S22_1')
for i in range(29):
    for side in [-1,1]:
        for off in [6.85]:b.box(-11.38+side*off,-26.81-(i+.5)*.365,4.475-i*.165,.638,.364,.037,coal)
b.box(-11.4,-21.85,23.84,14.89,.79,1.03,gr)
b.end()
# Reflect the bright glazing surrounds of P40 and S22.
for k in ['L01','T20','T07','T08','T09']:
    for a in obj[k].children:
        if a.type!='MESH':continue
        for j,m in enumerate(a.data.materials):
            if m==dk and ('阅览翼' in a.name or '门窗' in a.name):a.data.materials[j]=al
            if k=='T20' and m in (red,clay,gr,mat('浅砂岩')):a.data.materials[j]=sg
# Eave seam fan as seen in A25.
b=Part('L03','屋面辐射带与折边','A25 S25_2 P15')
for j in range(144):
    a=j*pi/72;H=19.8+1.75*cos(3*a+.9)+.61*cos(2*a)
    def q(f):return (57*f*sin(a),-59*f*cos(a),24.12+(H-23.44)*f*f+.028)
    for t in np.arange(.12,.9,.06):b.tube(q(t),q(t+.06),.041,al,5)
b.end()

# Multi-bay roof screens and pipes flank the glazed strip in S02_2.
b=Part('T21','采光顶格栅与双侧屋面机组','S02_2 | 按屋顶成组位置估算，设备型号与数量待核')
for side in [-1,1]:
    for j in range(5):
        x=side*12.44;y=-21+j*10.37
        b.box(x,y,19.79,3.25,6.35,1.24,mt)
        for i in range(11):b.box(x+side*1.65,y,19.28+i*.094,.168,6.22,.048,al)
        for dy in (-1.56,1.56):
            b.tube((x,y+dy,20.4),(x,y+dy,20.66),1.286,ash,24)
            b.tube((x,y+dy,20.64),(x,y+dy,20.69),1.025,dk,24)
            for h in range(10):
                ang=pi*h/10
                b.tube((x+cos(ang),y+dy+sin(ang),20.72),(x-cos(ang),y+dy-sin(ang),20.72),.029,ss,5)
    for j in range(2):b.tube((side*(14.4+j*.31),-26,19.73),(side*(14.4+j*.31),27,19.73),.106,al,12)
b.end()
# Recess the existing chemistry portal and the lintel over the doors.
b=Part('T20','侧墙面板与门顶横屏','A13 S11_1')
b.at(-.27,-7.41,-.035)
b.box(0,-1.62,3.53,5.39,.241,.66,coal)
b.box(0,-1.754,3.51,5.26,.062,.49,clay)
for side in (-1,1):
    for i in range(11):b.box(side*3.19,-1.561,.215+i*.427,.32,.113,.405,iv)
b.end(.012)
for a in obj['T20'].children:
    if a.type=='MESH' and '楼层及外墙' in a.name:
        for j,m in enumerate(a.data.materials):
            if m in [iv,br,red,clay,gr]:a.data.materials[j]=sg
# Local indirect fill in the two north-facing deep porches, no physical fixture implied.
fill=group('17 | 日景反射补光 · 估算',s.collection)
for k,pos,at,pwr in [('T21',(-135,-70,9),(-135,-89,6),6300),('T07',(-224,-66,6),(-224,-50,4),2300)]:
    l=bpy.data.lights.new('反射光 '+k,'AREA');l.shape='DISK';l.size=16;l.energy=pwr;l.color=(1,.94,.86)
    a=make(fill,'反射光 '+k,l);a.visible_glossy=False;a.location=pos;a.rotation_euler=(V(at)-V(pos)).to_track_quat('-Z','Y').to_euler();a['estimated']=True
# Reference poses are visual fits (local metres). Preserve the pre-existing time markers.
shots=[
('A07','钟楼正立面',(-5,-2,2.45),(-73,0,22),77),
('S04_1','久久广场',(13.3,-2,2.09),(-65,1,3.79),86),
('A09','东门校训石',(15.5,2,5.98),(50,2,-1.29),57),
('A22','敬文图书馆',(-18,72,6.95),(-18,110,12.81),75),
('A11','静远楼',(-215,10,11.5),(-223,62,36.8),96),
('A10','启与静远楼',(-179,16,-1.16),(-209,40,5.07),73),
('A14','物电学院',(-224,-68,1.58),(-224,-52,6.03),93),
('A16','分析测试中心',(-135,-76,-.35),(-135,-88,4.99),103),
('A13','化学化工学院',(-32.5,-178,3.14),(-32.5,-159,7.3),78),
('A01','东门轴线航拍',(83,1,92),(-73,0,10),59),
('A03','玉泉河与教学区',(-193,-167,111),(-287,67,12),56),
('A04','河西宿舍与桥梁',(-187,-161,111),(-404,-17,3),61),
('A25','体育馆与河西生活区',(-451,54,70),(-476,-51,0),80),
('S02_2','教学区屋顶',(-242,-165,82),(-84,-113,5),91),
('A02','图书馆与北片区',(80,3,101),(-6,141,9),60),
('A08','广场环形铺装',(12.4,-.7,2.21),(1,0,-2.15),87)]
phot=group('16 | TASK06.1 · VR 对照机位',campus);rows=[]
for j,(key,title,pos,look,hf) in enumerate(shots,1):
    name=f'{j:02} · {title}';d=bpy.data.cameras.new(name);a=make(phot,name,d)
    a.location=pos;a.rotation_euler=(V(look)-V(pos)).to_track_quat('-Z','Y').to_euler()
    d.lens=18/math.tan(math.radians(hf*.5));d.clip_start=.12;d.clip_end=6000
    a['VR']=key;a['estimated']=True
    frame=70+j*10;s.timeline_markers.new(name,frame=frame).camera=a
    rows.append(dict(index=j,shot=title,ref=key,camera=name,frame=frame,eye_est=pos,look_est=look,hfov_est=hf))
s.frame_end=rows[-1]['frame'];s.frame_set(80);s.camera=phot.objects[rows[0]['camera']]
bpy.context.view_layer.update()
save(A/'edits.json',dict(log));table(A/'cameras.csv',rows)
save(A/'model.json',details(s))
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,copy=True)
if '--library' in sys.argv:
    # Standalone collection with complete architecture and parent transforms, free of terrain or lights.
    pack=bpy.data.collections.new('QS61 | 建筑装配')
    for k,root in obj.items():
        if k not in log:continue
        col=group(k+' · 精修',pack)
        for a in [root]+list(root.children):col.objects.link(a)
    bpy.data.libraries.write(str(A/'QS61_Architecture.blend'),{pack},fake_user=True,compress=True)
print('SAVED',output.stat().st_size,flush=True)
