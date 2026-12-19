"""TASK06.2 现场校核。由本期构建脚本在已打开的 DAY 场景调用。
沿用 TASK06.1 世界米制坐标。参考来自 TASK06_1_VR/Quanshan 与已有校景。
"""
import bpy
import bmesh
import json
from pathlib import Path
from random import Random
from math import sin, cos, hypot, atan2, pi, tau, sqrt
from mathutils import Vector as V


def m(key):
    return next(x for x in bpy.data.materials if x.name.endswith(' · '+key))


def pavement(name, rgb, wet=False):
    """Object coordinates are world metres. Wetness affects the specular lobe only."""
    mat=bpy.data.materials.new('Q62 · '+name)
    mat.use_nodes=True
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    def new(typ,x,y):
        n=nt.nodes.new('ShaderNode'+typ)
        n.location=x,y
        return n
    co=new('TexCoord',-1130,100).outputs['Object']
    tile=new('TexBrick',-810,370)
    tile.offset=0
    def tint(mult):
        return tuple(mult*(x/255)**2.2 for x in rgb)+(1,)
    mat.diffuse_color=tint(1)
    for k,v in [('Color1',tint(.80)),('Color2',tint(1.07)),('Mortar',tint(.23)),
                ('Scale',1),('Mortar Size',.0045),('Mortar Smooth',.15),
                ('Brick Width',.57 if wet else .82),('Row Height',.57 if wet else .82)]:
        tile.inputs[k].default_value=v
    nt.links.new(co,tile.inputs[0])
    nt.links.new(tile.outputs['Color'],bs.inputs['Base Color'])
    bump=new('Bump',-420,10)
    bump.invert=True
    bump.inputs['Strength'].default_value=.35
    bump.inputs['Distance'].default_value=.012
    nt.links.new(tile.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    noise=new('TexNoise',-810,-260)
    nt.links.new(co,noise.inputs[0])
    noise.inputs['Scale'].default_value=.62 if wet else 3.4
    noise.inputs['Detail'].default_value=4
    ramp=new('ValToRGB',-460,-260)
    for e,(p,v) in zip(ramp.color_ramp.elements,[(.41,.062),(.55,.259)] if wet else [(.2,.32),(.69,.69)]):
        e.position=p
        e.color=(v,v,v,1)
    nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
    nt.links.new(ramp.outputs[0],bs.inputs['Roughness'])
    if wet:
        bs.inputs['Coat Weight'].default_value=.41
        nt.links.new(ramp.outputs[0],bs.inputs['Coat Roughness'])
    return mat


class Kit:
    def __init__(self):
        self.v,self.f,self.materials,self.idx=[],[],{},[]

    def add(self,verts,faces,mat):
        off=len(self.v)
        self.v.extend(verts)
        mi=self.materials.setdefault(mat,len(self.materials))
        for face in faces:
            self.f.append(tuple(i+off for i in face))
            self.idx.append(mi)

    def quad(self,p,q,r,t,mat):
        self.add([p,q,r,t],[(0,1,2,3)],mat)

    def loft(self,lo,hi,mat):
        n=len(lo)
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        self.add(lo+hi,faces,mat)

    def box(self,x,y,z,w,d,h,mat,theta=0):
        dx=cos(theta)*w/2,sin(theta)*w/2
        dy=-sin(theta)*d/2,cos(theta)*d/2
        def rect(dz):
            return [(x+a*dx[0]+b*dy[0],y+a*dx[1]+b*dy[1],z+dz)
                    for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        self.loft(rect(-h/2),rect(h/2),mat)

    def rod(self,p,q,r,R,mat,n=6):
        u,v=V(p),V(q)
        a=(v-u).normalized()
        b=a.orthogonal().normalized()
        c=a.cross(b)
        def ring(x,r):
            return [x+r*(b*cos(tau*i/n)+c*sin(tau*i/n)) for i in range(n)]
        self.loft(ring(u,r),ring(v,R),mat)

    def mesh(self,name):
        me=bpy.data.meshes.new('SM_Q62 · '+name)
        me.from_pydata(self.v,[],self.f)
        for mat in self.materials:
            me.materials.append(mat)
        me.polygons.foreach_set('material_index',self.idx)
        me.update()
        assert not me.validate(),name
        return me


class Site:
    def __init__(self,s):
        self.s=s
        self.col=bpy.data.collections.new('TASK06.2 | 久久广场、玉泉河与近景植被')
        bpy.data.collections['JSNU_CAMPUS'].children.link(self.col)
        self.terrain=next(o for o in s.objects if 'sample_count' in o)
        self.retired=[]
        self.notes=[]
        self.rng=Random(6251)

    def z(self,x,y):
        ok,p,*_=self.terrain.ray_cast((x,y,200),(0,0,-1))
        assert ok
        return p.z

    def retire(self,a):
        self.retired.append(a.name)
        a.hide_render=True
        a.hide_viewport=True
        a['retired_062']='现场校核后由 TASK06.2 环境集合替代，保留源网格'

    def link(self,data,name,src):
        o=bpy.data.objects.new('SM_Q62 · '+name,data.mesh(name) if isinstance(data,Kit) else data)
        self.col.objects.link(o)
        o['source_062']=src
        o['estimated']=True
        return o

    def plaza(self):
        src='A01 A08 A09 S04_1 S04_2 S04_3 S04_4 W2'
        for name in ('东门内圆形广场','QS05 | 东门圆形广场 · 拼花与弧形绿岛','SM_F22 · 环形格栅与广场屏体'):
            self.retire(self.s.objects[name])
        # TASK05 草丛布在旧扇形边缘，新花池移入后原草会悬在铺地上。
        for a in list(self.s.objects):
            if a.get('kind')=='草丛' and abs(a.location.xy.length-24.78)<.01:
                self.retire(a)
        grey=pavement('方格灰石',(181,184,186))
        red=pavement('浅池 · 湿润红石',(156,77,59),True)
        ink=pavement('浅池 · 深色拼花',(63,67,70),True)
        steel,black,edge,lawn=m('拉丝钢'),m('深灰喷涂金属'),m('青灰花岗岩'),m('细叶草坪')
        b=Kit()
        def arc(r,t,dz):
            x,y=r*cos(t),r*sin(t)
            return x,y,dz+(self.z(x,y) if r>17 else 0)
        def belt(r,h,R,H,mat,n=192,a=0,d=tau):
            # top winding for r < R, outside wall for h > H.
            prev=arc(r,a,h),arc(R,a,H)
            for j in range(1,n+1):
                t=a+j*(d-a)/n
                cur=arc(r,t,h),arc(R,t,H)
                b.quad(prev[0],prev[1],cur[1],cur[0],mat)
                prev=cur
        for j in range(18):
            belt(9.95+22.05*j/18,.391,9.95+22.05*(j+1)/18,.391,grey)
        belt(32,.391,32,.04,edge)
        # Carry paving into the forecourt up to the base of the motto plinth, across road proxy.
        for i in range(16):
            for j in range(28):
                def xy(u,v):
                    y=v*.8-11.2
                    x0=sqrt(31.90**2-y*y)
                    x=x0+(44.8-x0)*u/16
                    return x,y,self.z(x,y)+.369-.084*u/16
                p,q,r,t=xy(i,j),xy(i+1,j),xy(i+1,j+1),xy(i,j+1)
                b.quad(p,q,r,t,grey)
                def base(pt):return (*pt[:2],pt[2]-.35)
                for a,c,side in [(p,q,j==0),(r,t,j==27),(q,r,i==15)]:
                    if side:b.quad(a,base(a),base(c),c,edge)
        # W2 distinguishes narrow western arcs from the wider eastern lawn edges.
        for i in range(4):
            east=i in (0,3)
            lo,hi=(19.35,25.35) if east else (20.0,23.95)
            start,end=pi/2*i+.344,pi/2*(i+1)-.344
            belt(lo,.39,lo,.717,edge,36,start,end)
            belt(hi,.717,hi,.39,edge,36,start,end)
            belt(lo,.717,lo+.19,.717,edge,36,start,end)
            belt(hi-.19,.717,hi,.717,edge,36,start,end)
            belt(lo+.19,.717,lo+.19,.661,edge,36,start,end)
            belt(hi-.19,.661,hi-.19,.717,edge,36,start,end)
            for t,sign in [(start,1),(end,-1)]:
                r=(lo+hi)/2
                b.box(r*cos(t),r*sin(t),.55,hi-lo-.26,.18,.33,edge,t)
            belt(lo+.19,.661,hi-.19,.661,lawn,36,start,end)
        self.link(b,'F22 · 方石前场与四弧绿岛',src)
        b=Kit()
        # Bowl, two slotted drainage rings and a twelve-spoke inlay. Model lowered inside rim.
        belt(.66,.234,5.99,.234,red)
        belt(5.99,.234,5.99,.337,ink)
        belt(5.99,.337,6.56,.337,ink)
        belt(6.56,.337,6.56,.203,black)
        belt(6.56,.203,6.94,.203,black)
        belt(6.94,.203,6.94,.25,red)
        belt(6.94,.25,9.23,.25,red)
        belt(9.23,.202,9.23,.369,red)
        belt(9.23,.202,9.59,.202,black)
        belt(9.59,.202,9.59,.391,black)
        belt(9.59,.391,9.95,.391,edge)
        for j in range(12):
            t=j*tau/12
            b.quad(arc(.66,t-.12,.238),arc(5.99,t-.031,.238),
                   arc(5.99,t+.031,.238),arc(.66,t+.12,.238),ink)
            u=t+pi/12
            x,y=3.68*cos(u),3.68*sin(u)
            b.rod((x,y,.233),(x,y,.24),.104,.104,black,12)
        for j in range(8):
            a=j*tau/8
            belt(6.94,.254,9.23,.254,ink,3,a-.021,a+.021)
        b.rod((0,0,.186),(0,0,.234),.665,.665,black,64)
        for i in range(36):
            t=tau*i/36
            b.box(.35*cos(t),.35*sin(t),.242,.60,.022,.017,steel,t)
        for r in [.158,.35,.53,.65]:
            belt(r-.014,.252,r+.014,.252,steel,72)
        for R,h,n in [(6.75,.33,432),(9.41,.387,576)]:
            for j in range(n):
                t=tau*j/n
                b.box(R*cos(t),R*sin(t),h-.018,.359,.021,.036,steel,t)
            for j in range(5):
                r=R+(j-2)*.09
                belt(r-.009,h+.002,r+.009,h+.002,steel,288)
                belt(r+.009,h+.002,r+.009,h-.032,steel,288)
                belt(r-.009,h-.032,r-.009,h+.002,steel,288)
        self.link(b,'F22 · 下凹湿石盘与双环排水格栅',src)
        self.notes.append('A01、W2 分辨出中心十二辐及两道格栅，西侧为较窄绿岛。按 A08 重新制作凹池、排水缝与湿石表面。尺寸、孔位、湿润分布和未见水下构造为估算。A09 可见的灰石延至石刻前。')

    def dais(self):
        src='A01 A07 A08 S04_1'
        # The old poles and slab share the tower mesh. Delete just the detached dais components.
        old=next((a for a in self.s.objects if '门厅及旗台' in a.name and not a.hide_render),None)
        if old:
            bm=bmesh.new()
            bm.from_mesh(old.data)
            remove=[v for v in bm.verts if v.co.y<-15]
            assert len(remove)==216
            bmesh.ops.delete(bm,geom=remove,context='VERTS')
            bm.to_mesh(old.data)
            bm.free()
            old.data.update()
            old['flag_062']='仅拆除旧旗杆和矩形台，见 F22 广场'
        red,steel,edge=m('赭红磨光石'),m('拉丝钢'),m('青灰花岗岩')
        # Crescent steps meet the square without touching the former border of the clock tower.
        b=Kit()
        for j in range(4):
            top=.582+.151*j
            def arc(z):
                return [(-33.0,-4.77,z)]+[(-38.3+(8.8-.39*j)*cos(t),(8.8-.39*j)*sin(t),z)
                        for t in [-.68+.068*i for i in range(21)]]+[(-33.0,4.77,z)]
            b.loft(arc(.24+.075*j),arc(top),red)
        b.box(-33.82,0,.642,2.28,9.7,.784,red)
        for sign in [-1,1]:
            b.box(-33.56,sign*5.78,.631,3.16,2.25,.868,red)
            b.box(-33.56,sign*5.78,1.076,2.89,2.008,.059,m('细叶草坪'))
        for i in [-1,0,1]:
            x,y=-33.38,2.1*i
            b.rod((x,y,1.03),(x,y,1.44),.177,.139,steel,16)
            b.rod((x,y,1.424),(x,y,19.81-abs(i)*1.12),.102,.043,steel,16)
        # Both supports pass below grade, including the transverse road slope.
        for y in [13.15,18.85]:
            b.box(-50.6,y,2.18,.65,.65,3.44,edge)
        b.box(-50.6,16,5.721,.657,8.66,4.886,m('暖色花岗岩'))
        b.box(-50.24,16,5.721,.10,8.04,4.32,m('深灰喷涂金属'))
        self.link(b,'F22 · 弧形旗台、花池与双支柱屏',src)
        self.notes.append('A01 显示三杆旗台与钟楼隔路相望。拆除 T02 子网格中原有的矩形台及三杆，按广场边缘高程重置弧阶、花池及旗杆，修正屏体支座落地。道路旧中轴保留在广场铺面下。')

    def cedar(self,j):
        """Crown in metres. Each spray follows a real fork, rather than an ellipsoid."""
        u=self.rng.uniform
        choice=self.rng.choice
        b=Kit()
        bark=m('灰褐树皮')
        colors=[m('叶簇%02d'%i) for i in [0,1,1,2,7,2,3]]
        up=V((0,0,1))
        b.rod((0,0,-.45),(0,0,15.86),.268,.019,bark,9)
        for i in range(71):
            t=i/70
            a=2.39996*i+u(-.28,.28)
            dx=V((cos(a),sin(a),0))
            dy=V((-sin(a),cos(a),0))
            root=V((0,0,3.12+t*12.39+u(-.1,.1)))
            scale=1-.87*t
            r=u(3.59,5.59)*scale**.9
            mid=root+r*.59*dx+dy*u(-.29,.29)+up*u(-.55,.47)*scale
            end=root+r*dx+dy*u(-.25,.25)+up*(u(-.19,.72)*scale+.28*t)
            b.rod(root,mid,.084*scale,.051*scale,bark,5)
            b.rod(mid,end,.053*scale,.014*scale,bark,5)
            for k in range(9):
                sign=(-1)**k
                v=(k+1)/10
                p=root.lerp(mid,v*2) if v<.5 else mid.lerp(end,2*v-1)
                length=scale*u(.82,1.53)*(1.27-.56*v)
                q=p+length*(dx*.54+dy*sign*u(.57,.94))+up*u(-.13,.42)*scale
                b.rod(p,q,.026*scale,.009*scale,bark,4)
                axis=(q-p).normalized()
                side=V((-axis.y,axis.x,0))
                for h in range(3):
                    centre=p.lerp(q,.39+h*.33)
                    L=length*u(.45,.92)
                    H=up*scale*u(.07,.24)
                    W=side*length*u(.21,.54)
                    pts=[centre-axis*L,centre-W-H,centre+axis*L-H*.5,centre+W-H,centre+H,centre-H*1.3]
                    b.add(pts,[(f,(f+1)%4,4) for f in range(4)]+[((f+1)%4,f,5) for f in range(4)],choice(colors))
        return b.mesh('钟楼前庭 · 分层常绿冠 '+str(j))

    def near_trees(self):
        src='A01 A07 A09 S04_1 S04_3 S04_4'
        u=self.rng.uniform
        trees=[a for a in self.s.objects if a.get('kind')=='常绿塔形树' and abs(a.location.x+57)<2 and abs(a.location.y)<36]
        self.cedars=len(trees)
        templates=[self.cedar(j) for j in range(3)]
        for i,a in enumerate(trees):
            self.retire(a)
            for twig in a.children:
                self.retire(twig)
            o=self.link(templates[i%3],'钟楼前庭 · 展枝常绿树',src)
            o.location=a.location
            o.rotation_euler=a.rotation_euler
            o.scale=(u(.91,1.14),u(.85,1.05),a.scale.z/16)
            o['replaces']=a.name
        large=sorted({a.data for a in self.s.objects if a.get('kind')=='庭荫乔木'},key=lambda me:me.name)
        # A01 oblique photo shows dense trees framing both sides of the square.
        for i,(x,y,r,h) in enumerate([(-35.1,20.4,5.0,11.3),(-33.7,-17.8,6.1,11.2),
                                      (-37,-23.6,5.4,11.9),(57.6,22.5,5.1,13.5),(62.3,-20.9,5.8,12.6)]):
            o=self.link(large[i%len(large)],'广场两侧 · 林冠补隙',src)
            o.location=x,y,self.z(x,y)
            o.scale=r,r*.93,h
            o.rotation_euler.z=u(0,tau)
        self.notes.append('A01、A07 的钟楼前常绿树呈横展轮生枝。原位替换 %d 株窄塔树，使用三组带主干、枝杈、末梢的共享树冠。广场和门房侧依据 A01、A09 作五株树冠补隙，个体点位、品种和高度均为估算。'%self.cedars)

    def river(self):
        src='A03 A04 N6 P00 P03'
        b=Kit()
        for a in self.s.objects:
            if a.type!='MESH' or a.get('feature') not in ('F23','F24') or not a.get('estimated_width'):
                continue
            rail=next(x for x in self.s.objects if '护缘' in x.name and a.name[:3] in x.name)
            v=rail.data.splines[0].points
            d=v[-1].co-v[0].co
            angle=atan2(d.y,d.x)
            c=(V(a.bound_box[0])+V(a.bound_box[6]))*.5
            w=a['estimated_width']/2
            def hit(x,y,h):
                X=c.x+x*cos(angle)-y*sin(angle)
                Y=c.y+x*sin(angle)+y*cos(angle)
                ok,p,*_=a.ray_cast((X,Y,20),(0,0,-1))
                assert ok,(X,Y)
                return X,Y,p.z+h
            def slab(x,l,r,h,m):
                b.quad(hit(x,l,h),hit(x+.99,l,h),hit(x+.99,r,h),hit(x,r,h),m)
            for i in range(54):
                x=(i-27)*.99
                slab(x,-w+1.76,w-1.76,.038,m('灰色道路'))
                if a.get('feature')=='F24':
                    slab(x,-.049,.049,.042,m('暖色花岗岩'))
                for side in [-1,1]:
                    for off,width,dz,h,mat in [(1.72,.17,.064,.144,'青灰花岗岩'),(1.002,1.28,.053,.12,'广场灰石'),
                                               (.29,.22,.084,.186,'浅花岗岩')]:
                        p=hit(x+.495,side*(w-off),dz)
                        b.box(*p,.987,width,h,m(mat),angle)
        self.link(b,'F23、F24 · 车行带、人行道与栏杆基座',src)
        shrubs={k:sorted({o.data for o in self.s.objects if o.get('kind')==k},key=lambda a:a.name)
                for k in ('灌木','红叶灌木')}
        paths=[a for a in self.s.objects if a.type=='MESH' and (a.get('role') or '滨水步行' in a.name)]
        tree_xy=[a.location.xy.copy() for a in self.s.objects if a.get('tree') and -360<a.location.x<-240 and -53<a.location.y<137]
        u=self.rng.uniform
        planting=[]
        # A04 and P03 place bands of coloured shrubbery between the small path and the buildings.
        for i in range(224):
            y=-45+i*.774+u(-.10,.10)
            x=-326.35+y*.19+31.26+.96*sin(.222*y)+.43*sin(.39*y)+u(-.19,.19)
            if any(a.ray_cast((x-.65,y,30),(0,0,-1))[0] for a in paths):continue
            if any((V((x,y))-pt).length<1.15 for pt in tree_xy):continue
            if sin(.27*y)+sin(.128*y)<-1.21:continue
            kind='红叶灌木' if sin(.23*y)>.2 else '灌木'
            planting.append((self.rng.choice(shrubs[kind]),(x,y,self.z(x,y)+.016),
                             (u(.71,1.17),u(.72,1.08),u(.67,1.10)),u(0,tau)))
        for data,loc,scale,angle in planting:
            o=self.link(data,'玉泉河东岸 · 色叶篱',src)
            o.location,o.scale,o.rotation_euler.z=loc,scale,angle
        count=len(planting)
        self.shrubs=count
        self.notes.append('A03、A04 可区分桥上灰色行车面、浅色人行带和栏底石。沿原桥面采样两桥高程，保留北拱南梁及原栏，南桥补中央标线。按 A04、P03 为东岸临教学区一侧补色叶篱 %d 丛，避让既有道路及树位。桥跨、岸线和种植间距仍沿用拟合。'%count)


def apply(s):
    assert bpy.app.version[:3]==(5,0,1) and bpy.app.background
    site=Site(s)
    site.plaza()
    site.dais()
    site.near_trees()
    site.river()
    bpy.context.view_layer.update()
    meshes={o.data for o in site.col.objects}
    report=dict(notes=site.notes,retired=site.retired,objects=len(site.col.objects),
                cedars=site.cedars,shrubs=site.shrubs,mesh_count=len(meshes),
                unique_faces=sum(len(me.polygons) for me in meshes),
                collection=site.col.name)
    path=Path.cwd()/'03_Model/Refined_Buildings_TASK06_2/site.json'
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
    return report
