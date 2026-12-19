"""TASK06.2 · west. Map M06 + archived S03/S20 and dated views W01/W05/W06.
All dimensions inferred in QS_LOCAL_01 metres. No downloads or file writes.
"""
import bpy
from math import sin, cos, radians, pi, sqrt
from mathutils import Vector, Matrix

# Linear reflectance values. Names local to this task.
palette = {
    '白': (.75,.749,.704), '冷白': (.63,.668,.671), '檐': (.88,.868,.819),
    '地脚': (.24,.261,.272), '窗': (.068,.125,.147), '玻璃': (.027,.084,.142),
    '门': (.037,.052,.048), '铝': (.46,.506,.53), '暗': (.059,.061,.071),
    '石': (.38,.364,.335), '瓦': (.164,.139,.122), '顶': (.228,.205,.205),
    '铺': (.519,.464,.414), '石带': (.19,.154,.138), '砖': (.278,.077,.051),
    '墙': (.47,.48,.464), '灰砖': (.39,.409,.394), '字': (.027,.037,.164),
    '深褐': (.072,.019,.013), '木': (.159,.058,.033), '铜': (.46,.32,.152),
    '园': (.074,.164,.03), '青砖': (.143,.383,.306), '树红': (.183,.041,.033),
}
def mats():
    result={}
    for k,rgb in palette.items():
        mat=bpy.data.materials.new('QS62 西教 · '+k)
        mat.diffuse_color=(*rgb,1)
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Base Color'].default_value=(*rgb,1)
        bsdf.inputs['Roughness'].default_value=.2 if k in ('窗','门','玻璃','铝') else .66
        if k in ('窗','玻璃','门','铝','铜'):
            bsdf.inputs['Metallic'].default_value=.65 if k in ('铝','铜') else .28
        if k in ('石','铺','灰砖','白','墙','顶','瓦','木'):
            nodes,links=mat.node_tree.nodes,mat.node_tree.links
            co=nodes.new('ShaderNodeTexCoord'); co.location=(-1050,-140)
            tex=nodes.new('ShaderNodeTexNoise');tex.location=(-820,-140)
            tex.inputs['Scale'].default_value=7 if k in ('顶','瓦','木') else 30
            links.new(co.outputs['Object'],tex.inputs['Vector'])
            ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-550,-100)
            for el,coef in zip(ramp.color_ramp.elements,(.77,1.06)):
                el.color=tuple(min(1.,c*coef) for c in rgb)+(1.,)
            links.new(tex.outputs['Fac'],ramp.inputs[0])
            links.new(ramp.outputs['Color'],bsdf.inputs['Base Color'])
        result[k]=mat
    return result

