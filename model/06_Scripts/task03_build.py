"""TASK03 · QS_LOCAL_01 | Blender 5.0.1 background. Does not run the earlier generators.
The reference geometry is reconstructed from photographs, not a measured survey.
"""
from pathlib import Path
import bpy,math,random,json,os,sys,hashlib
from math import atan2,pi,sin,cos,sqrt,radians
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from collections import defaultdict
R=Path(__file__).resolve().parents[1];D=R/'03_Model';L=D/'Landmarks';L.mkdir(exist_ok=True)
temp=Path(os.environ['TEMP'])/'QS03';temp.mkdir(exist_ok=True)
assert bpy.app.version[:3]==(5,0,1) and bpy.app.background
master=D/'JSNU_Campus_Master.blend'
db={a['id']:a for a in json.loads((R/'02_Buildings/building_inventory.json').read_text('utf8'))}
plan=json.loads((R/'01_Site/site_plan.json').read_text('utf8'))
f={v['id']:v for v in plan['features']}
names={'F18':('East_Gate','校园东门'),'T02':('Bell_Tower','钟楼'),'L01':('Library','敬文图书馆'),'L03':('Gymnasium','体育馆'),'F26':('Qidiao_Sculpture','启雕塑'),'T09':('Jingyuan','静远楼'),'L04':('Natatorium','游泳馆')}
refs=dict(F18='P06 W2 V4 W8',T02='N2 N3 P13 P06 W1 W4',L01='P40 N7 W1 W2',L03='P15 N5 P14 P25 W10',F26='P21 V6 W7 W9',T09='P01 P00 W3 W9',L04='P10 P14 P26 P36 W10')
assert {b['id'] for b in db.values() if b['lod']=='LOD3' and b['status']=='已确认'}==set(names)-{'F18','F26'}
def find(s,k):return next(o for o in s.objects if o.get('building_id')==k or o.get('feature')==k)
bpy.ops.wm.open_mainfile(filepath=str(master),load_ui=False)
src=bpy.context.scene;pos={k:tuple(find(src,k).location) for k in names if k!='F26'}
assert f['F26']['xy_m_est']=='UNKNOWN'
# M06, candidate paving joint in courtyard, W9 aligns sculpture and tower. No existing anchor.
sx,sy=plan['frame']['ground_m_per_pixel_est'];qx,qy=(2647-2891)*sx,(813-781)*sy
terrain=next(o for o in src.objects if 'sample_count' in o)
bv=BVHTree.FromObject(terrain,bpy.context.evaluated_depsgraph_get())
qz=bv.ray_cast((qx,qy,350),(0,0,-1))[0].z
pos['F26']=(qx,qy,qz)
print('ANCHORS',pos,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
# Local front is -Y. Clock, sign and statue face east for presentation (statue azimuth provisional).
angles={'F18':90,'T02':90,'F26':90,'L03':139,'T09':-3}
def col(name,parent=None):
    c=bpy.data.collections.new(name)
    if parent:parent.children.link(c)
    return c
def ob(c,n,d,loc=(0,0,0)):
    o=bpy.data.objects.new(n,d);c.objects.link(o);o.location=loc;return o
def mat(n,hexval,rough=.56,metal=0,scale=0,bump=0):
    # Hex palette stored in sRGB. Small-scale noises model mineral grain and metal roughness.
    rgb=tuple((v/255)**2.2 for v in bytes.fromhex(hexval))
    m=bpy.data.materials.new('QS3 · '+n);m.use_nodes=True;m.diffuse_color=(*rgb,1)
    nt=m.node_tree;bs=next(a for a in nt.nodes if a.type=='BSDF_PRINCIPLED');inp=bs.inputs
    inp['Base Color'].default_value=(*rgb,1);inp['Metallic'].default_value=metal;inp['Roughness'].default_value=rough
    if scale:
        p=nt.nodes.new('ShaderNodeTexCoord');ns=nt.nodes.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=scale;ns.inputs['Detail'].default_value=4
        nt.links.new(p.outputs['Object'],ns.inputs['Vector'])
        cr=nt.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=tuple(v*.59 for v in rgb)+(1,);cr.color_ramp.elements[1].color=tuple(v*1.15 for v in rgb)+(1,)
        nt.links.new(ns.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],inp['Base Color'])
        if bump:
            b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.24;b.inputs['Distance'].default_value=bump
            nt.links.new(ns.outputs[0],b.inputs['Height']);nt.links.new(b.outputs[0],inp['Normal'])
    return m
ivory=mat('象牙白石材','E6D8BC',.48,0,4,.014);white=mat('浅色铝板','E2E5DF',.32,.32)
stone=mat('暖色花岗岩','D6BFA3',.57,0,16,.017);gray=mat('青灰花岗岩','8D979F',.49,0,10,.012)
dark=mat('深色窗框','23343B',.28,.57);black=mat('磨光黑花岗岩','26232A',.21,.23,24,.005)
gold=mat('金属题字','F3BD59',.26,.72);steel=mat('拉丝钢','BDC6CC',.265,.79,28,.001)
shiny=mat('镜面钢','E4E7E7',.15,.9)
red=mat('钟楼陶土红','AD5035',.66,0,5,.016);brick=mat('暗红陶板','843C2E',.68,0,12,.009)
scarlet=mat('朱红烤漆','CC221A',.27,.31);blue=mat('蓝色钟盘','06478B',.26,.27)
graph=mat('金属压顶','55626A',.38,.63);shadow=mat('窗洞背衬','111E26',.87)
slab=mat('水磨石','ABA9A2',.6,0,14,.025);pink=mat('红色台阶','995340',.5,0,8,.013)
glass=[mat('反射玻璃 '+str(j),c,.13+.023*(j%3),.49) for j,c in enumerate(['295466','254458','537887','354F59','477184','1D393D'])]
teal=mat('绿色幕墙','165D56',.17,.41);glass2=mat('淡蓝幕墙','709EAC',.2,.47)
for m in glass+[teal,glass2]:
    bs=next(a for a in m.node_tree.nodes if a.type=='BSDF_PRINCIPLED')
    bs.inputs['Coat Weight'].default_value=.63;bs.inputs['Coat Roughness'].default_value=.085
    bs.inputs['Transmission Weight'].default_value=.14
