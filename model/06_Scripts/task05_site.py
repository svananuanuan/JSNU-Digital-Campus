"""Read-only site measurements for building and audit. Blender 5.0.1 / Shapely 2.1."""
import bpy,os,sys,tempfile,math,json,random,csv,hashlib
from pathlib import Path
from math import sin,cos,atan2,sqrt,pi,hypot,radians,ceil
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
from collections import Counter,defaultdict
import numpy as np
sys.path.append(os.environ.get('QS_DEPS',str(Path(tempfile.gettempdir())/'QS02_blender'/'packages')))
import shapely as sh
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import unary_union
R=Path(__file__).resolve().parents[1];D=R/'03_Model';L=D/'Landscape';tmp=Path(tempfile.gettempdir())/'QS05';tmp.mkdir(exist_ok=True)
base=D/'JSNU_Campus_TASK04.blend';dest=D/'JSNU_Campus_TASK05.blend';master=L/'JSNU_Campus_Master.blend'
plan=json.loads((R/'01_Site/site_plan.json').read_text('utf8'))
F={int(a['id'][1:]):a for a in plan['features']}
def xy(i):return F[i]['xy_m_est']
zones={i:Polygon(xy(i)).buffer(0) for i in [*range(1,9),36]}
territory=unary_union(list(zones.values()))
river=LineString(xy(17));lake=river.buffer(18,quad_segs=12)
def zone(x,y):
    p=Point(x,y)
    for i,a in zones.items():
        if a.contains(p):return i
    return min(zones,key=lambda i:zones[i].distance(p))
def bv(o):return BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
def hit(b,x,y):
    p=b.ray_cast((x,y,250),(0,0,-1))[0]
    return p.z if p is not None else None
def outline(o):
    # Recover each draped road's edges from the saved triangle sheet. Cull empty inner loops.
    me=o.data
    ij=np.empty(2*len(me.edges),dtype='i');me.edges.foreach_get('vertices',ij)
    ix=np.empty(len(me.loops),dtype='i');me.loops.foreach_get('edge_index',ix)
    pts=np.empty(len(me.vertices)*3,dtype='f');me.vertices.foreach_get('co',pts)
    segments=pts.reshape(-1,3)[ij.reshape(-1,2)[np.bincount(ix,minlength=len(me.edges))==1],:2]
    polys=sh.get_parts(sh.polygonize(sh.linestrings(segments)))
    b=bv(o);areas=[p for p in polys if p.area>.002 and hit(b,*p.representative_point().coords[0])!=None]
    return unary_union(areas).buffer(0)
def footprint(o):
    pts=[]
    for a in [o,*o.children]:
        if a.type!='MESH':continue
        v=np.empty(3*len(a.data.vertices),dtype='f');a.data.vertices.foreach_get('co',v)
        m=np.array(a.matrix_world);pts.append(v.reshape(-1,3)@m[:2,:3].T+m[:2,3])
    return sh.convex_hull(sh.multipoints(np.unique(np.concatenate(pts,axis=0).round(3),axis=0)))
def load(f):
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False)
    return bpy.context.scene
class Site:
    def __init__(self,s):
        self.s=s;self.tm=next(o for o in s.objects if 'sample_count' in o)
        self.surface=bv(self.tm);self.water=next(o for o in s.objects if o.name.startswith('F17 |'))
        self.wz=self.tm['water_level_local_est']
        self.bridges=[next(o for o in s.objects if o.get('feature')=='F'+str(i) and o.type=='MESH') for i in (23,24)]
        self.roads=[o for o in s.objects if o.get('role')=='road']+self.bridges
        self.paving=unary_union([outline(o) for o in self.roads])
        self.lines={int(o['road_id']):(LineString([v.co[:2] for v in o.data.splines[0].points]),o['width_est_m']) for o in s.objects if 'road_id' in o}
        self.roadsafe=unary_union([self.paving]+[a.buffer(w/2,quad_segs=3) for a,w in self.lines.values()])
        self.roots={o.get('building_id') or o.get('landmark_id'):o for o in s.objects if (o.get('building_id') or o.get('landmark_id')) and o.visible_get()}
        assert len(self.roots)==92 and len(self.lines)==36 and self.paving.area>64000
        self.hulls={k:footprint(o) for k,o in self.roots.items()}
        self.blocks=unary_union(list(self.hulls.values()))
        self.open=unary_union([Polygon(xy(i)).buffer(0) for i in range(31,36)]+[Point(xy(i)[0]).buffer(r) for i,r in [(22,32),(25,24)]]+[outline(o) for o in s.objects if o.type=='MESH' and '停车区候选' in o.name])
        print('SITE',len(self.roots),round(self.paving.area),self.wz,flush=True)
    def z(self,x,y):return hit(self.surface,x,y)
def unpack(v):return tuple(round(x,4) for x in v)
def signature(o):
    h=hashlib.sha256(repr(tuple(tuple(r) for r in o.matrix_world)).encode())
    if o.type=='MESH':
        for d,field,t,n in [(o.data.vertices,'co','f',3),(o.data.loops,'vertex_index','i',1),(o.data.polygons,'loop_total','i',1)]:
            a=np.empty(n*len(d),dtype=t);d.foreach_get(field,a);h.update(a.tobytes())
    if o.type=='CURVE':h.update(repr([[tuple(p.co) for p in r.points] for r in o.data.splines]).encode())
    return h.hexdigest()