class Kit:
    def __init__(self,root,collection,mats,offset=(0,0,0),angle=0):
        self.q,self.c,self.m=root,collection,mats
        self.k=root['building_id'] if root else 'F06'
        self.xf=Matrix.Translation(offset) @ Matrix.Rotation(radians(angle),4,'Z')
        self.local=(root.matrix_world.inverted() @ self.xf if root else self.xf)
        self.reset()
    def reset(self):
        self.v=[];self.f=[];self.colors=[]
    def world(self,x,y,z):
        return tuple(round(i,4) for i in self.xf @ Vector((x,y,z)))
    def prism(self,base,top,m):
        i=len(self.v);n=len(base)
        self.v.extend(tuple(self.local @ Vector(pt)) for pt in [*base,*top])
        ids=list(range(i,i+n));self.f.extend([ids[::-1],[j+n for j in ids]])
        for a,b in zip(ids,ids[1:]+ids[:1]):self.f.append([a,b,b+n,a+n])
        self.colors.extend([m]*(n+2))
    def poly(self,xy,z0,z1,m):
        if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(xy,xy[1:]+xy[:1]))<0:xy=xy[::-1]
        self.prism([(x,y,z0) for x,y in xy],[(x,y,z1) for x,y in xy],m)
    def box(self,x1,x2,y1,y2,z1,z2,m):
        assert (x1<x2 and y1<y2 and z1<z2), (self.k,x1,x2,y1,y2,z1,z2)
        self.poly([(x1,y1),(x2,y1),(x2,y2),(x1,y2)],z1,z2,m)
    def rod(self,a,b,r,m,n=10):
        a,b=Vector(a),Vector(b);d=(b-a).normalized()
        u=d.orthogonal().normalized()*r;v=d.cross(u)
        ring=[cos(i*2*pi/n)*u+sin(i*2*pi/n)*v for i in range(n)]
        self.prism([a+p for p in ring],[b+p for p in ring],m)
    def caption(self,txt,x,y,z,width,height,m,yaw=0,font='STXINGKA.TTF'):
        font=bpy.data.fonts.load('C:/Windows/Fonts/'+font,check_existing=True)
        d=bpy.data.curves.new('西教排字','FONT')
        d.font=font;d.body=txt;d.align_x=d.align_y='CENTER'
        d.resolution_u=5;d.extrude=.013;d.fill_mode='BOTH'
        o=bpy.data.objects.new('SM_西教 · 排字',d);self.c.objects.link(o)
        bpy.context.view_layer.update()
        mesh=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        tr=(self.local @ Matrix.Translation((x,y,z)) @ Matrix.Rotation(radians(yaw),4,'Z') @
            Matrix.Rotation(pi/2,4,'X') @ Matrix.Diagonal((width/o.dimensions.x,height/o.dimensions.y,1.,1.)))
        mesh.transform(tr);mesh.materials.append(self.m[m])
        import bmesh
        mesh.update()
        bm=bmesh.new();bm.from_mesh(mesh)
        bad=[f for f in bm.faces if mesh.polygons[f.index].area<1.e-9]
        if bad:
            print('Degenerate faces',txt,len(bad),flush=True)
            bmesh.ops.delete(bm,geom=bad,context='FACES')
            bm.to_mesh(mesh);mesh.update()
        bm.free()
        bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(d)
        if font.users==0:bpy.data.fonts.remove(font)
        self.attach(mesh,'题字 '+txt[:12])
    def attach(self,mesh,title):
        mesh.name='SM_'+self.k+' · 西教 '+title
        o=bpy.data.objects.new(mesh.name,mesh)
        self.c.objects.link(o);o.parent=self.q
        o['TASK062_ref']='S03_2 S03_3 W01 M06' if self.k!='T40' else 'W05 W06 W03 M01'
        if self.k=='T33':o['TASK062_ref']+=' S20_1 S20_2 S20_3 S20_4'
        return o
    def flush(self,title,base=False):
        if not self.f:return
        mesh=bpy.data.meshes.new(self.k+' '+title)
        mesh.from_pydata(self.v,[],self.f)
        mi={m:i for i,m in enumerate(dict.fromkeys(self.colors))}
        for m in mi:mesh.materials.append(self.m[m])
        mesh.polygons.foreach_set('material_index',[mi[m] for m in self.colors])
        mesh.update();assert not mesh.validate()
        if base:
            self.q.data=mesh
        else:self.attach(mesh,title)
        self.reset()
    def roof(self,x1,x2,y1,y2,z,m='顶'):
        B=self.box
        B(x1,x2,y1,y2,z-.25,z,m)
        for x in (x1,x2-.24):B(x,x+.24,y1,y2,z,z+.64,'檐')
        for y in (y1,y2-.24):B(x1+.24,x2-.24,y,y+.24,z,z+.64,'檐')
        for i in range(1,round((x2-x1)/6)):
            x=x1+i*(x2-x1)/round((x2-x1)/6)
            B(x-.018,x+.018,y1+.24,y2-.24,z,z+.01,'石带')
    def lights(self,x1,x2,y,z1,z2,sash=3,face=1,swap=False,frame='檐',glass='窗'):
        """Separate mullioned sash. Only put this into a modelled reveal."""
        def rect(a,b,c,d,depth,mat):
            p,q=sorted((y,y+depth*face))
            if swap:self.box(p,q,a,b,c,d,mat)
            else:self.box(a,b,p,q,c,d,mat)
        rect(x1,x2,z1,z2,.045,glass)
        for i in range(sash+1):
            x=x1+.034+(x2-x1-.068)*i/sash
            rect(x-.033,x+.033,z1,z2,.105,frame)
        for z in (z1+.033,z1+(z2-z1)*.7,z2-.033):
            rect(x1,x2,z-.033,z+.033,.11,frame)