lawn=mat('草坪','668244',.86,0,3,.044);soil=mat('花土','4F3B2A',.92,0,6,.03)
bark=mat('树皮','604837',.9,0,9,.025)
leaves=[mat('树叶 '+str(j),c,.78,0,2) for j,c in enumerate(['304C21','547233','709338','45652A','819E4B','283F25'])]
pool=mat('浅水池','548C92',.12,.46,1.1,.02)
rand=random.Random(3127)
V=Vector;identity=Matrix.Identity(4)
class Batch:
    def __init__(self,c,root=None):self.c=c;self.root=root;self.parts=defaultdict(lambda:[[],[],[]]);self.m=identity;self.tag='01 主体'
    def part(self,n):self.tag=n
    def set(self,x=0,y=0,z=0,r=0):
        self.m=Matrix.Translation((x,y,z))@Matrix.Rotation(r,4,'Z')
    def geo(self,v,faces,material):
        a,b,d=self.parts[self.tag];i=len(a)
        a.extend(tuple(self.m@V(p)) for p in v)
        b.extend([tuple(i+j for j in f) for f in faces]);d.extend([material]*len(faces))
    def box(self,x,y,z,w,d,h,m,rot=0):
        assert min(w,d,h)>0,(w,d,h)
        a,b=cos(rot),sin(rot)
        self.geo([(x+i*w*.5*a-j*d*.5*b,y+i*w*.5*b+j*d*.5*a,z+k*h*.5) for k in [-1,1] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def loft(self,rings,m,cap=True,close=True):
        n=len(rings[0]);d=n*(len(rings)-1)
        f=[(i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n) for i in range(0,d,n) for j in range(n if close else n-1)]
        if cap:f.extend([tuple(reversed(range(n))),tuple(range(d,d+n))])
        self.geo(sum(rings,[]),f,m)
    def pole(self,a,b,r,m,n=10,r2=None):
        a,b=V(a),V(b);ax=(b-a).normalized();e=ax.orthogonal().normalized();v=ax.cross(e)
        ring=[e*cos(2*pi*i/n)+v*sin(2*pi*i/n) for i in range(n)]
        self.loft([[p+q*s for q in ring] for p,s in [(a,r),(b,r if r2 is None else r2)]],m)
    def flush(self,bev=0):
        for n,(v,f,d) in self.parts.items():
            if not f:continue
            me=bpy.data.meshes.new(self.c.name+' '+n);me.from_pydata(v,[],f);me.update()
            lookup=dict.fromkeys(d)
            for i,m in enumerate(lookup):me.materials.append(m);lookup[m]=i
            me.polygons.foreach_set('material_index',[lookup[a] for a in d])
            o=ob(self.c,me.name,me);o.parent=self.root
            if bev and len(f)<26000:
                mod=o.modifiers.new('微倒角','BEVEL');mod.width=bev;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.65;mod.harden_normals=True
        self.parts.clear()
font=bpy.data.fonts.load('C:/Windows/Fonts/STXINGKA.TTF')
def text3(b,s,x,y,z,w,h,m,depth=.05,rot=0):
    cu=bpy.data.curves.new('字模','FONT');cu.body=s;cu.font=font;cu.align_x='CENTER';cu.align_y='CENTER';cu.resolution_u=7
    cu.extrude=depth;cu.bevel_depth=.007;cu.bevel_resolution=2
    tmp=ob(bpy.context.scene.collection,'temp',cu)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(tmp.evaluated_get(dg));vs=[p.co.copy() for p in me.vertices]
    assert vs,s
    mn=[min(v[i] for v in vs) for i in range(3)];mx=[max(v[i] for v in vs) for i in range(3)]
    for v in me.vertices:
        for j,a in enumerate((w,h,depth)):v.co[j]=(v.co[j]-(mn[j]+mx[j])/2)*a/(mx[j]-mn[j])
    me.name='浮雕 · '+s;me.materials.clear();me.materials.append(m)
    obj=ob(b.c,'铭文 · '+s,me,(x,y,z));obj.rotation_euler=(pi/2,0,rot);obj.parent=b.root
    bpy.data.objects.remove(tmp,do_unlink=True);bpy.data.curves.remove(cu)
def stairs(b,x,y,z,w,count,rise,run,m,rail=True):
    for i in range(count):
        b.box(x,y-(i+.5)*run,z-i*rise-.5*(z-i*rise+2),w,run,z-i*rise+2,m)
        b.box(x,y-(i+.97)*run,z-i*rise-.028,w,.055,.055,ivory)
    if rail:
        for side in [-1,1]:
            X=x+side*(w/2-.21)
            for i in range(0,count+1,3):b.pole((X,y-i*run,z-i*rise-.15),(X,y-i*run,z-i*rise+.94),.036,steel)
            for h in (.28,.58,.94):b.pole((X,y,z+h),(X,y-count*run,z-count*rise+h),.039 if h>.9 else .022,steel)
def pane(b,x,y,z,w,h,n=3,frame=dark,matl=None):
    # Face at y. Outside is -Y. Recessed glazing and distinct sash, lintel, jambs, sill.
    B=b.box;B(x,y+.185,z,w,.04,h,shadow);B(x,y+.116,z,w,.029,h,matl or rand.choice(glass))
    for i in range(n+1):B(x-w*.5+w*i/n,y+.032,z,.055,.148,h,frame)
    for f in [-.5,.22,.5]:B(x,y+.036,z+h*f,w,.13,.056,frame)
    B(x,y-.018,z-h*.5-.045,w+.12,.32,.09,ivory)
def facade(b,w,H,n,levels,main,z0=0,ratio=.73,glh=.56,frame=dark):
    # Alternating wall strips surround true openings, without a solid wall behind the glass.
    B=b.box; pitch=w/n;stage=H/levels;ww=pitch*ratio;wh=stage*glh
    for i in range(levels):
        z=z0+i*stage;lower=(stage-wh)*.59
        B(0,.19,z+lower/2,w,.38,lower,main)
        top=stage-lower-wh;B(0,.19,z+stage-top/2,w,.38,top,main)
        for j in range(n+1):
            a=(pitch-ww)*(.5 if j in [0,n] else 1)
            B(-w/2+j*pitch+(a/2 if j==0 else -a/2 if j==n else 0),.19,z+lower+wh/2,a,.38,wh,main)
            if j<n:pane(b,-w/2+(j+.5)*pitch,0,z+lower+wh/2,ww,wh,max(2,round(ww/.97)),frame)
def glasswall(b,x,y,z,W,H,n,r,m,frame=steel):
    B=b.box;B(x,y+.22,z,W,.12,H,shadow)
    for i in range(n):
        for j in range(r):B(x-W/2+(i+.5)*W/n,y+.077,z-H/2+(j+.5)*H/r,W/n-.014,.06,H/r-.012,m if m else rand.choice(glass))
    for i in range(n+1):B(x-W/2+i*W/n,y,z,.054,.136,H,frame)
    for i in range(r+1):B(x,y,z-H/2+i*H/r,W,.133,.053,frame)
def portal(b,x,y,z,W):
    B=b.box
    glasswall(b,x,y,z+1.86,W,3.72,8,2,glass[0])
    for j in [-1,1]:
        for j2 in [-1,1]:
            xx=x+j*W/4+j2*.11
            b.pole((xx,y-.154,z+.74),(xx,y-.154,z+1.78),.024,steel)
        B(x+j*W/4,y-.07,z+.15,W/2,.09,.24,steel)
def podium(b,x,y,w,d,z,matl=gray):
    b.box(x,y,(z-7)/2,w,d,7+z,matl)
    b.box(x,y,z-.09,w+.24,d+.24,.18,slab)
def framebox(b,x,y,w,d,z,m):
    for s in (-1,1):
        b.box(x+s*w/2,y,z,.19,d,.67,m);b.box(x,y+s*d/2,z,w,.19,.67,m)
def led(b,x,y,z,w,h):
    b.box(x,y,z,w,.42,h,dark)
    for j in range(8):b.box(x,y-.22,z-h/2+.08+j*h/8,w,.08,.04,graph)


def gate(b):
    B=b.box
    b.part('01 岛台与石材收边')
    podium(b,0,0,19,4.6,.21,pink)
    B(0,0,.23,18.8,4.38,.07,soil)
    for i in [-1,1]:
        B(0,i*2.24,.25,19,.17,.21,pink)
        B(i*9.42,0,.25,.16,4.54,.21,pink)
    b.part('02 干挂分块与侧翼')
    def course(w1,w2,z1,z2,d,n,m):
        for i in range(n):
            a=i*2/n-1;c=a+2/n
            b.loft([[(w*a+.008,-d,z),(w*c-.008,-d,z),(w*c-.008,d,z),(w*a+.008,d,z)] for w,z in ((w1,z1),(w2,z2))],m)
    course(8.87,8.48,.24,1.94,.445,16,gray)
    course(5.8,5.15,.24,2.32,.58,10,black);course(5.15,5.1,2.331,2.50,.59,10,black)
    for i,ch in enumerate('江苏师范大学'):text3(b,ch,(i-2.5)*1.17,-.621,1.45,.98 if i!=1 else 1.05,1.17,gold,.08)
    b.part('03 低篱')
    for s in [-1,1]:
        for i in range(158):
            x=-9.05+i*.115
            B(x,1.36*s,.43,.16,1.32,.39,leaves[1])
            for j in range(9):
                y=s*(.8+j*.14)
                B(x+rand.uniform(-.06,.06),y+rand.uniform(-.05,.05),rand.uniform(.57,.66),.17,.16,rand.uniform(.1,.2),rand.choice(leaves[0:4]),rand.random())
        B(s*8.96,0,.41,.61,1.58,.41,leaves[1])
    for i,ch in enumerate('崇德厚学励志敏行'):
        text3(b,ch,(3.5-i)*1.043+(.19 if i<4 else -.19),.621,1.45,.826,.998,gold,.078,pi)
    b.flush(.013)
    # The road opening stays at F18. The inscription is a separate element inward of the piers.
    for o in b.c.objects:
        if o.parent==b.root:o.location+=V((0,19,1.16))
    b.part('04 成对圆柱与叠涩柱头')
    for side in [-1,1]:
        x=side*8.54
        podium(b,x,0,3.59,3.58,.55,gray)
        for p in (-1,1):
            for q in (-1,1):
                a=x+.825*p;c=q*.838
                for z,z2,r,r2,m in [(.55,.89,.61,.61,black),(.89,1.18,.61,.58,gray),(1.18,6.66,.53,.473,stone),(6.66,6.83,.51,.54,ivory),(6.83,7.06,.55,.66,stone),(7.06,7.23,.66,.67,ivory)]:
                    b.pole((a,c,z),(a,c,z2),r,m,32,r2)
                for j in range(1,5):
                    z=1.18+j*1.095
                    b.pole((a,c,z),(a,c,z+.014),.54-j*.011,gray,32)
                B(a,c,7.25,1.41,1.42,.184,stone)
        for z,w,h,m in [(7.39,3.65,.21,ivory),(7.73,3.49,.56,stone),(8.06,3.86,.124,ivory),(8.17,3.71,.101,stone)]:
            B(x,0,z,w,w,h,m)
        b.part('05 门房 · 开窗及石檐')
        x=side*15.66;podium(b,x,0,5.21,4.7,.65,stone)
        for a,dy,rt in [(x,-2.32,0),(x,2.32,pi),(x-2.55,0,-pi/2),(x+2.55,0,pi/2)]:
            b.set(a,dy,0,rt)
            if rt==-side*pi/2:portal(b,0,0,.65,4.46)
            else:facade(b,5.16 if dy else 4.61,3.72,2,1,stone,.65,.82,.69,steel)
            b.set()
        B(x,0,4.47,5.97,5.49,.34,ivory);B(x,0,4.79,5.74,5.18,.35,stone)
        framebox(b,x,0,5.37,4.89,5.04,stone)
        b.part('04 成对圆柱与叠涩柱头')
def bell(b):
    B=b.box
    b.part('01 勒脚 门廊 花岗岩踏步')
    podium(b,0,0,39,18,1.05)
    stairs(b,0,-9.13,1.05,18,8,.15,.4,pink)
    portal(b,0,-6.91,1.05,9.6)
    for s in (-1,1):
        b.set(11.4*s,-6.9);facade(b,13.2,4.9,4,1,stone,1.05);b.set()
        for i in range(3):
            x=s*(1.96+i*3.92)
            B(x,-8.24,3.53,.52,.56,5,ivory);B(x,-8.24,1.22,.64,.69,.4,pink)
    B(0,-6.69,5.36,9.61,.41,1.18,ivory)
    B(0,-8,5.92,37,3.7,.49,stone);B(0,-9.8,6.38,18,.56,1.27,ivory)
    b.part('02 赤陶竖板与深窗槽')
    B(0,1.1,18.5,35,14.8,25,brick)
    for j in range(9):
        x=(j-4)*3.92
        b.loft([[(x-1.43,-8.83,z),(x+1.43,-8.83,z),(x+1.35,-6.22,z),(x-1.35,-6.22,z)] for z in (6.13,31)],red)
        for s in (-1,1):B(x+s*1.30,-8.84,18.54,.023,.025,24.72,brick)
        if j==8:continue
        x+=1.96
        for s in (-1,1):B(x+.393*s,-7.71,18.52,.277,2.1,24.94,ivory)
        for i in range(7):
            z=6.13+i*3.55
            B(x,-7.6,z+.65,.57,1.97,1.3,stone);pane(b,x,-8.23,z+2.425,.52,2.25,1)
            if i in (1,3,5) and j in (1,3,4,6):
                B(x,-8.89,z+.78,.78,.52,.67,ivory)
                b.pole((x,-9.15,z+.78),(x,-9.18,z+.78),.241,graph,20)
                for l in range(-3,4):B(x+l*.055,-9.19,z+.78,.018,.024,.40,steel)
    B(0,-8,31.45,37,2.75,1.45,ivory)
    for j in range(10):B((j-4.5)*3.92,-8.1,31.43,.26,3.06,1.67,stone)
    for s in [-1,1]:
        B(18.91*s,.32,17.2,3.61,17.2,32.4,ivory)
        B(18.91*s,.32,33.46,3.67,17.32,.2,stone)
        B(19*s,2,33.83,.73,.71,.63,steel)
        b.set(20.75*s,.34,0,s*pi/2);facade(b,15.8,29,4,8,stone,1.06,.45);b.set()
        B(28.1*s,4.56,9,14.78,8.91,20,brick)
        b.set(28.1*s,-.31);facade(b,14.6,17.99,6,5,red,1,.66);b.set()
        for i in range(19):B((21.1+.53*i)*s,-.53,10,.17,.87,18.63,ivory)
    b.set(0,9,0,pi);facade(b,34.4,30.6,10,8,red,1);b.set()
    B(0,0,31.76,35,18,.62,slab);framebox(b,0,0,35,18,32.27,ivory)
    b.part('03 叠檐 机房')
    B(0,0,33.54,14,13,3,stone);glasswall(b,0,-6.84,33.75,13.88,2.13,15,2,glass[3])
    for i in (-3,-1,1,3):B(i*1.92,-6.95,33.62,.45,1,3.31,ivory)
    B(0,0,35.33,15.6,15,1.45,ivory);B(0,0,36.14,16,15.4,.21,stone)
    B(0,0,37.22,6.6,7,2.1,stone);B(0,0,38.44,8.4,8.6,1.45,ivory)
    B(0,0,43.64,5.57,5.79,9,ivory)
    for s in [-1,1]:B(s*2.72,0,43.87,.56,6.78,9.61,ivory)
    B(0,0,47.63,5.37,6.49,1.02,stone)
    B(0,-2.91,40.45,4.49,.1,2.48,stone);B(0,-2.99,40.42,4.21,.11,2.15,ivory)
    b.part('04 蓝钟面 时标 双针 天线')
    B(0,-3.015,44.49,4.8,.29,5.21,graph);B(0,-3.18,44.49,4.58,.092,4.94,blue)
    for i in range(12):
        a=pi*i/6;pt=lambda r:(r*sin(a),-3.27,44.49+r*cos(a))
        b.pole(pt(1.47 if i%3==0 else 1.61),pt(1.96),.083 if i%3==0 else .051,white)
    for a,r,y in [(245,1.21,-3.37),(60,1.81,-3.48)]:
        b.pole((0,y,44.49),(r*sin(radians(a)),y,44.49+r*cos(radians(a))),.106,white,10,.047)
    b.pole((0,-3.2,44.49),(0,-3.6,44.49),.159,gold,20)
    b.pole((0,0,48),(0,0,52),.109,graph);b.pole((0,0,51.19),(0,0,52.47),.218,white)
def library(b):
    B=b.box
    b.part('01 东西阅览翼 花岗岩窗格')
    # Staggered wings, sunken roof court and rear reading block.
    def wing(x,y,w,d,n,h=19.8):
        podium(b,x,y,w,d,.35)
        for r,X,Y,W,N in [(0,x,y-d/2,w,n),(pi,x,y+d/2,w,n),(pi/2,x+w/2,y,d,round(d/6)),(-pi/2,x-w/2,y,d,round(d/6))]:
            b.set(X,Y,0,r);facade(b,W,h,N,4,stone,.35,.697,.53)
            for i in range(N+1):
                B((i-N/2)*W/N,-.04,h/2+.35,.25,.123,h,stone)
            for i in range(4):
                z=.35+(i+.91)*h/4
                B(0,-.021,z,W,.037,.052,gray)
            b.set()
        for i in range(1,5):B(x,y,.27+h*i/4,w-.27,d-.28,.23,slab)
        B(x,y,h+.55,w+.17,d+.13,.51,stone);framebox(b,x,y,w,d,h+.99,stone)
        for i in range(int(w/2)):B(x-w/2+1+i*2,y,h+.819,.039,d,.046,gray)
    wing(-42,-12.27,35.98,23,4)
    wing(22,-20.9,52,21,6)
    b.part('02 北翼与天井')
    wing(-7,19,99,19,14,19.25)
    wing(34.9,-.44,14,19.9,3);wing(-44,4.42,18,10.33,3)
    b.part('03 绿色玻璃中庭与雨棚')
    podium(b,-14,-13.7,20,26,4.45,stone)
    B(-11.4,-10,14.23,14.73,21.5,19.61,stone)
    glasswall(b,-11.38,-21.11,16.12,14.75,14.44,16,8,teal,dark)
    glasswall(b,-11.38,-21.51,18.12,7.2,10.81,8,6,glass2,white)
    portal(b,-11.38,-21.17,4.45,9)
    for s in (-1,1):glasswall(b,-11.38+5.95*s,-21.14,6.33,2.86,3.72,4,2,glass[1])
    for i in [-1,1]:b.pole((-11.38+5.29*i,-26,4.38),(-11.38+5.29*i,-26,9.82),.231,steel,16)
    B(-11.38,-24,9.24,15.14,7.05,.76,graph);B(-11.38,-27.58,9.25,15.16,.16,.93,steel)
    B(-11.38,-21,23.93,14.75,1.53,1.68,stone)
    B(-21.395,-14,12,5.2,23,29,stone)
    for i,ch in enumerate('敬文图书馆'):text3(b,ch,-21.13,-25.609,23.22-i*2.68,1.34,1.54,gold,.21)
    for i in range(11):B(-21.38,-25.511,1+i*2.32,5.2,.018,.031,gray)
    stairs(b,-11.38,-26.81,4.45,14.34,29,.165,.365,stone)
    for x in [-14.15,-9.11]:
        b.pole((x,-26.82,5.41),(x,-36.7,.96),.057,steel)
        for j in range(10):b.pole((x,-26.82-j*1.095,4.4-j*.495),(x,-26.82-j*1.095,5.41-j*.495),.043,steel)
    b.part('04 屋面构筑物')
    for x,y,z,w in [(12,-15,20.62,13),(-11,-10,24.01,9),(26,19,20.05,11),(-42,18,20.05,7)]:
        B(x,y,z+1.39,w,6,2.8,stone);B(x,y,z+2.86,w+.48,6.5,.24,ivory);led(b,x,y-3.18,z+1.44,w*.61,1.5)


def gym(b):
    B=b.box;N=144
    def ring(rx,ry,h):
        return [(rx*sin(t),-ry*cos(t),h(t) if callable(h) else h) for t in [i*2*pi/N for i in range(N)]]
    b.part('01 石质基座与大台阶')
    b.loft([ring(47,48,-7),ring(47,48,4.25)],gray)
    b.loft([ring(51,52,3.4),ring(51,52,4.25)],slab)
    podium(b,0,-49.5,35,6.6,4.24)
    stairs(b,0,-52.92,4.24,34.8,31,.163,.38,stone)
    def height(a):return 19.8+1.75*cos(3*a+.9)+.61*cos(2*a)
    b.part('02 弧幕墙 圆柱 竖向铝板')
    for j in range(N):
        a=(j+.5)*2*pi/N;w=2*pi*43.6/N
        b.set(43*sin(a),-44*cos(a),0,a)
        if j not in (141,142,143,0,1,2):
            H=height(a)-4.22
            panel=j%12 in [2,3,4,6,7,8] and j not in (140,3)
            glasswall(b,0,0,H/2+4.24,w,H,1,8,white if panel else glass2)
        else:
            H=height(a)-8.03
            glasswall(b,0,0,H/2+8.03,w,H,1,7,glass2)
            portal(b,0,0,4.24,w)
        if j%6==3:
            b.pole((0,-.53,4.22),(0,-.53,height(a)+.14),.438,ivory,28)
        b.set()
        if j%3==1:
            b.pole((49*sin(a),-50*cos(a),-1),(49*sin(a),-50*cos(a),3.48),.37,gray,16)
        if 8<=j<N-8:
            b.set(50.5*sin(a),-51.5*cos(a),0,a)
            B(0,0,4.76,2.23,.07,.99,glass2);B(1.06,0,4.81,.063,.11,1.15,steel);B(0,0,5.36,2.28,.09,.079,steel)
            b.set()
    b.part('03 波形飞檐与屋面分缝')
    def roof(f,a):return 24.12+(height(a)-23.44)*f*f
    # Convex roof surface and underside, closed at eave.
    b.loft([ring(57*f,59*f,lambda a:roof(f,a)) for f in (1,.90,.78,.66,.54,.42,.3,.18,.06,.001)],white,False)
    b.loft([ring(57,59,height),ring(57,59,lambda a:height(a)+.68)],white,False)
    b.loft([ring(57*f,59*f,lambda a:roof(f,a)-.7) for f in (.06,.3,.54,.75,.9,1)],ivory,False)
    b.loft([ring(.09,.09,23.39),ring(.09,.09,24.12)],white)
    for j in range(N):
        a=j*2*pi/N
        pt=lambda f:(57*f*sin(a),-59*f*cos(a),roof(f,a))
        b.pole(pt(.91),pt(1),.025,gray,6)
        b.pole(pt(1),(57*sin(a),-59*cos(a),height(a)),.025,gray,6)
        if j%4==0:
            x,y,z=pt(.87);b.pole((x,y,z-.81),(x,y,z-.67),.209,graph,14)
    b.part('04 入口钢玻璃雨棚')
    for j in range(20):
        a=(j-9.5)*.026
        b.set(48*sin(a),-49*cos(a),0,a)
        B(0,1.7,8.61,1.36,6.9,.149,glass2);B(.62,1.73,8.48,.069,6.91,.16,white)
        B(0,-1.74,8.59,1.36,.13,.21,steel)
        if j%5==2:b.pole((0,-1.59,8.71),(0,5.43,11.79),.042,steel)
    b.set()
def swim(b):
    B=b.box
    b.part('01 门厅及池厅围护')
    podium(b,0,0,57,72,.74)
    for s in [-1,1]:
        b.set(0,-35.9*s,0,0 if s==1 else pi)
        glasswall(b,0,.04,7.77,55,14,32,7,glass[0])
        
        for j in range(-12,13):
            h=6.5+15*sqrt(1-((abs(j)*2+.52)/30)**2)-14.64
            if h>.01:B(j*2,.2,14.65+h/2,2,.26,h,gray)
        for j in [-1,1]:
            B(j*17,-1.18,9.37,8,2.94,8.92,glass[3])
            for i in range(9):B(j*17,-2.76,5.65+i*.89,8.9,.79,.19,steel)
        portal(b,0,-.38,.74,11)
        B(0,-2,4.66,15,4.6,.23,white)
        for x in (-5.6,5.6):b.pole((x,-3.67,.74),(x,-3.67,4.6),.16,steel,16)
        stairs(b,0,-.61,.74,13,13,.147,.42,slab)
        b.set(28.6*s,0,0,s*pi/2);facade(b,71,7,18,2,gray,.74);b.set()
    b.part('02 连续拱壳与天窗带')
    def hoop(y,d,depth,material):
        def point(t,r):return (r*sin(t),y,6.5+(r-15)*cos(t))
        a=[(i/64-.5)*3.32 for i in range(65)]
        pts=[point(t,30) for t in a]+[point(t,30-depth) for t in a[::-1]]
        b.loft([pts,[(x,y+d,z) for x,y,z in pts]],material)
    for j in range(80):
        y=j-40
        hoop(y,.985,.49,glass[1] if 14<=j<=65 and j%5 in (0,1) else white)
        if j%5==0:hoop(y-.18,.29,-.16,steel)
    for y in (-40,39):hoop(y,1,1.4,ivory)
    for j in range(-16,17):
        x=j*1.48;z=6.48+13.63*sqrt(1-(x/28.6)**2)
        B(x,-37.8,z,.16,4.52,.41,white)
def jingyuan(b):
    B=b.box
    b.part('01 底层架空与门廊')
    podium(b,2,0,31,46,.61);B(2,0,3.12,27,39,5.16,stone)
    portal(b,2,-19.83,.61,11)
    for x in [-11,-6,10,15]:B(x,-21.7,3.16,.74,.88,5.14,ivory)
    B(2,-22.48,4.79,15,6,.4,graph);stairs(b,2,-23.12,.61,13,9,.152,.39,slab)
    b.part('02 折面连续带窗及横向挑檐')
    for s in (-1,1):
        for p in (-1,1):
            b.set(2+p*7.61,-22.32*s,0,(0 if s==1 else pi)+p*s*.086)
            facade(b,15.3,61.2,3,17,ivory,5.71,.939,.59,steel)
            for i in range(18):B(0,-.286,5.74+3.6*i,15.34,.89,.239,ivory)
        b.set(17.21 if s==1 else -13.21,0,0,pi/2*s)
        facade(b,15,61.2,3,17,ivory,5.71,.88,.54,steel)
        for p in [-1,1]:
            B(14.58*p,.67,36.32,14.2,1.38,61.2,ivory)
            B(8.61*p,-.19,36.46,2,.75,64.31,stone)
            for i in range(17):pane(b,p*10.67,-.31,7.6+3.6*i,1.32,1.61,2)
        for i in range(18):B(0,-.28,5.74+3.6*i,43.5,.92,.221,ivory)
        b.set()
    for i in range(18):B(2,0,5.71+3.6*i,30.34,43.28,.21,slab)
    b.part('03 屋顶女儿墙')
    B(2,0,67.48,30.6,44,1.35,ivory);framebox(b,2,0,30.5,44,68.36,stone)
    B(2,0,69,16,16,2.45,stone);B(2,0,70.25,16.5,16.5,.24,ivory)


def sculpture(b):
    B=b.box
    b.part('01 黑石基座')
    podium(b,0,0,4.56,4.56,.12,black)
    B(0,0,.449,4.49,4.49,.71,black);B(0,0,1.415,3.71,3.71,1.22,black)
    text3(b,'启',0,-1.914,1.44,.91,.87,gold,.116)
    b.part('02 弧卷 双页')
    def leaf(t,u,side):
        x=-.91+.22*t+side*(1.79 if side==1 else .43)*u+.12*sin(t*pi)
        y=-.39-.46*sin(pi*u*.86)+.21*t if side==1 else -.25*u-.36+.21*t
        z=1.98+t*(10.43+.81*sqrt(u)+.17*sin(u*pi) if side==1 else 10.45+.52*u)
        return V((x,y,z))
    def skin(rows,depth,m):
        b.loft([row+[p+V(depth) for p in row[::-1]] for row in rows],m)
    for side in [1,-1]:
        rows=[[leaf(t/16,u/32,side) for u in range(33)] for t in range(17)]
        skin(rows,(0,.3,0),steel)
        for u in (0,1):
            for i in range(16):b.pole(rows[i][32*u],rows[i+1][32*u],.041,shiny,12)
    b.pole((0,.09,2.01),(0,.09,11.85),.96,steel,60,.69)
    rows=[]
    for i in range(35):
        t=i/34
        rows.append([V((-1.03+2.26*u/24,-1.03-.23*sin(pi*u/24),2+.62*u/24+t*(9.94-9.91*u/24))) for u in range(25)])
    skin(rows,(0,.18,0),steel)
    for i in range(34):b.pole(rows[i][0],rows[i+1][0],.038,shiny)
    for i,ch in enumerate('江苏师范大学'):text3(b,ch,.27,-.739-(i*.015),11.77-.627*i,.436,.526,scarlet,.211)
    b.part('03 飘带双叉')
    def ribbon(Y,Z,length,dz,phase):
        rows=[]
        for i in range(105):
            t=i/104;theta=.35+.76*sin(t*3.7*pi+phase)+.09*cos(7*t)
            x=-1.27+length*t
            y=Y+.29*sin(2*pi*t+phase)+.47*t*t
            z=Z+dz*(.27*t+.73*t**3)+.121*sin(4*pi*t-.7)+.071*cos(9*pi*t)
            e=V((-.049,.202*sin(theta),.201*cos(theta)));a=V((0,.058*cos(theta),-.058*sin(theta)))
            p=V((x,y,z));rows.append([p-e-a,p-e+a,p+e+a,p+e-a])
        b.loft(rows,scarlet)
    ribbon(-1.51,7.65,6.75,1.83,.57)
    ribbon(.52,7.79,5.35,3.14,1.76)
    for i in range(20):
        a=i*pi/20;c=(i+1)*pi/20
        b.pole((-1.27-.17*sin(a),-.267-1.1*cos(a),7.61),(-1.27-.17*sin(c),-.267-1.1*cos(c),7.61),.158,scarlet,12)
models=dict(F18=gate,T02=bell,L01=library,F26=sculpture,L03=gym,T09=jingyuan,L04=swim)


# Context is only linked to the architectural presentation scenes.
def tree_mesh(pine,index):
    b=Batch(None);r=rand.uniform
    b.pole((0,0,0),(0,0,.97 if pine else .77),.020,bark,9,.003)
    for j in range(78 if pine else 28):
        t=j/(78 if pine else 28);a=j*2.4
        z=.18+.79*t if pine else .41+.5*t
        w=(1-t)**.68*r(.145,.235) if pine else r(.09,.314)*sqrt(1-(2*t-1)**2*.67)
        dx,dy=w*cos(a),w*sin(a)
        b.pole((0,0,z-(.021 if pine else .191)),(dx,dy,z),.006,bark,5,.001)
        for k in range(6 if pine else 10):
            q=r(.38,1.09) if pine else r(.73,1.11)
            x=dx*q+r(-.036,.036);y=dy*q+r(-.036,.036);h=z+r(-.043,.019)
            R0=r(.019,.055) if pine else r(.049,.112)
            m=leaves[rand.choice([0,3,5,5] if pine else [0,1,3,index%5])]
            # Angular, irregular clusters under small leaf sprays.
            vs=[(x,y,h-R0*.43)]+[(x+R0*cos(l*1.047)*r(.64,1.14),y+R0*sin(l*1.047),h+r(-.2,.2)*R0) for l in range(6)]+[(x,y,h+R0*.63)]
            b.geo(vs,[(0,l%6+1,l) for l in range(1,7)]+[(7,l,l%6+1) for l in range(1,7)],m)
            for l in range(12):
                a0=r(-pi,pi);p=V((x+R0*cos(a0),y+R0*sin(a0),h+r(-.35,.57)*R0))
                u=V((.021*cos(a0),.021*sin(a0),r(-.016,.018)));v=V((-.012*sin(a0),.012*cos(a0),.006))
                b.geo([p-u,p-v,p+u,p+v],[(0,1,2,3)],m)
    v,f1,d=b.parts[b.tag];me=bpy.data.meshes.new('展示 · 树冠 '+str(index));me.from_pydata(v,[],f1);me.update()
    for m in [bark]+leaves:me.materials.append(m)
    me.polygons.foreach_set('material_index',[[bark,*leaves].index(m) for m in d])
    return me
trees=[tree_mesh(i==5,i) for i in range(6)]
def sky(s,theta):
    s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
    s.render.engine='CYCLES';s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
    s.cycles.max_bounces=5;s.cycles.samples=32;s.cycles.use_denoising=True;s.cycles.sample_clamp_indirect=5
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    w=bpy.data.worlds.new(s.name+' | 晴');s.world=w;w.use_nodes=True;nt=w.node_tree
    bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
    sk=nt.nodes.new('ShaderNodeTexSky');sk.sky_type='MULTIPLE_SCATTERING';sk.sun_disc=False
    sk.sun_elevation=.67;sk.sun_rotation=theta-2.26
    bg.inputs['Strength'] .default_value=.049;nt.links.new(sk.outputs[0],bg.inputs[0])
    sun=bpy.data.lights.new(s.name+' 太阳','SUN');sun.energy=4.85;sun.angle=.049;sun.color=(1,.873,.707)
    li=ob(s.collection,'晴日 · '+s.name,sun,(0,0,200))
    li.rotation_euler=(Matrix.Rotation(theta,3,'Z')@V((1.32,1,-1.3))).to_track_quat('-Z','Y').to_euler()
shots={
'F18':((3.5,-45,2.36),(0,1,3.91),39),
'T02':((12,-102,5.5),(0,0,24.32),31),
'L01':((-16,-156,5.6),(-7,-12,10.96),36),
'L03':((-65,-139,4.11),(0,-10,11.58),35),
'F26':((-2,-27,1.64),(1.44,0,6.67),34),
'AXIS':((-1,2.4,3.48),(0,19,5.07),26),
'T09':((82,-166,7.8),(1,0,33.5),35),
'L04':((-77,-102,5.92),(0,0,10.78),34)}
def display(k,cols):
    h='F18' if k=='AXIS' else k
    s=bpy.data.scenes.new('TASK03 · '+k);s['study']=k
    for c in cols:s.collection.children.link(c)
    theta=radians(angles.get(h,0));sky(s,theta)
    c=col(k+' | 展示环境 · 示意',s.collection)
    pivot=ob(c,k+' · 配景基准',None,pos[h]);pivot.rotation_euler.z=theta
    b=Batch(c,pivot);B=b.box
    b.part('庭院 · 仅展示')
    B(0,0,-.184,1600,1600,.3,slab)
    dim={'F18':11,'L01':40,'T02':17,'L03':55,'F26':7,'T09':22,'L04':41}[h]
    off={'F18':0,'L01':37,'T02':12,'L03':63,'F26':0,'T09':26,'L04':39}[h]
    scale=1.14 if h in ('F26','F18') else 2.36
    for i in range(-66,67):
        B(i*scale,-off-21,-.032,.016,194,.012,graph)
        B(0,-off+i*scale,-.032,260,.015,.012,graph)
    def tree(x,y,r,pine=False,z=0):
        i=5 if pine else rand.randrange(5)
        o=ob(c,k+' | 林木',trees[i],(x,y,z-.016));o.parent=pivot;o.scale=(r,r,r);o.rotation_euler.z=rand.random()*pi*2
    for i in range(194):
        a=rand.uniform(-2.14,2.14);u=rand.uniform(90,120) if k!='AXIS' else rand.uniform(195,221)
        tree(u*sin(a),u*cos(a),rand.uniform(6,25))
        if i%2:tree(u*sin(a),u*cos(a),rand.uniform(2,6))
    for sign in (-1,1):
        for i in range(10):
            x=sign*(dim+rand.uniform(3,11));y=-off-16+i*7
            if h=='L01' and y>-33:continue
            if h=='T02' and y>=-6:continue
            if h=='F18' and y<5:continue
            if h=='F26' and y<-4:continue
            if h=='T09' and y< -28:continue
            tree(x,y,rand.uniform(6,13) if h!='F26' else rand.uniform(5,9))
            for j in range(3):tree(x+rand.uniform(-2,2),y+j,rand.uniform(1.2,4))
        if h in ('T02','F18','F26','L01'):
            y0=4 if h=='F18' else -off-22
            B(sign*(dim+27),y0+15,.037,54,30,.12,lawn)
            B(sign*dim,y0+15,.051,.19,30,.22,ivory)
            B(sign*(dim+27),y0,.051,54,.19,.22,ivory)
        if h=='T02':
            for j in range(3):tree(sign*(12.7+j*3.41),-12.82-j%2*2,rand.uniform(14,20),True)
        if h=='L01':
            for j in range(5):tree(sign*(26+j*8),-36.5,rand.uniform(2.7,4.3))
        if h=='F18':
            for j in range(20):
                y=13+j*6.39
                tree(sign*rand.uniform(16,27),y,rand.uniform(6,13),False,.035*y if k=='AXIS' else 0)
    if h=='L01':
        B(-7,-68,.13,43,11,.28,gray);B(-7,-68,.282,42.4,10.5,.037,pool)
        for x in range(-25,13,3):b.pole((x,-68,.28),(x,-68,.39),.096,steel)
    if h=='F18':
        b.geo([(-13,0,.014),(13,0,.014),(13,25,1.37),(-13,25,1.37)],[(0,1,2,3)],slab)
        if k=='F18':
            for side in (-1,1):
                for j in range(6):tree(side*(22+j*1.22),rand.uniform(-6,6),rand.uniform(10,17))
    if k=='AXIS':
        b.geo([(-145,4,-.021),(145,4,-.021),(145,151,5),(-145,151,5)],[(0,1,2,3)],slab)
        for sign in [-1,1]:
            for j in range(4):tree(sign*(12.9+j*3.2),126+j%2*4,rand.uniform(15,20),True,4.2)
    if h=='T02' or k=='AXIS':
        yy=-18 if h=='T02' else 122;zz=0 if h=='T02' else 4.21
        for i in [-1,0,1]:
            b.pole((i*2.51,yy,zz),(i*2.51,yy,zz+19-abs(i)),.097,steel,14,.062)
        for i in range(16):
            def fp(t,z):return (-t*3.35,yy+.24*sin(8*t),zz+z-.8*t+.15*sin(8*t))
            b.geo([fp(i/16,18.75),fp((i+1)/16,18.75),fp((i+1)/16,16.68),fp(i/16,16.68)],[(0,1,2,3)],scarlet)
    # Planted borders and lamps are stage dressing, omitted from the geographical scene.
    def bed(x,y,w,d,z=.31):
        B(x,y,z*.44,w,d,z,gray);B(x,y,z,w+.09,d+.09,.084,ivory)
        B(x,y,z+.056,w-.14,d-.14,.085,soil)
        for i in range(round(w*1.8)):
            for j in range(round(d*1.8)):
                a=x-w/2+.27+i*.55;v=y-d/2+.27+j*.55
                o=ob(c,'展示 · 地被',trees[rand.choice([1,2,3,4])],(a,v,z-.11));o.parent=pivot
                o.scale=(1.72,1.74,rand.uniform(.6,.96));o.rotation_euler.z=rand.random()*6
    if h in ('T02','F18'):
        for side in [-1,1]:
            x,y=(side*13,10) if h=='F18' else (side*14,-25)
            for j in range(2):
                a=y+j*21
                b.pole((x,a,0),(x,a,5.67),.103,graph,10,.059)
                for l in (-1,0,1):
                    b.pole((x,a,4.8),(x+l*.46,a,5.37+(l==0)*.35),.034,steel)
                    b.pole((x+l*.46,a,5.31+(l==0)*.35),(x+l*.46,a,5.71+(l==0)*.35),.156,ivory,12,.198)
            if h=='T02':bed(side*19.7,-26,9,1.6)
    if h=='L01':
        for sign in [-1,1]:
            B(-9+sign*26,-85,.033,36,20,.156,lawn)
            B(-9+sign*8,-85,.13,.23,20,.23,stone)
            B(-9+sign*26,-75,.135,36,.28,.27,stone)
        for i in range(3):
            for x in range(-23,11,4):
                z=rand.uniform(1.3,3.7) if i==1 else rand.uniform(.72,1.48)
                for j in range(6):
                    a=x+rand.uniform(-.09,.09);y=-71+i*2.5
                    b.pole((a,y,.343),(a+rand.uniform(-.28,.28),y+rand.uniform(-.12,.12),z*rand.uniform(.73,1.14)),.033,white,6,.009)
    if h in ('T09','L04','L03','F26'):
        x,y,w,d={'L03':(-41,-75,18,4),'L04':(-35,-63,17,3),'T09':(38,-79,17,5),'F26':(-7,-8,4,4)}[h]
        bed(x,y,w,d)
        if h=='T09':
            B(-8,-67,.16,56,44,.42,gray);B(-8,-67,.392,55.29,43.14,.062,pool)
        if h=='F26':
            B(0,-7,-.014,1.04,36,.029,gray)
            for j in [-1,1]:
                B(0,0,-.012,28,.69,.028,gray,j*.785)
                bed(7*j,6,6,1.7)
            tree(-8,-7,9);tree(9,-4,8)
    b.flush()
    eye,target,lens=shots[k];cam=bpy.data.cameras.new('镜头 '+k);o=ob(c,'TASK03 | '+k,cam,eye);o.parent=pivot
    cam.lens=lens;cam.clip_end=2000
    a=V(target)-V(eye);dz=a.z;a.z=0
    o.rotation_euler=a.to_track_quat('-Z','Y').to_euler();cam.shift_y=dz*lens/(36*a.length)
    s.camera=o
    return s
def target(k):return L/names[k][0]/(k+'_'+names[k][0]+'.blend')
parts={};studies=[]
for k,(folder,title) in names.items():
    C=col(k+' | '+title+' · TASK03');parts[k]=C
    root=ob(C,k+' | '+title,None,pos[k]);root.rotation_euler.z=radians(angles.get(k,0));root.empty_display_size=.5
    root['landmark_id']=k;root['references']=refs[k];root['survey']='尺寸、层段、材质、朝向为照片估算，非实测。'
    root['datum']='QS_LOCAL_01';root['placement']='候选 · W9 与 M06 庭院铺装交点，待核实' if k=='F26' else 'TASK02 原点'
    if k.startswith('F'):root['feature']=k
    else:root['building_id']=k
    b=Batch(C,root);models[k](b)
    if k=='T09':
        # Contract only the estimated facade width about its unchanged origin to clear T08.
        for vs,_,_ in b.parts.values():vs[:]=[(x*.91,y,z) for x,y,z in vs]
    b.flush(.014)
    root['model_top_local_m_est']=max(o.location.z+max((o.rotation_euler.to_matrix()@v.co).z for v in o.data.vertices) for o in C.objects if o.type=='MESH')
    s=display(k,[C]);studies.append(s);target(k).parent.mkdir(parents=True,exist_ok=True)
    bpy.data.libraries.write(str(temp/(k+'.blend')),{s},fake_user=True,compress=True)
    print('SAVED',k,flush=True)
axis=display('AXIS',[parts[x] for x in ('F18','T02','T09')])
bpy.data.libraries.write(str(temp/'Axis.blend'),{axis},fake_user=True,compress=True)


bpy.data.libraries.write(str(temp/'All.blend'),set(studies+[axis]),fake_user=True,compress=True)
def viewport(s):
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active;sp.clip_end=4500;sp.clip_start=.06;sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
            sp.region_3d.view_perspective='CAMERA';sp.camera=s.camera
            sp.region_3d.view_distance=70;sp.region_3d.view_location=pos[s['study']]
            sp.region_3d.view_camera_zoom=0
def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
for k in names:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    default=bpy.context.scene
    with bpy.data.libraries.load(str(temp/(k+'.blend'))) as (src,dst):dst.scenes=list(src.scenes)
    s=dst.scenes[0];bpy.context.window.scene=s;bpy.data.scenes.remove(default)
    viewport(s);save(target(k))
bpy.ops.wm.open_mainfile(filepath=str(master),load_ui=False)
main=bpy.context.scene
print('MAIN',main.name,list(bpy.data.collections.keys()),flush=True)
with bpy.data.libraries.load(str(temp/'All.blend')) as (src,dst):dst.scenes=list(src.scenes)
marks=next(c for c in bpy.data.collections if '08_LANDMARKS' in c.name)
for k in names:
    s=next(s for s in dst.scenes if s.get('study')==k)
    c=next(c for c in s.collection.children if c.name.endswith('TASK03'))
    o=next(o for o in c.objects if o.get('landmark_id')==k)
    if k!='F26':
        old=find(main,k)
        for prop in old.keys():
            if prop not in o:o[prop]=old[prop]
        o['source_proxy_label']=old.name
        o['TASK02_fields']='height_m_est, mass_envelope, levels_proxy 为原白模档案，TASK03 模型值见验证表。'
        bpy.data.objects.remove(old,do_unlink=True)
    marks.children.link(c)
    print(k,o.name,len(c.objects),flush=True)
# Preserve the source tree data in place, suppressing intersecting proxy crowns only.
bpy.context.view_layer.update()
canopy=next(o for o in main.objects if 'proxy_count' in o)
assert len(canopy.data.vertices)==42*canopy['proxy_count']
def world_geo(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])
tree_bv=world_geo(canopy);remove=set()
for o in main.objects:
    if o.type=='MESH' and o.parent and o.parent.get('landmark_id'):
        remove.update(canopy.data.polygons[j].vertices[0]//42 for i,j in world_geo(o).overlap(tree_bv))
if remove:
    vg=canopy.vertex_groups.new(name='TASK03 · 冲突占位树')
    vg.add([j for i in remove for j in range(i*42,i*42+42)],1,'REPLACE')
    mod=canopy.modifiers.new('仅隐藏穿插的占位树','MASK');mod.vertex_group=vg.name;mod.invert_vertex_group=True
    canopy['TASK03_mask']=sorted(remove)
main['edition']='TASK03';main['note']='QS_LOCAL_01 · 展示配景仅在各摄影场景可见，F26 候选点'
main.name='00 | QS · TASK03 校园'
main.render.engine='CYCLES';main.cycles.samples=32
for scr in bpy.data.screens:
    for a in scr.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.clip_end=8000;sp.clip_start=.15;sp.shading.color_type='MATERIAL'
            sp.region_3d.view_perspective='PERSP';sp.region_3d.view_location=(-231,-64,2)
            sp.region_3d.view_distance=940;sp.region_3d.view_rotation=V((-.63,.39,-1)).to_track_quat('-Z','Y')
            sp.overlay.show_overlays=False
bpy.context.view_layer.update()
save(D/'JSNU_Campus_TASK03.blend')

