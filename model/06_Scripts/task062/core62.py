"""TASK06.2 only. All positions in QS_LOCAL_01 metres. Local Y points into the facade."""
import bpy,math,sys,os,json,csv,hashlib
from pathlib import Path as P
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
from math import pi,cos,sin,atan2,hypot,radians,tan
import numpy as np
assert bpy.app.version[:3]==(5,0,1) and bpy.app.background
R=P.cwd();M=R/'03_Model';A=M/'Refined_Buildings_TASK06_2';O=R/'08_Renders/TASK06_2';D=R/'00_Reference/TASK06_2';S=R/'06_Scripts/task062'
OLD=M/'JSNU_Campus_TASK06_1.blend';NEW=M/'JSNU_Campus_TASK06_2.blend'
def data(path):return json.loads(path.read_text('utf8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=1),'utf8')
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def table(p,items):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.window.scene=bpy.data.scenes['DAY'];bpy.context.view_layer.update()
    return bpy.context.scene
def roots(s):return {o.get('landmark_id') or o.get('building_id'):o for o in s.objects if o.get('building_id') or o.get('landmark_id')}
def group(n,c):
    a=bpy.data.collections.new(n);c.children.link(a);return a
def make(c,n,d,parent=None):
    a=bpy.data.objects.new(n,d);c.objects.link(a)
    if parent:a.parent=parent
    return a
def mtx(x=0,y=0,z=0,a=0):
    return Matrix.Translation((x,y,z))@Matrix.Rotation(radians(a),4,'Z')
def mat(n):return next(m for m in bpy.data.materials if m.name.split(' · ')[-1]==n)
def init(scene):
    global s,obj,top,arch,grouped,old,rootcol,ground,iv,al,ss,dk,ash,gr,br,red,sg,shade,roof,clay,coal,glass,gold,paint,blue,font
    s=scene;obj=roots(s);top=group('18 | TASK06.2 · 实景重建',bpy.data.collections['JSNU_CAMPUS'])
    arch=group('01 | 单栋与附属构件',top);grouped=group('02 | 宿舍合建长翼 · 不分配楼号',top)
    old=group('03 | 原候选八栋 · 组团复核留档',top);old.hide_render=True;old.hide_viewport=True
    rootcol={};ground=BVHTree.FromObject(next(o for o in s.objects if 'sample_count' in o),bpy.context.evaluated_depsgraph_get())
    iv,al,ss,dk,ash,gr,br,red,sg,shade,roof,clay,coal,gold,paint=[mat(n) for n in '象牙白石材 浅色铝板 拉丝钢 深色窗框 青灰花岗岩 暖色花岗岩 钟楼陶土红 朱红烤漆 灰白抹灰 窗洞背衬 深灰屋面 暗红陶板 深灰喷涂金属 金属题字 赭色面砖'.split()]
    glass=[mat('反射玻璃 '+str(i)) for i in range(6)]
    blue=glass[3].copy();blue.name='QS62 · 宿舍青绿窗玻璃'
    nd=blue.node_tree
    bs=next(n for n in nd.nodes if n.type=='BSDF_PRINCIPLED')
    color=bs.inputs['Base Color']
    if color.links:
        src=color.links[0].from_socket
        mix=nd.nodes.new('ShaderNodeMixRGB');mix.inputs[0].default_value=.53
        nd.links.new(src,mix.inputs[1]);mix.inputs[2].default_value=(.006,.122,.079,1);nd.links.new(mix.outputs[0],color)
    font=bpy.data.fonts.load('C:/Windows/Fonts/msyh.ttc')
def elev(x,y):return ground.ray_cast((x,y,250),(0,0,-1))[0].z
def start(k):
    r=obj[k];rootcol[k]=group(k+' · '+r.get('name',k),arch)
    for a in list(r.children):
        assert a.type=='MESH',a
        bpy.data.objects.remove(a,do_unlink=True)
    r['QS62_form']='依据实景重新分翼，原始数据字段属历史估算'
    return r
def archive(k):
    # Preserve an uncertain massing option intact. Use a continuous roof instead of guessing the inter-building boundary.
    for a in [obj[k]]+list(obj[k].children):
        for c in list(a.users_collection):c.objects.unlink(a)
        old.objects.link(a)
    obj[k]['QS62_form']='保留原候选，实景可见连续翼无法分号。开集合03并关02可对照'
class Part:
    def __init__(self,k,label,src,world=None):
        self.k=k;self.src=src;self.label=label;self.v=[];self.f=[];self.ms=[];self.r=obj.get(k)
        self.base=Matrix.Identity(4) if world is None else (self.r.matrix_world.inverted()@world if self.r else world)
        self.at()
    def at(self,x=0,y=0,a=0,z=0):
        self.t=self.base@mtx(x,y,z,a);return self
    def geo(self,v,f,m):
        i=len(self.v);self.v.extend(tuple(self.t@V(q)) for q in v)
        self.f.extend(tuple(i+j for j in a) for a in f);self.ms.extend([m]*len(f))
    def poly(self,p,z,h,m):
        if sum(u[0]*v[1]-v[0]*u[1] for u,v in zip(p,p[1:]+p[:1]))<0:p=p[::-1]
        n=len(p)
        self.geo([(x,y,t) for t in (z,z+h) for x,y in p],[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)
    def box(self,x,y,z,w,d,h,m):
        assert min(w,d,h)>0,(self.k,w,d,h)
        self.poly([(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)],z-h/2,h,m)
    def pipe(self,a,b,r,m,n=10):
        u=V(a);v=V(b);q=(v-u).normalized();i=q.orthogonal().normalized();j=q.cross(i)
        self.geo([c+r*(i*cos(2*pi*t/n)+j*sin(2*pi*t/n)) for c in [u,v] for t in range(n)],[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(q,(q+1)%n,n+(q+1)%n,n+q) for q in range(n)],m)
    def sign(self,text,x,y,z,w,h,m,vert=False):
        data=bpy.data.curves.new('62字稿','FONT');data.font=font;data.body=('\n'.join(text) if vert else text);data.align_x='CENTER';data.align_y='CENTER';data.extrude=.014;data.resolution_u=4
        a=make(s.collection,'62字稿',data);bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        vs=np.array([v.co[:] for v in me.vertices]);vs=(vs-vs.min(0))/np.ptp(vs,axis=0)-.5
        self.geo([(x+q*w,y-t*.059,z+r*h) for q,r,t in vs],[tuple(f.vertices) for f in me.polygons],m)
        bpy.data.objects.remove(a,do_unlink=True);bpy.data.curves.remove(data);bpy.data.meshes.remove(me)
    def window(self,x,y,z,w,h,n=3,frame=None,pane=None,trans=.21):
        # Independent, recessed glazing and returns, positive Y into the opening.
        frame=frame or al;B=self.box
        pane=pane or glass[(int(abs(x*19+z*5))%6)]
        B(x,y+.095,z,w,.088,h,pane)
        for i in range(n+1):B(x+w*(i/n-.5),y,z,.073,.155,h,frame)
        for f in [-.5,trans,.5]:B(x,y,z+h*f,w,.143,.064,frame)
    def bays(self,x,y,w,n,z0,levels,pitch,ww,wh,div=3,wall=None,frame=None,pane=None,ret=.32):
        B=self.box;wall=wall or sg;step=w/n
        assert step>ww and pitch>wh
        for i in range(n+1):
            u=x-w/2+i*step
            if i in (0,n):u+= (1 if i==0 else -1)*(step-ww)/4
            B(u,y+ret/2,z0+levels*pitch/2,(step-ww)*(.5 if i in (0,n) else 1),ret,levels*pitch,wall)
        for j in range(levels):
            v=z0+pitch*(j+.55)
            B(x,y+ret/2,v-wh/2-(pitch*.55-wh/2)/2,w,ret,pitch*.55-wh/2,wall)
            B(x,y+ret/2,v+wh/2+(pitch*.45-wh/2)/2,w,ret,pitch*.45-wh/2,wall)
            for i in range(n):self.window(x+(i-(n-1)/2)*step,y+ret*.56,v,ww,wh,div,frame,pane)
    def steps(self,x,y,z,w,n,dh=.15,d=.35):
        for i in range(n):self.box(x,y-(i+.5)*d,z-i*dh-(n-i)*dh/2-.5,w,d,(n-i)*dh+1,gr)
    def end(self,root=False):
        name='SM_'+self.k+' · '+self.label;me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update()
        ms={m:i for i,m in enumerate(dict.fromkeys(self.ms))}
        for m in ms:me.materials.append(m)
        me.polygons.foreach_set('material_index',[ms[m] for m in self.ms])
        assert not me.validate(),name
        if any(m in glass+[blue] for m in ms):
            a=me.attributes.new('Q6_room','FLOAT','FACE')
            a.data.foreach_set('value',np.random.default_rng(sum(map(ord,name))).uniform(.15,.85,len(self.ms)).astype('f'))
        # Font triangulation can leave collinear slivers. Keep the per-face attributes.
        areas=np.empty(len(me.polygons),'f');me.polygons.foreach_get('area',areas)
        if np.any(areas<1.e-9):
            import bmesh
            bm=bmesh.new();bm.from_mesh(me)
            bad=[f for f in bm.faces if areas[f.index]<1.e-9]
            print('Degenerate faces',name,len(bad),flush=True)
            bmesh.ops.delete(bm,geom=bad,context='FACES')
            bm.to_mesh(me);bm.free();me.update()
            assert not me.validate(),name
        if root:
            ob=self.r;ob.data=me
        else:ob=make(rootcol.get(self.k,grouped),name,me,self.r)
        ob['QS62_src']=self.src;ob['QS62_key']=self.k;ob['QS62_estimate']=True;return ob
def shot(ref,eye,target,hfov,change,limit,extra=''):
    return dict(ref=ref,eye=tuple(eye),target=tuple(target),hfov=hfov,change=change,limit=limit,extra=extra)
def cam(s,c,n,r):
    d=bpy.data.cameras.new(n);a=make(c,n,d);a.location=r['eye']
    a.rotation_euler=(V(r['target'])-V(r['eye'])).to_track_quat('-Z','Y').to_euler()
    d.lens=18/tan(radians(r['hfov']*.5));d.clip_start=.08;d.clip_end=6500
    a['reference']=r['ref'];a['camera_fit']='目视及特征点拟合 · 非测量';return a