def court_wings(a,k):
    # QS_LOCAL_01 rotated local X = NE, Y = NW. The courtyards are open to sky.
    B=a.box;R=a.rod
    # M06 traces each wing separately. Heights are a compromise between VR and the DEM.
    x1,x2,y1,y2,ground,roof={
        'T37':(-24,19.5,-49,-30,25.2,42.6),
        'T38':(-25,21,-4,15.5,26.8,43.8),
        'T39':(-24,21,40,59.8,28.5,45.5)
    }[k]
    B(x1,x2,y1,y2,18,ground,'地脚');a.flush('坡脚与承台',True)
    B(x1,x2,y1+.45,y2-.45,ground,roof-.25,'白')
    # S03_3 and W01. Four floor bands, curtain corners set clear of wing ends.
    h=(roof-ground-.25)/4
    for y,d in ((y1,-1),(y2,1)):
        if (k=='T39' and d==1):
            B(x1,x2,y2-.45,y2,ground,roof-.25,'白');continue
        p,q=sorted((y,y-d*.45));P,Q=sorted((y+d*.19,y-d*.45))
        n=9 if k=='T37' and d<0 else 8
        for j in range(n+1):
            x=x1+.25+(x2-x1-.5)*j/n
            B(x-.25,x+.25,P,Q,ground,roof-.25,'檐')
        for i in range(4):
            z=ground+h*i
            B(x1,x2,p,q,z,z+1.02,'冷白')
            B(x1,x2,p,q,z+h-.72,z+h,'檐')
            for j in range(n):
                x=x1+.5+(x2-x1-.5)*j/n
                a.lights(x,x+(x2-x1-.5)/n-.5,y-.39*d,z+1.02,z+h-.72,4,d)
    a.roof(x1,x2,y1,y2,roof)
    if k!='T38':
        # Projecting eaves on the outer flanks.
        for i in range(11):
            x=x1+.65+i*3.8;y=y1 if k=='T37' else y2-1.5
            B(x,x+3.48,y-.55,y+2.05,roof+.35,roof+.54,'白')
    if k!='T39':R((x2,y1+6.1,roof-2.5),(x2+.14,y1+6.1,roof-2.5),.52,'玻璃',20)
    a.flush('教学翼与院侧开间')
    if k=='T39':
        # The second sky court closes with a short, lower level front gallery.
        B(13.5,20.8,15.5,40,26.2,42.25,'冷白')
        for i in range(3):
            for j in range(4):
                y=16+j*5.89;z=30.55+3.82*i
                a.lights(y,y+5.38,20.81,z,z+2.32,4,1,True)
        a.roof(13.5,21,15.5,40,42.5)
        B(19,22.3,40.1,49.3,27,46.2,'白')
        a.roof(19,22.3,40.1,49.3,46.4)
        a.flush('北翼短连廊与凸梯间')
        return
    # Courtyard return galleries, with a shaded passage behind the two central piers.
    lo,hi,z0,z1=(-30,-4,27.8,43.35) if k=='T37' else (15.5,40,29.1,44.85)
    B(-24,-20,lo,hi,20,z1-.25,'白');B(-20,-16,lo,hi,z0+3.77,z1-.25,'冷白')
    for y in (lo+.25,lo+4.3,(lo+hi)/2,hi-4.45,hi-.25):B(-20,-15.95,y-.23,y+.23,22,z0+3.77,'檐')
    for j in range(6):
        y=lo+.31+j*(hi-lo)/6
        for i in range(3):
            z=z0+4.35+i*3.64
            a.lights(y,y+(hi-lo)/6-.62,-15.99,z,z+2.27,4,1,True)
    a.roof(-24,-16,lo,hi,z1)
    B(-25.5,-24,lo+4.1,hi-4.2,23.9,z1+.71,'白')
    # Geometric courtyard tiling seen from both VR headings.
    B(-16,14,lo,hi,20,z0,'铺')
    for x in (-13,-7,5,11):B(x,x+.42,lo,hi,z0,z0+.035,'石带')
    for y in (lo+3.4,lo+7,hi-7,hi-3.4):B(-16,14,y,y+.46,z0,z0+.04,'石带')
    B(-6.9,5.3,lo+7,hi-7,z0,z0+.047,'石带')
    B(-5,3.4,lo+8,hi-8,z0+.047,z0+.088,'石')
    a.flush('内院架空连廊与院心铺地')
    if k=='T38':return
    # S03_3 · curved, recessed blue facade on front linking wing.
    def front(y):return 24.55-3.35*((y+17)/15)**2
    for i in range(16):
        l=-31+i*1.75;r=l+1.75
        for dd,d,z1,z2,m in ((0,-8,24,29,'砖'),(0,-8,29,42.31,'玻璃'),(.58,-8,42.31,42.64,'顶'),(.58,.21,42.64,43.24,'檐'),(3.8,.01,28.54,28.81,'铝')):
            a.poly([(front(l)+dd,l),(front(r)+dd,r),(front(r)+d,r),(front(l)+d,l)],z1,z2,m)
        R((front(l),l,29),(front(l),l,42.31),.048,'暗',6)
    for y in (-29,-22,-13,-5):R((front(y)+3,y,21),(front(y)+3,y,28.65),.135,'铝')
    for l,r in ((-40,-31),(-3,3)):
        B(16,21.5,l,r,21,42.52,'白')
        B(19,21.5,l,r,42.52,42.85,'瓦')
    a.flush('弧幕墙和红砖架空门廊')

