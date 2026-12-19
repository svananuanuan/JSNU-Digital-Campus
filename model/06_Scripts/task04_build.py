"""Blender 5.0.1 · run in background with QS_DEPS pointing at Shapely 2.1 for Blender Python.
The existing local coordinates, level proxies and source records are retained. Inferred form only."""
import bpy,os,json,csv,math,sys,random,tempfile
from math import cos,sin,atan2,pi,hypot,ceil,radians
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from collections import defaultdict,Counter
sys.path.append(os.environ.get('QS_DEPS',str(Path(tempfile.gettempdir())/'QS02_blender'/'packages')))
import shapely as sh
from shapely.geometry import Polygon,Point,box
from shapely import affinity
assert bpy.app.background and bpy.app.version[:3]==(5,0,1)
R=Path(__file__).resolve().parents[1];D=R/'03_Model';B=D/'Buildings';Tmp=Path(tempfile.gettempdir())/'QS04';Tmp.mkdir(exist_ok=True)
groups='Teaching Dormitory Laboratory Administration Dining Public'.split()
for group in groups:(B/group).mkdir(exist_ok=True,parents=True)
db={b['id']:b for b in json.loads((R/'02_Buildings/building_inventory.json').read_text('utf8'))}
pl={b['id']:b for b in csv.DictReader((D/'TASK02_placements.csv').open(encoding='utf-8-sig'))}
bpy.ops.wm.open_mainfile(filepath=str(D/'JSNU_Campus_TASK03.blend'),load_ui=False)
s=bpy.context.scene;bpy.context.preferences.filepaths.save_version=0
orig={o['building_id']:o for o in s.objects if 'building_id' in o}
marks={o['landmark_id'] for o in s.objects if 'landmark_id' in o}
assert set(db)==set(pl)==set(orig) and marks=={'T02','T09','L01','L03','L04','F18','F26'}
ground=BVHTree.FromObject(next(o for o in s.objects if 'sample_count' in o),bpy.context.evaluated_depsgraph_get())
def groupof(k):
    if k[0]=='C':return 'Dining'
    if k[0]=='H' or k=='L07':return 'Dormitory'
    if k in ('T20','T21'):return 'Laboratory'
    if k=='T36' or k[0]=='L' and k!='L06':return 'Public'
    return 'Teaching'
def m(n):return bpy.data.materials['QS3 · '+n]
ivory,stone,granite,slab,white,steel,graph,black,dark,red,brick,sky,teal,back=[m(n) for n in
    '象牙白石材 暖色花岗岩 青灰花岗岩 水磨石 浅色铝板 拉丝钢 金属压顶 磨光黑花岗岩 深色窗框 钟楼陶土红 暗红陶板 淡蓝幕墙 绿色幕墙 窗洞背衬'.split()]
glass=[m('反射玻璃 '+str(j)) for j in range(6)]
def tint(source,name,rgb):
    a=source.copy();a.name='QS4 · '+name
    a.diffuse_color=(*rgb,1)
    for n in a.node_tree.nodes:
        if n.type=='VALTORGB':
            for p,v in zip(n.color_ramp.elements,[.72,1.13]):p.color=(*(i*v for i in rgb),1)
        if n.type=='BSDF_PRINCIPLED':n.inputs['Base Color'].default_value=(*rgb,1)
    return a