def west31(a):
    B=a.box
    for x1,x2 in ((40,65),(82,110)):
        B(x1,x2,24,46,19,27.8,'地脚')
    a.flush('两翼基础',True)
    for x1,x2,n in ((40,65,5),(82,110,6)):
        B(x1,x2,24.48,46,27.8,51.35,'白')
        for i in range(n+1):
            x=x1+.25+i*(x2-x1-.5)/n
            B(x-.25,x+.25,23.73,24.48,27.8,51.35,'檐')
        for i in range(5):
            z=28.2+i*4.63
            B(x1,x2,24,24.48,z,z+1.15,'白')
            B(x1,x2,24,24.48,z+3.61,z+4.63,'白')
            for j in range(n):
                x=x1+.5+j*(x2-x1-.5)/n
                a.lights(x,x+(x2-x1-.5)/n-.5,24.44,z+1.15,z+3.61,4,-1)
                B(x-.1,x+(x2-x1-.5)/n-.4,23.22,24.11,z+3.6,z+3.84,'白')
        a.roof(x1,x2,24,46,51.6,'瓦')
    # S03_3 seven stair landing windows. Not a seven-storey inference.
    B(110,113,27.5,38,25,52.2,'白')
    for i in range(7):
        z=29.3+3.28*i
        B(113,113.29,27.5,38,z-.67,z+.92,'白')
        for y1,y2 in ((27.5,31.2),(34.3,38)):B(113,113.29,y1,y2,z+.92,z+2.61,'白')
        a.lights(31.2,34.3,113.02,z+.92,z+2.61,3,1,True)
    a.roof(108,113.32,27.5,38,52.44,'顶')
    a.flush('错层双翼和七级梯窗')
    # Glazed link over open entrance under twin roof ridges.
    B(65,82,27,44,32.75,49.2,'玻璃')
    for j in range(4):B(65,82,26.55,44.3,32.7+4.04*j,33.2+4.04*j,'铝')
    for x in (65.9,70,77.4,81.1):B(x-.31,x+.31,26.49,27,20,49.55,'白')
    B(65,82,25.8,45,49.2,49.67,'暗')
    for x in (65,69,74,79,82):B(x-.24,x+.24,21,48,49.6,51.95,'白')
    for y in (21,24.2,32.9,37.3,45.4,48):B(64.69,82.31,y-.21,y+.21,51.65,52.1,'檐')
    for y in (26,29.45,32.9,36.35,39.8):B(65,82,y,y+.44,49.65,50.36,'铝')
    for x in (60.7,65.4,81.6,86.3):B(x-.7,x+.7,16.6,18.2,23.6,34.22,'砖')
    B(60,87,16.6,18.2,33.94,35.47,'砖')
    B(60,87,17.44,26.8,32.34,32.77,'灰砖')
    B(65,82,25.18,27.1,27.47,32.59,'门')
    for x in range(66,83,2):B(x-.067,x+.067,25,25.26,27.45,32.61,'铝')
    B(60,87,15.2,26.63,22.03,27.83,'石')
    for j in range(23):B(60.41,86.59,14.88-j*.32,15.2-j*.32,22.06,27.82-j*.159,'石')
    for x in (64.31,82.69):B(x-.7,x+.7,21.61,24.23,27.75,53.38,'白')
    for j in range(28):
        x=60+j;z=52.61+.018*(x-73.5)**2
        z1=52.61+.018*(x+1-73.5)**2
        pts=[(x,19.8,z),(x+1,19.8,z1),(x+1,41,z1),(x,41,z)]
        a.prism(pts,[(u,v,w+.45) for u,v,w in pts],'顶')
    a.flush('挑空门厅、折檐和砖色门架')

def hospital(a):
    B=a.box;R=a.rod
    B(-816,-767,-257,-243,11,15.5,'地脚');B(-790,-761,-292,-257,11,15.5,'地脚')
    a.flush('折角基础',True)
    B(-790,-761,-292,-257,15.5,27.6,'冷白')
    a.roof(-790,-761,-292,-257,27.85,'瓦')
    # Segmented canopy over the concave west wall.
    for i in range(12):
        p=-292+i*35/12;q=p+35/12
        f=lambda y:-797+3.5*(1-((y+274.5)/17.5)**2)
        poly=[(-790,p),(-790,q),(f(q),q),(f(p),p)]
        a.poly(poly,15.2,25.9,'玻璃');a.poly(poly,25.9,26.23,'铺')
        if i%3==0:R((f(p)-.06,p,14),(f(p)-.06,p,25.98),.22,'砖')
    # Offset tower at east. Through passage below two stacks of north windows.
    B(-816,-786,-257,-243.45,15.5,33,'白')
    B(-786,-778,-257,-249,15.5,24.1,'地脚')
    B(-786,-778,-257,-243.45,24.1,33,'白')
    B(-778,-767,-257,-243.45,15.5,33,'白')
    for i in range(10):
        x=-804.75+i*3.76
        for j in range(4):
            if i in (5,6) and j<2:continue
            z=15.54+j*4.28
            B(x,x+3.76,-243.45,-243,z,z+1,'冷白')
            B(x,x+3.76,-243.45,-243,z+3.2,z+4.28,'白')
            B(x,x+.36,-243.45,-242.62,z,z+4.28,'檐')
            if i<2:B(x+.36,x+3.76,-243.45,-243.11,z+1,z+3.2,'冷白')
            else:a.lights(x+.36,x+3.76,-243.4,z+1,z+3.2,3)
    a.roof(-816,-767,-257,-243,33.25,'瓦')
    B(-771.8,-767.15,-247,-241.78,14.8,34.9,'白')
    for i in range(18):
        z=16.35+i*.97
        for x in (-771.64,-769.52):B(x,x+1.85,-241.78,-241.7,z,z+.52,'窗')
    for y in (-246.4,-244.58,-242.76):R((-769,y,34.9),(-769,y,38.24),.064,'铝')
    a.roof(-771.8,-767.15,-247,-241.78,35.1)
    a.flush('四排北窗、穿行口、东塔与南侧低翼')