chalk=tint(ivory,'灰白抹灰',(.81,.82,.78))
sand=tint(stone,'浅砂岩',(.72,.615,.472))
roof=tint(slab,'深灰屋面',(.156,.163,.169))
lightroof=tint(slab,'浅灰防水层',(.33,.35,.355))
clay=tint(red,'赭色面砖',(.40,.14,.084))
meshblue=tint(slab,'施工围护示意',(.10,.19,.30))
class Kit:
    """One set of indexed meshes per record. Reuse box topology and batch by construction layer."""
    def __init__(self,c,root):
        self.c=c;self.root=root;self.parts=defaultdict(lambda:[[],[],[]]);self.tag='01 台基';self.edge(0,0,0)
    def edge(self,x,y,a):self.x=x;self.y=y;self.co=cos(a);self.si=sin(a)
    def geo(self,v,f,m):
        pts,faces,idx=self.parts[self.tag];j=len(pts)
        pts.extend((self.x+self.co*x-self.si*y,self.y+self.si*x+self.co*y,z) for x,y,z in v)
        faces.extend(tuple(i+j for i in a) for a in f);idx.extend([m]*len(f))
    def block(self,x,y,z,w,d,h,m):
        if min(w,d,h)<=.0001:return
        self.geo([(x+i*w,y+j*d,z+k*h) for k in (-.5,.5) for i,j in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))],
            [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def plate(self,p,lo,hi,mat):
        if p.is_empty:return
        if p.geom_type!='Polygon':
            for g in p.geoms:self.plate(g,lo,hi,mat)
            return
        p=sh.orient_polygons(p);verts=[];faces=[];lookup={}
        for loop in [p.exterior,*p.interiors]:
            ids=[]
            for x,y in list(loop.coords)[:-1]:
                lookup[(x,y)]=len(verts);ids.append(len(verts));verts.extend([(x,y,lo),(x,y,hi)])
            for i,j in zip(ids,ids[1:]+ids[:1]):faces.append((i,j,j+1,i+1))
        for t in sh.constrained_delaunay_triangles(p).geoms:
            a=[lookup[v] for v in list(sh.orient_polygons(t).exterior.coords)[:-1]]
            faces.extend([a[::-1],[i+1 for i in a]])
        self.geo(verts,faces,mat)
    def sash(self,x,z,w,h,mat,frame,n,detail=True):
        # Single pane with a recessed jamb, four connected frame strips and two thin mullions.
        pts=[]
        for y,d in [(0,0),(-.045,.047),(.129,.047)]:
            pts.extend([(x+i*(w/2-d),y,z+j*(h/2-d)) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        self.geo(pts,[(a+i,a+(i+1)%4,a+4+(i+1)%4,a+4+i) for a in (0,4) for i in range(4)],frame)
        self.geo(pts[-4:],[(0,1,2,3)],mat)
        for i in range(1,n):
            xx=x-w/2+w*i/n
            self.geo([(xx+u,.09,z+v*h) for u,v in ((-.028,-.5),(.028,-.5),(.028,.5),(-.028,.5))],[(0,1,2,3)],frame)
        if detail:
            self.block(x,.06,z+.23*h,w,.096,.052,frame)
            self.block(x,-.042,z-h/2-.04,w+.095,.214,.079,slab)
    def end(self):
        for tag,(v,f,mats) in self.parts.items():
            if not f:continue
            me=bpy.data.meshes.new(self.root['building_id']+' | '+tag)
            me.from_pydata(v,[],f);me.update()
            table=dict.fromkeys(mats)
            for i,a in enumerate(table):me.materials.append(a);table[a]=i
            me.polygons.foreach_set('material_index',[table[a] for a in mats])
            o=bpy.data.objects.new(me.name,me);self.c.objects.link(o);o.parent=self.root
        self.parts.clear()
def inset(p,r):return p.buffer(-r,join_style='mitre',mitre_limit=1.85)
def frame(p):
    # Axes of the old envelope. X runs along the longest side.
    pts=list(p.minimum_rotated_rectangle.exterior.coords)
    u,v=max(zip(pts,pts[1:]),key=lambda e:math.dist(*e))
    t=atan2(v[1]-u[1],v[0]-u[0]);t=(t+pi/2)%pi-pi/2
    if abs(t)>1.25:t=t-pi if t>0 else t+pi
    g=affinity.rotate(p,-t,(0,0),use_radians=True)
    x,y,r,z=g.bounds
    def patch(l,a,h,b):
        return affinity.rotate(box(x+(r-x)*l,y+(z-y)*a,x+(r-x)*h,y+(z-y)*b),t,(0,0),use_radians=True)
    return patch,t
def shape(k,p):
    rect,t=frame(p);q=p
    if k in ('H06','H07','H08','H09'):
        q=p.difference(rect(.64,-.1,1.1,.20)).difference(rect(-.1,.80,.64,1.1))
    if k=='T42':
        # M06 daylight slot within the north/east wing. Local coordinates derived from the roof crop.
        q=p.difference(Polygon([(-6,10),(28,12),(50,14),(59,7),(31,4),(-6,2)]))
    if k=='T22':q=p.difference(rect(.25,.245,.80,.60))
    if k=='T08':
        for a in (.18,.435,.69):q=q.difference(rect(a,.38,a+.105,.65))
    if k=='L06':
        # D is a site reservation, not a surveyed roof. Envelope setback + roof recess after C5.
        q=affinity.scale(p,.7,.70,origin=(0,0))
        x,y,a,b=q.bounds
        q=q.difference(box(x-1,y+.39*(b-y),x+.35*(a-x),y+.67*(b-y)))
    return sh.orient_polygons(inset(q,.86))
def skylight(b,q,patch,span,top,mat):
    a=patch(*span).intersection(inset(q,1.08))
    if a.area<3:return
    b.plate(a,top,top+.27,graph);b.plate(inset(a,.15),top+.27,top+.34,mat)
    x,y,w,h=span
    for j in range(1,9):
        v=x+(w-x)*j/9
        b.plate(a.intersection(patch(v-.0008,y,v+.0008,h)),top+.34,top+.405,steel)
def roofwork(k,b,q,p,height,theme):
    b.edge(0,0,0);b.tag='04 屋面及女儿墙'
    deck=roof if k.startswith('T') or k in ['H34A','H34B','H34C','C03','C07'] else lightroof
    b.plate(inset(q,-.28),height-.15,height+.105,slab)
    b.plate(inset(q,.09),height+.105,height+.167,deck)
    rim=inset(q,-.13).difference(inset(q,.098))
    b.plate(rim,height+.105,height+.696,theme)
    b.plate(inset(q,-.183).difference(inset(q,.155)),height+.696,height+.78,slab)
    patch,t=frame(p)
    h=height+.167
    if k=='T07':
        for j,r in [(.067,.272),(.374,.629),(.681,.903)]:
            skylight(b,q,patch,(j,.38,r,.635),h,white)
            for v in [.46,.55]:b.plate(patch(j,v,r,v+.0015),h+.335,h+.407,steel)
        for j in (.11,.16,.21,.29,.365,.491,.71,.83,.88):
            b.plate(patch(j,.84,j+.015,.881),h,h+.32,granite)
            b.plate(patch(j+.002,.845,j+.013,.878),h+.32,h+.444,steel)
        # Roof edge stair head suggested by W9. All parts stay below the prior cap height.
        b.plate(patch(.562,.03,.633,.322),h,h+.42,chalk)
        b.plate(patch(.57,.04,.625,.308),h+.42,h+.45,roof)
    if k in ['T21','T41','C07','T22','C01','C02','T20']:
        ext={'T21':(.19,.378,.81,.616),'T41':(.27,.32,.46,.66),'C07':(.15,.32,.525,.69),'T22':(.135,.74,.79,.89),'C01':(.09,.31,.53,.76),'C02':(.1,.51,.94,.87),'T20':(.40,.20,.935,.78)}
        skylight(b,q,patch,ext[k],h,sky if k in ['T21','T22','C02'] else white)
    if k=='T08':
        for j in [.175,.425,.68]:
            a=patch(j,.28,j+.128,.73).difference(patch(j+.009,.302,j+.119,.703))
            b.plate(a.intersection(inset(q,.28)),h,h+.28,granite)
    if k.startswith('H34'):
        for a in (.12,.33,.62,.814):skylight(b,q,patch,(a,.147,a+.113,.35),h,white)
    if k=='T21':
        for side in (.15,.783):
            for i in range(11):
                u=.13+.064*i
                a=patch(u,side,u+.032,side+.059).intersection(inset(q,1))
                b.plate(a,h,h+.27,granite)
                b.plate(inset(a,.115),h+.27,h+.407,white)
                b.plate(inset(a,.46),h+.407,h+.428,graph)
    if k in ('T04','T05','T06','T01'):
        for u in (.16,.34,.51,.67,.81):
            b.plate(patch(u,.73,u+.015,.787).intersection(inset(q,.39)),h,h+.37,slab)
    if k in ('C03','C07','T41','T42','H34A','H34B','H34C'):
        for u in (.22,.43,.67,.775):
            b.plate(patch(u,.687,u+.07,.692).intersection(inset(q,.42)),h,h+.075,slab)
    # Waterproofing joints, inside the original polygon.
    for i in range(1,10):
        a=patch(i*.1-.00067,.03,i*.1+.00067,.97).intersection(inset(q,.48))
        b.plate(a,h,h+.018,slab)


def build(k,o,c):
    px,py,pz=o.location
    p=Polygon([(x-px,y-py) for x,y in json.loads(o['mass_envelope'])])
    q=shape(k,p)
    assert q.is_valid and q.geom_type=='Polygon' and q.area>0 and p.buffer(.01).contains(q)
    b=Kit(c,o);Z=b.block;rand=random.Random(4103+sum((i+1)*ord(a) for i,a in enumerate(k)))
    bot=min(v.co.z for v in o.data.vertices)
    level=o['levels_proxy'];full=o['height_m_est'];step=(full-.78)/level
    if k in ('T04','T05'):level=4  # four window bands on W9, tentative
    top=level*step
    o['TASK04_levels_est']=level;o['TASK04_top_est']=round(top+.78,4)
    dorm=groupof(k)=='Dormitory';food=k.startswith('C');lab=groupof(k)=='Laboratory'
    art=k in ['T22','T23','T24'];river=k in ['T07','T08'];west=k in ['T31','T37','T38','T39','T40','T41','T42']
    band=k in ['T04','T05','T06'];pier=k in ['T01','T19','T20','T21','T33','T34','T35']
    idx=int(k[1:3]);south=dorm and 14<=idx<=36
    body=chalk if dorm or river or art or k in ('T36','T17') else ivory if west or food or lab else sand
    if k in ('H35','H36') or k.startswith('H34'):body=ivory
    trim=clay if band or pier else granite if food or river else sand if west or south else slab
    jamb=white if river or art or band or k=='T36' else dark
    b.plate(inset(q,-.22),bot,.018,granite)
    for i in range(1,ceil(-bot/.82)):
        v=-i*.82
        if v>bot:b.plate(inset(q,-.24).difference(q),v,v+.046,slab)
    b.plate(inset(q,-.25),.018,.117,slab)
    if k=='L06':
        b.tag='02 封顶阶段 · 临时围护'
        b.plate(q,.117,top,meshblue)
        for j in range(1,level):
            b.plate(inset(q,-.102).difference(q),j*step-.072,j*step+.072,graph)
        for a,d in zip(q.exterior.coords,list(q.exterior.coords)[1:]):
            w=math.dist(a,d);b.edge(*a,atan2(d[1]-a[1],d[0]-a[0]))
            for i in range(ceil(w/2.3)):Z((i+.5)*w/ceil(w/2.3),-.03,top/2,.061,.12,top,graph)
        roofwork(k,b,q,p,top,meshblue);b.end()
        return q,0,0,None
    edges=[]
    for n,loop in enumerate([q.exterior,*list(q.interiors)]):
        for a,d in zip(loop.coords,list(loop.coords)[1:]):
            w=math.dist(a,d);t=atan2(d[1]-a[1],d[0]-a[0])
            edges.append((w,t,a,d,n))
    # Choose the long street elevation. Locations of individual doors are provisional.
    def score(edge):
        w,t,a,d,n=edge
        if n:return -1
        return w*(1+.29*cos(t)+.11*sin(t))*(1.45 if k=='T08' and sin(t)<-.8 else 1.)
    front=max(edges,key=score)
    win=0;entries=0;entryXY=None
    b.tag='02 楼层及外墙'
    for f in range(1,level):
        b.plate(inset(q,.19),step*f-.11,step*f+.08,slab)
        if river or food or band or k=='T42' or art or south:
            b.plate(inset(q,-(.33 if river or art else .19)).difference(inset(q,.08)),step*f-.139,step*f+.051,white if not band else ivory)
    for w,t,a,d,hole in edges:
        b.edge(*a,t);b.tag='02 楼层及外墙'
        isfront=front==(w,t,a,d,hole)
        end=(dorm and w<max(26,front[0]*.54)) or w<10
        pitch=3.55 if dorm else 4.86 if river else 5.65 if food else 4.38 if art else 4.06 if lab else 4.34
        bays=max(1,round((w-.84)/pitch))
        if end and dorm:bays=1 if w<23 else 2
        pad=min(.61,w*.12)
        if (band or k=='T01') and end:
            for side in [-1,1]:
                Z(w*.5+side*(w+1.4)*.25,.19,top*.5,(w-1.4)/2,.38,top,clay)
            for j in range(level):
                below=step*.51-.89
                Z(w*.5,.19,step*j+below/2,1.4,.38,below,clay)
                Z(w*.5,.19,step*(j+1)-(.49*step-.89)/2,1.4,.38,.49*step-.89,clay)
                b.sash(w*.5,step*(j+.51),1.4,1.78,glass[1],white,2)
                win+=1
            continue
        if w<3.3:
            Z(w/2,.17,top/2,w,.34,top,body);continue
        size=(w-2*pad)/bays
        # Protect sharp corners and return jambs.
        for x in (pad*.5,w-pad*.5):Z(x,.17,top/2,pad,.34,top,trim if pier else body)
        if isfront:door=max(0,min(bays-1,int(bays*(.605 if k=='T07' else .50))))
        else:door=-1
        for i in range(bays):
            x=pad+(i+.5)*size
            ratio=.57 if dorm else .84 if food or river or band else .72 if art else .685
            width=min(size*ratio,1.26 if dorm and end else 5.7)
            holding=body
            if band:holding=clay
            if k=='T07' and isfront and i==door:holding=chalk
            if pier and i%5==0:holding=red
            isdoor=i==door
            if isdoor:width=min(size-.22,4.72)
            for direction in [-1,1]:
                Z(x+direction*(size+width)*.25,.17,top/2,(size-width)/2,.34,top,body if band else holding)
            if k=='T07' and isfront and abs(i-door)<=1:
                Z(x-size/2,-.169,top*.5,.326,.544,top,chalk)
            if pier or food or (isfront and west) or (isfront and k.startswith('H34')):
                Z(x-size/2,-.095,top/2,.255,.303,top,clay if pier else sand if food else ivory)
            if isdoor:
                b.tag='03 入口与台阶'
                h=min(step-.31,3.74)
                b.sash(x,h*.5+.06,width,h-.12,glass[0],steel,4,False)
                Z(x,.178,(h+step)/2,width,.34,step-h,stone if not river else body)
                # Open up glazing above the entry by replacing the upper backing with normal strips.
                for dz in [-1,1]:Z(x+.116*dz,-.12,1.27,.045,.065,.87,steel)
                Z(x,-.344,h+.057,min(size+1.65,w-.36),1.025,.18,graph)
                Z(x,-.838,h+.124,min(size+1.61,w-.41),.067,.185,white)
                for dx in [-1,1]:
                    Z(x+dx*(width*.5+.045),-.469,h/2,.125,.137,h,steel)
                # All sill and apron projections remain within the inherited envelope.
                entryXY=(px+a[0]+x*cos(t)+.78*sin(t),py+a[1]+x*sin(t)-.78*cos(t))
                z=ground.ray_cast((*entryXY,220),(0,0,-1))[0].z-pz
                nst=min(5,max(1,ceil((.12-z)/.165)))
                for j in range(nst):
                    hi=.124-j*(.124-z)/nst
                    Z(x,-.79*(j+.5)/nst,(bot+hi)/2,min(size+.13,w-.29),.79/nst,hi-bot,slab)
                entries+=1
                b.tag='02 楼层及外墙'
                for j in range(1,level):
                    z=step*(j+.5)
                    b.tag='05 门窗及遮阳'
                    ww=min(width*.83,2.6)
                    for side in [-1,1]:
                        Z(x+side*(ww+width)*.25,.17,z,(width-ww)/2,.34,step,body)
                        Z(x,.17,z+side*.41875*step,ww,.34,step*.1625,body)
                    b.sash(x,z,ww,step*.675,glass[2],jamb,3)
                    b.tag='02 楼层及外墙'
                continue
            for j in range(level):
                z=j*step;wh=step*(.51 if dorm else .68 if food or j==0 and art else .54 if band else .568)
                low=(step-wh)*.60
                b.tag='02 楼层及外墙'
                Z(x,.17,z+.5*low,width,.34,low,holding)
                Z(x,.17,z+(low+wh+step)/2,width,.34,step-low-wh,holding)
                if band or (k=='T01' and not end):
                    Z(x,-.067,z+low+wh+.015,size,.242,.131,white)
                    Z(x,-.037,z+low-.028,size,.201,.134,ivory)
                b.tag='05 门窗及遮阳'
                gl=rand.choice([glass[0],glass[1],glass[3],glass[4],glass[5]]) if not food else rand.choice([sky,glass[0],glass[2]])
                b.sash(x,z+low+wh/2,width,wh,gl,jamb,2 if dorm else 4 if width>3 else 3);win+=1
                if (art or river or lab or food) and not hole:
                    Z(x,-.222,z+low+wh+.145,width+.23,.55,.112,white if not lab else steel)
                    if art or (k=='T08' and isfront):
                        for l in range(2):Z(x,-.433,z+low+wh-.044-l*.14,width+.22,.104,.065,steel)
                if dorm and not end:
                    if south or idx in range(6,14) or k.startswith('H34'):
                        Z(x,-.25,z+low-.17,width+.19,.54,.155,ivory)
                        Z(x,-.482,z+low+.097,width+.19,.08,.39,body if not south else ivory)
                        for side in [-1,1]:Z(x+side*(width+.12)*.5,-.254,z+low+.096,.073,.493,.402,body)
                        Z(x,-.49,z+low+.428,width+.2,.076,.048,graph)
                        for dx in [-1,0,1]:Z(x+dx*width*.5,-.49,z+low+.35,.033,.043,.172,graph)
                    else:
                        Z(x,-.194,z+low+wh+.061,width+.21,.403,.109,white)
                    if i%2==0 and idx<14:
                        Z(x+width*.5+.27,-.184,z+low*.74,.485,.395,.45,slab)
                        Z(x+width*.5+.27,-.388,z+low*.74,.343,.021,.32,graph)
            if (river or lab) and not hole and i%3==0:
                Z(x+width/2+.196,-.113,top*.5,.092,.133,top,steel)
            if dorm and not end and i%4==1:Z(x-size*.5,-.069,top*.5,.098,.149,top,slab)
            if dorm and end and bays==1:
                for sign in [-1,1]:Z(x+sign*1.02,-.088,top*.5,.164,.238,top,body)
            b.tag='02 楼层及外墙'
        if isfront and (food or art or river or k in ['T17','T42','T36']):
            xx=pad+(door+.5)*size
            for sign in [-1,1]:Z(xx+sign*size*.535,-.182,top*.5,.39,.56,top,ivory if not river else white)
            Z(xx,-.14,top-.11,size*1.18,.649,.32,white)
        b.tag='02 楼层及外墙'
    roofwork(k,b,q,p,top,body)
    b.end();return q,win+level-1,entries,entryXY


def collection(n,p):
    c=bpy.data.collections.new(n);p.children.link(c);return c
def writecsv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def evidence(k):
    if k in ('T07','T08'):return 'M01 M02 W9 P00 P21'
    if k in ('T01','T04','T05','T06'):return 'M05 M03 W9 W1'
    if k in ('T12','T14','T13'):return 'M05 W9'
    if k in ('T22','T23','T24'):return 'M05 '+('P19' if k=='T22' else 'P39 P41')
    if k=='L06':return 'A14 C0 C1 C5 W10'
    if k in ('T34','T35','T33','L07'):return 'M05 M03'
    if k.startswith('H'):
        i=int(k[1:3])
        if i==0:return 'M05 W9'
        if 1<=i<=9:return 'M05 W9 P14 W10'+(' AED1' if i==8 else '')
        if i<=13:return 'M05 M03 C0 C1 W10'
        return 'M05 M01 M02'
    if k=='C06':return 'M05 M01 W10'
    if k[0]=='C':return 'M01 M02 M05'+(' W9' if k in ['C02','C03'] else '')
    return ' '.join(t for t in db[k]['sources'].split() if t!='M06')
def review(k):
    targeted={
    'C06':'M05 将六食堂标于五食堂北侧，南门区域考点图明确五食堂。候选屋顶与六食堂归属待核。',
    'H00':'导览图位置在三食堂附近，西侧另见多处相近屋顶，0 号唯一对应待核。',
    'H32':'M05 七组团，东南侧长折线屋顶可能为多段，中心越出示意分区。',
    'L07':'M05 国际公寓靠近西部教学区北部，候选中心越出工作分区，与学宿33关系不明。',
    'T01':'W9 钟楼西南浅色平顶小翼，图示为教1方向，是否与相邻附楼连通待核。',
    'T04':'W9 钟楼后南侧红白条带楼，M05 为教4，缺外墙号牌。',
    'T05':'W9 红白条带北栋，M03 图3 教5标注在教6以南，与M05次序相符。',
    'T06':'M03 图3 与M05支持教5北侧有教6。树冠遮挡，轮廓及单体绑定待核。',
    'T12':'M05 东北角教14以南的长翼，与相邻建筑是否合楼待核。',
    'T14':'M05 教12北侧西部候选短翼，东侧另有屋面，缺单体号牌。',
    'T34':'M05 教33西侧组团，M03 显示科文旧标注，现楼号待核。',
    'T35':'M05 教33以南、校医院以北，未将相邻服务设施合并计入。',
    'L06':'C0/C1 支持工地在宿舍列西侧，C5 显示封顶及凹形屋顶。按工地区内缩估算，施工围护示意。',
    'T07':'M01 与 M02 同列教7、8，W9 南翼三段浅色屋顶。交接处继续分栋。',
    'T08':'W9 河岸长翼三处屋面开口按天井估算。教7与静远楼分别保留。',
    'T22':'M06 有中部开口。P19 用于院区立面参考，照片与楼号对应待核。',
    'T23':'音乐学院区域，未把琴楼或音乐厅另置于此。','T24':'音乐学院区域，未将马可音乐厅或琴楼强行绑定教24。',
    'T36':'教36与校医院按同一编号管理。','T42':'M01与M02折翼按单编号，未擅分独栋。',
    'C07':'长屋面局部浅色条带，牛山图书馆与校史馆是否附设未定。'}
    if k in targeted:return targeted[k]
    if k in ('T37','T38','T39'):return '按 M01、M02 色块维持 37—39 三个原分段，结构缝和连廊待核。'
    if k[0]=='H':
        i=int(k[1:3])
        if 10<=i<=13:return '北起第%d栋。M05 读作 %d，M03 第2页图3读作 %d。C1 未见号牌，维持旧绑定。'%(i-9,i,23-i)
        if i in (14,15,16):return 'M05 一组团西16、东侧南14北15。卫星支持三翼分布，号牌未见。'
        if i in (35,36):return 'M05 九组团南35北36，卫星可见两块屋面。35原中心在示意分区外。'
        if i in (43,45,46,47):return 'M05 十三至十四组团东列43/45、西列46/47，M06 支持两列。缺入口号牌。'
        if 17<=i<=31:return 'M05 '+str(i)+' 属组团示意，不能由楼号列表推出栋序。保留原始候选组 '+pl[k]['ambiguous_group']+'。'
        if 6<=i<=9:return 'M06 东部错台与 W10 河西宿舍形态对照，凹进量估算。'
        if 1<=i<=5:return 'P14、W9 可见河西列浅色立面及端墙窄窗。'
    return db[k]['note'] if db[k]['note']!='UNKNOWN' else '原中心与 M06 屋顶区域复核，立面无逐栋标定。'
ledger={}
for k in sorted(set(db)-marks):
    old=orig[k];mode=pl[k]['placement'][0];grp=groupof(k)
    parent=next(a for a in old.users_collection if a.name[0] in '67')
    c=collection(k+' | '+db[k]['name']+' · '+grp,parent)
    c.objects.link(old);parent.objects.unlink(old)
    c['building_id']=k;c['zone']=old['zone'];c['TASK04_type']=grp
    if mode=='U':
        old['TASK04_state']='未定位 · 仅审阅白模';continue
    q,windows,entries,door=build(k,old,c)
    # Keep the source object, its world transform, custom properties and original database key.
    # Replace the mesh reference with the new footing, leaving no overlaid proxy.
    base=next(a for a in c.objects if a.name.startswith(k+' | 01'))
    if mode=='D':
        old.data.use_fake_user=True;old['TASK04_original_mesh']=old.data.name
    old.data=base.data;bpy.data.objects.remove(base,do_unlink=True)
    old['TASK04_state']='封顶阶段示意' if mode=='D' else '候选屋顶，编号待核' if mode=='C' else '原坐标，外观估算'
    old['TASK04_LOD']='LOD1' if mode=='D' else 'LOD2'
    old['TASK04_estimate']='外墙内退、层高、层数、窗格、入口、屋面、色彩均为示意。真实尺寸 UNKNOWN。'
    old['TASK04_windows']=windows;old['TASK04_entries']=entries
    old['TASK04_geometry']=sh.to_wkt(q,rounding_precision=5)
    old['TASK04_refs']='M06 '+evidence(k)
    old['TASK04_review']=review(k)
    old['TASK04_group']=grp
    if door:old['TASK04_door_xy_est']=door
    ledger[k]=[grp,c.name]
    if '--assets' in sys.argv:
        bpy.data.libraries.write(str(Tmp/(k+'.blend')),{c},fake_user=True,compress=True)
    print('BUILT',k,len(c.objects),windows,flush=True)
assert len(ledger)==85
(Tmp/'index.json').write_text(json.dumps(ledger,ensure_ascii=False),'utf8')
def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,copy=True)
def light(sc,rot=-2.36):
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1
    sc.render.engine='CYCLES';sc.render.resolution_x=1920;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.film_transparent=False
    sc.cycles.samples=24;sc.cycles.max_bounces=5;sc.cycles.use_denoising=True;sc.cycles.sample_clamp_indirect=4
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0
    sc.world=bpy.data.worlds.new('QS04 | 晴空');sc.world.use_nodes=True
    nt=sc.world.node_tree;bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
    sk=nt.nodes.new('ShaderNodeTexSky');sk.sky_type='MULTIPLE_SCATTERING';sk.sun_disc=False
    sk.sun_elevation=.77;sk.sun_rotation=rot
    bg.inputs['Strength'].default_value=.055;nt.links.new(sk.outputs[0],bg.inputs[0])
    sun=next((o for o in sc.objects if o.type=='LIGHT'),None)
    if not sun:
        sun=bpy.data.objects.new('QS04 · 日光',bpy.data.lights.new('QS04','SUN'));sc.collection.objects.link(sun)
    sun.data.energy=4.67;sun.data.angle=.093;sun.data.color=(1,.866,.713)
    sun.rotation_euler=Vector((-cos(rot),-sin(rot),-1.17)).to_track_quat('-Z','Y').to_euler()
def viewport(loc,dist,rot):
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active;sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO';sp.clip_end=8500;sp.clip_start=.12
            sp.region_3d.view_perspective='PERSP';sp.region_3d.view_location=loc;sp.region_3d.view_distance=dist
            sp.region_3d.view_rotation=Vector(rot).to_track_quat('-Z','Y')
def cam(sc,c,title,eye,look,lens,ortho=0):
    data=bpy.data.cameras.new(title);o=bpy.data.objects.new(title,data);c.objects.link(o)
    o.location=eye;o.rotation_euler=(Vector(look)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    data.lens=lens;data.clip_end=8500;data.clip_start=.5
    if ortho:data.type='ORTHO';data.ortho_scale=ortho
    return o
light(s)
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
# New perspectives on the actual georeferenced campus. TASK03 presentation scenes remain separate.
shots=[
 ('01_教学楼区域',(-166,-249,136),(-219,9,21),41,0),
 ('02_学生宿舍区域',(-417,-100,91),(-501,61,11),45,0),
 ('03_食堂及生活区',(-249,75,104),(-410,222,11),42,0),
 ('04_实验楼及行政区',(111,-343,181),(-95,-87,12),43,0),
 ('05_西部教学区',(-1108,-798,199),(-1323,-556,25),39,0),
 ('06_校园建筑群整体',(-207,-2090,1515),(-686,-213,0),47,2040)]
c=collection('TASK04 | 6 个实景机位',bpy.data.collections['10_CAMERAS'])
s.frame_start=1;s.frame_end=51
for i,(label,eye,focus,lens,w) in enumerate(shots):
    o=cam(s,c,label,eye,focus,lens,w)
    s.timeline_markers.new(label,frame=1+10*i).camera=o
s['edition']='TASK04';s.name='00 | QS · TASK04 校园';s['note']='清单100条 · 原位49 候选40 预留1 审阅10；尺寸与窗格估算'
s.frame_set(1);s.camera=next(o for o in c.objects if o.name.startswith('01_'))
viewport((-214,24,8),356,(-.42,.81,-.71));s.render.filepath='//../08_Renders/TASK04/'
save(D/'JSNU_Campus_TASK04.blend')
s.frame_set(51);s.camera=next(o for o in c.objects if o.name.startswith('06_'))
s['edition']='Master · TASK04';s.name='00 | 泉山 · MASTER 04';s.render.filepath='//../../08_Renders/TASK04/'
viewport((-670,-202,0),1715,(-.33,1,-1.1))
save(B/'JSNU_Campus_Master.blend')
if '--assets' in sys.argv:
    for k,(grp,cname) in ledger.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene;sc.name='QS04 · '+k
        with bpy.data.libraries.load(str(Tmp/(k+'.blend')),link=False) as (src,dst):dst.collections=[cname]
        cc=dst.collections[0];sc.collection.children.link(cc)
        root=next(o for o in cc.objects if 'building_id' in o)
        light(sc);r=max(root.dimensions[0],root.dimensions[1],36)
        loc=root.location+Vector((0,0,root['height_m_est']*.44))
        viewport(loc,1.68*r,(-.53,1,-.68))
        sc.camera=cam(sc,sc.collection,k+' · 轴测',loc+Vector((r,-1.6*r,1.13*r)),loc,42,1.89*r)
        save(B/grp/(k+'.blend'))
    print('ALL ASSETS SAVED',flush=True)