def international(a):
    B=a.box;R=a.rod
    # Local x = east taken from north-east corner. Camera on the road to east.
    B(-37,0,-20,0,14.9,19.45,'地脚')
    a.flush('东入口坡脚',True)
    B(-37,0,-20,-.61,19.45,36.86,'白')
    B(-37,0,-.61,0,18.17,19.45,'冷白')
    for i in range(10):
        x=-37+i*3.7
        B(x,x+.23,-.61,.14,19.45,36.86,'檐')
        for j in range(4):
            z=19.45+4.3*j
            B(x,x+3.7,-.61,-.16,z,z+1.28,'白')
            B(x,x+3.7,-.61,.12,z+3.87,z+4.3,'檐')
            if i>=8:B(x+.23,x+3.7,-.61,-.27,z+1.28,z+3.87,'冷白')
            else:a.lights(x+.23,x+3.7,-.5,z+1.28,z+3.87,3)
    B(-.24,0,-.61,.14,19.45,36.86,'檐')
    for j in range(4):
        z=19.45+4.3*j
        for h in (1.23,3.72):B(0,.014,-20,0,z+h,z+h+.018,'石')
    a.roof(-37,0,-20,0,37.11)
    a.flush('北翼实墙、凹格窗与端墙')
    B(-.08,2.72,-13,-6,17.9,20.32,'白')
    B(0,2.72,-13,-8.28,20.32,35.29,'白')
    B(0,2.62,-8.28,-8,20.32,24.25,'冷白')
    B(0,2.73,-8.52,-5.64,23.93,24.39,'檐')
    a.lights(.27,1.97,-8,20.32,22.68,2,1,False,'铝','门')
    for y in (-11.95,-11.03,-10.11):
        for j in range(14):
            z=20.39+j*.9
            B(2.71,2.77,y,y+.59,z,z+.62,'地脚')
            for yy in (y-.165,y+.59):B(2.72,3.04,yy,yy+.165,z,z+.62,'白')
            B(2.72,3.04,y-.165,y+.755,z+.62,z+.9,'白')
    B(0,2.65,-8.1,-6,20.31,20.4,'木')
    for i in range(11):
        y=-6+i*.305
        B(0,2.61,y,y+.305,18.48,20.4-i*.166,'木')
        B(0,2.64,y+.266,y+.315,20.36-i*.166,20.4-i*.166,'深褐')
    for i in range(12):
        y=-6+i*.302;z=20.4-i*.166
        B(2.45,2.55,y-.05,y+.05,z-.16,z+1.02,'木')
    for h in (.22,1.03):R((2.5,-6,20.4+h),(2.5,-2.68,18.575+h),.078,'深褐',8)
    for y in (-8,-7.4,-6.7):B(2.45,2.55,y-.05,y+.05,20.35,21.43,'木')
    B(2.42,2.58,-8.06,-5.96,21.35,21.48,'深褐')
    a.flush('门洞、格墙、雨棚与木色踏步')
    a.caption('江苏师范大学国际学院',.053,-3.04,21.38,4.59,.51,'字',90)
    a.caption('INTERNATIONAL COLLEGE OF JIANGSU NORMAL UNIVERSITY',.053,-3.04,20.99,4.62,.104,'字',90,'timesbd.ttf')
    # Only the outline is legible. No invented central heraldry.
    for rad in (.42,.36):
        pts=[(.056,-3.04+rad*cos(i*pi/16),22.33+rad*sin(i*pi/16)) for i in range(32)]
        for p,q in zip(pts,pts[1:]+pts[:1]):R(p,q,.026,'字',6)
    B(-.5,4.85,-7.85,.57,17.47,18.572,'石带')
    B(4.85,13.5,-15.1,8,14.92,18.497,'石')
    B(-1.11,4.85,.57,7.62,16.6,18.55,'青砖')
    B(-1,3.24,1.64,7.62,18.54,18.86,'青砖')
    for y in (.64,1.67):
        B(-1,3.24,y,y+.085,18.54,18.88,'树红')
    for x,y in ((2.21,2.68),(2.21,5.41)):
        for yy in (y-.73,y+.73):
            for xx in (x-.21,x+.21):R((xx,yy,18.86),(xx,yy,19.36),.042,'暗')
        for j in range(5):
            B(x-.27+j*.115,x-.164+j*.115,y-.92,y+.92,19.26,19.32,'木')
            B(x-.288,x-.224,y-.92,y+.92,19.32+j*.101,19.41+j*.101,'木')
    R((3.93,.04,18.54),(3.93,.04,22.16),.079,'暗',12)
    for x,y in ((0,0),(-.45,0),(.45,0),(0,.45),(0,-.45)):
        R((3.93,.04,21.73),(3.93+x,.04+y,22.11),.035,'暗')
        z=22.35+(.25 if x==y else 0)
        for i in range(7):
            t0=-pi/2+i*pi/7;t1=t0+pi/7
            ring=lambda t:[(3.93+x+.205*cos(t)*cos(j*pi/6),.04+y+.205*cos(t)*sin(j*pi/6),z+.205*sin(t)) for j in range(12)]
            a.prism(ring(max(-1.55,t0)),ring(min(1.55,t1)),'檐')
    a.flush('入口铺地、长椅与庭灯')

def letters(a):
    """T40 keep the original shell and upper storeys. Replace the stair and add a curved vestibule."""
    B=a.box;R=a.rod
    # Wall plane -7.22 m. Treads based on scale of the people on the upper landing.
    z=32.86
    B(-10.22,10.22,-11.3,-7.05,28.8,z,'灰砖')
    for j in range(19):
        y=-11.3-j*.298
        B(-9.96,9.96,y-.298,y,29.04,z-.146*j,'石')
        B(-9.96,9.96,y-.32,y-.26,z-.146*j-.045,z-.146*j,'墙')
    for side in (-1,1):
        x=10.05*side
        B(x-.19,x+.19,-11.3,-7.03,29,34,'墙')
        for j in range(19):
            y=-11.3-j*.298
            B(x-.19,x+.19,y-.298,y,29,34-.146*j,'墙')
        R((x,-11.3,33.97),(x,-16.99,31.18),.192,'灰砖',8)
        for yy in (0,1.8,3.6,5.66):
            R((x,-11.3-yy,33.8-.49*yy),(x,-11.3-yy,34.38-.49*yy),.038,'铝')
        R((x,-11.3,34.38),(x,-16.96,31.6),.042,'铝')
    a.flush('宽梯、实心梯帮和金属扶手')
    # Existing low-resolution back and roof are explicitly retained.
    B(-7.31,7.31,-7.27,-7.225,30.1,39.58,'墙')
    for side in (-1,1):
        x=side*7.41;B(x-.4,x+.4,-9.2,-7.02,z,41.24,'灰砖')
        x=side*4.34
        R((x,-10.16,z),(x,-10.16,41.24),.357,'铝',28)
        for i in range(5):R((x,-10.16,z+i*1.62),(x,-10.16,z+.04+i*1.62),.361,'暗',28)
        for y in (36.53,39.33,40.88):
            B(x-.29,x+.29,-10.02,-7.08,y,y+.32,'铝')
        x=side*9.55
        B(x-1.8,x+1.8,-8.02,-7.02,z,40.78,'灰砖')
        for zz in (z+.11,z+3.46):
            a.lights(x-1.42,x+1.42,-8.035,zz,zz+2.55,3,-1)
    B(-7.46,7.46,-9.21,-7.1,39.02,39.71,'灰砖')
    a.lights(-6.89,6.89,-7.32,z+.05,39.01,13,-1)
    # Paired curves delineate the recessed door glass and the silver fascia.
    def arc(x):return -9.84+.0508*x*x
    for i in range(20):
        l=-5.91+i*.591;r=l+.591
        def band(z0,z1,d,thick,m):
            a.poly([(l,arc(l)+d),(r,arc(r)+d),(r,arc(r)+d+thick),(l,arc(l)+d+thick)],z0,z1,m)
        band(z,z+2.28,.187,.115,'门' if 7<=i<13 else '窗')
        band(z+.92,z+1,.148,.065,'树红')
        if i%2==0:
            R((l,arc(l)+.17,z),(l,arc(l)+.17,z+2.28),.039,'铝',6)
        band(z+2.28,z+3.14,.12,.45,'暗')
        for h in range(7):band(z+2.28+.13*h,z+2.339+.13*h,-.012,.17,'铝')
        band(z+3.14,z+4.18,0,.32,'铝')
        band(z+4.18,z+4.26,-.05,.42,'暗')
        band(z+4.26,z+4.5,-.18,.61,'铝')
        R((l,arc(l),z+3.15),(l,arc(l),z+4.17),.013,'地脚',6)
    for x in (-3.05,-1.52,0,1.52,3.05):
        B(x-.6,x+.6,arc(x)-.24,arc(x)-.145,z+2.355,z+3.046,'铜')
    for c,x in zip('文学院',(-1.24,0,1.24)):
        a.caption(c,x,arc(x)-.073,z+3.66,.86,.68,'深褐',x*5.77)
    B(-3.4,3.4,-8.71,-8.07,z+4.92,z+6.73,'暗')
    a.flush('弧形玻璃门厅、百叶、圆柱与横屏')

def plaza(a):
    # S03_2/3. Keep the inherited square centre and underlying terrain.
    B=a.box;R=a.rod
    z=22.29
    def strip(a0,a1,r0,r1,z0,z1,m,center=(0,0),steps=50):
        def point(t,r):return (center[0]+r*cos(radians(t)),center[1]+r*sin(radians(t)))
        for i in range(steps):
            lo=a0+(a1-a0)*i/steps;hi=a0+(a1-a0)*(i+1)/steps
            a.poly([point(lo,r0),point(lo,r1),point(hi,r1),point(hi,r0)],z0,z1,m)
    R((0,0,20.1),(0,0,z),23.97,'铺',96)
    for r in (2.24,15.4,16.21):strip(0,360,r,r+.26,z,z+.025,'砖',steps=96)
    for lo,hi in ((-23,39),(53,114),(128,195)):
        strip(lo,hi,16.52,20.3,z,z+.24,'砖',steps=20)
        strip(lo+.3,hi-.3,16.8,19.99,z+.24,z+.48,'园',steps=20)
    # Opposed curves and the grass island on the southeastern rim.
    for ang in (-45,75,195):
        cx=24*cos(radians(ang));cy=24*sin(radians(ang))
        for r in (11,13.1,15.2,17.3):
            t=180+ang
            edge=180/pi*__import__('math').acos((24*24+r*r-15.41**2)/(48*r))
            strip(t-edge,t+edge,r,r+.16,z+.02,z+.048,'砖',(cx,cy),30)
    strip(88,182,.1,8.83,z,z+.12,'园',(12.7,-12.7),32)
    strip(88,182,8.83,9.22,z,z+.14,'砖',(12.7,-12.7),32)
    R((0,0,z),(0,0,z+.13),1.22,'砖',32)
    R((0,0,z+.13),(0,0,z+12.4),.087,'铝',12)
    a.flush('西部环形广场旗台与弧状拼花')

def apply(s,roots):
    assert bpy.app.version[:3]==(5,0,1)
    group=bpy.data.collections.new('QS62 | 西部教学与环形广场')
    bpy.data.collections['JSNU_CAMPUS'].children.link(group)
    m=mats();out={}
    def make(k,off=(0,0,0),angle=0):
        root=roots[k]
        for o in list(root.children):
            if k=='T40' and '入口与台阶' not in o.name and '原门框' not in o.name:continue
            assert o.type=='MESH' and len(o.children)==0
            bpy.data.objects.remove(o,do_unlink=True)
        return Kit(root,group,m,off,angle)
    # S03_2 + S03_3 joint fit to 22 roof / plaza controls in M06. Angles from north, clockwise.
    eye=(-806.01,-98.91,157.0)
    def aerial(ref,change,limit):
        az=radians(171.57+(90 if ref=='S03_3' else 0))
        return dict(ref=ref,eye=eye,target=(eye[0]+100*sin(az),eye[1]+100*cos(az),85.67),
            hfov=103.15,change=change,limit=limit)
    for k,detail in (
        ('T37','西教南翼、蓝色弧形幕墙、红色门廊和南侧内院'),
        ('T38','中央独立教学翼、北院架空通廊与院侧分格'),
        ('T39','北侧终端翼、矮连廊和凸出梯间')):
        court_wings(make(k,(-934.6,-267.3,0),45),k)
        out[k]=aerial('S03_3',detail+'，由三栋独立体量改成双天井相连组团。','M01、M06 按排次划翼，W01 见南端。结构缝、地坪差、侧窗与背墙仍待核，连廊分属为建模约定。')
    west31(make('T31',(-934.6,-267.3,0),45))
    bx=Matrix.Translation((-934.6,-267.3,0)) @ Matrix.Rotation(radians(45),4,'Z')
    out['T31']=dict(ref='T31',eye=tuple(bx@Vector((106,-20,26.4))),target=tuple(bx@Vector((74,20,39))),hfov=65,change='分离双翼，重做中间连架、上挑檐、七排梯窗及红砖矩形门架。',limit='W01、S03_3 佐证双翼。梯窗不等于七个楼层。入口级数与背面估算。',extra='S03_3 W01')
    hospital(make('T36'))
    out['T36']=aerial('S03_2','复核南侧校门旁折角轮廓，北翼四排窗、东侧窄塔、二层高穿行口和南侧低翼。','M01 地图标注校医院。只确认此处建筑组团，机构使用范围、南翼墙面、入口与通道深度不明确。')
    international(make('T33',(-772,-157.5,0)))
    out['T33']=dict(ref='S20_1',eye=(-763.5,-153.13,20.52),target=(-771.84,-161.76,20.52),hfov=102,
        change='S03_2、S20_1–4 与 M06 对应运动场西侧北翼。重构折入的学院入口、木色阶梯、镂格、院名、北翼凹窗、铺地、灯和长椅。',
        limit='以旧影像记录国际学院，现状未核。院徽仅画边圈，东端及路面高差估算，背面与邻翼分界待核。')
    a=make('T40',(-1046.5,-462.4,0),45);letters(a)
    out['T40']=dict(ref='W05',eye=a.world(0,-23.4,33.1),target=a.world(0,-9.2,34.62),hfov=70,
        change='W03 与 M01 对应西教11号楼，W05/W06 重建弧形银色门厅、门扇、百叶、圆柱、横屏、院名和宽阶。',
        limit='原主体和高区保留，使用原入口方向，朝向、进深、高差与级数估算。铜牌、临时横幅与屏幕文字不补写。')
    plaza(Kit(None,group,m,(-861.1,-225.8,0)))
    bpy.context.view_layer.update()
    return out


