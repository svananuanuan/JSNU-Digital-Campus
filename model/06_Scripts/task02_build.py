"""TASK02. Blender 5.0.1 -b -t 8 --factory-startup --python-exit-code 1 -P task02_build.py
Shapely 2.1.x for Blender Python only, set QS_DEPS to its parent. No add-on needed to open files.
Run in a fresh background process. No writes to TASK01.
"""
from pathlib import Path
import os,sys,math,json,csv,time,hashlib,random
from math import sin,cos,pi,atan2,hypot
import bpy,numpy as np
from mathutils import Vector,Quaternion
if os.environ.get('QS_DEPS'):sys.path.insert(0,os.environ['QS_DEPS'])
import shapely as sh
from shapely.geometry import Point,Polygon,LineString,box
from shapely.affinity import rotate,translate,scale
from shapely.ops import unary_union
assert bpy.app.background and bpy.app.version[0]==5
base=Path(__file__).resolve().parents[1]
dst=base/'03_Model';dst.mkdir(exist_ok=True)
u='UNKNOWN'
def js(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def read(f):return json.loads((base/f).read_text(encoding='utf-8-sig'))
def csvrows(f):
    with (base/f).open(encoding='utf-8-sig',newline='') as inp:return list(csv.DictReader(inp))
inp=['TASK01_Report.md','02_Buildings/building_inventory.json','02_Buildings/building_inventory.csv','01_Site/site_plan.json','01_Site/terrain.csv','01_Site/zones.md','01_Site/site_analysis.md','01_Site/validation.json','00_Reference/maps/M06_World_Imagery.jpg']
sha={p:hashlib.sha256((base/p).read_bytes()).hexdigest() for p in inp}
db=read(inp[1]);sheet=csvrows(inp[2]);plan=read(inp[3]);frame=plan['frame'];summary=read(inp[7])['summary']
assert sheet==[{k:js(v) if isinstance(v,list) else str(v) for k,v in b.items()} for b in db]
assert len(db)==summary['records']==100 and [b['center_xy_m_est'] for b in db]==[b['center_xy_m_est'] for b in plan['buildings']]
F={int(s['id'][1:]):s for s in plan['features']}
def pts(n):return F[n]['xy_m_est']
sx,sy=frame['ground_m_per_pixel_est']
def xy(a,b):return ((a+600-frame['origin_uv'][0])*sx,(frame['origin_uv'][1]-(b-700))*sy)
def trace(data):return [xy(*map(float,p.split(','))) for p in data.split()]
def polygon(s):return Polygon(trace(s))
def ellipse(p,a,b,angle=0):return rotate(scale(Point(p).buffer(1,quad_segs=24),a,b),angle)
def rect(p,w,d,deg=0):return translate(rotate(box(-w/2,-d/2,w/2,d/2),deg),*p)
def polys(g):
    if g.is_empty:return []
    if g.geom_type=='Polygon':return [sh.orient_polygons(g)]
    return [p for a in getattr(g,'geoms',[]) for p in polys(a)]
def ring(p):return [list(v) for v in p.exterior.coords[:-1]]
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
# Manual roof readings on M06, in the original TASK01 grid (+600, -700 for original JPG).
# A group slot is a visual proxy, not a resolution of conflicting room numbers.
extra={
'T01':'2133,1547 2166,1549 2168,1572 2133,1571',
'T04':'2107,1501 2173,1501 2172,1521 2107,1521',
'T05':'2107,1455 2173,1455 2173,1474 2107,1474',
'T06':'2110,1407 2160,1407 2161,1421 2110,1421',
'T12':'2217,1145 2273,1154 2271,1165 2310,1170 2312,1159 2373,1175 2364,1201 2213,1170',
'T14':'2269,1101 2295,1106 2285,1153 2261,1149',
'T34':'1256,1698 1308,1697 1308,1722 1256,1720',
'T35':'1310,1733 1362,1734 1361,1768 1310,1766',
'L07':'1300,1595 1363,1598 1361,1625 1301,1625',
'H00':'1662,1209 1720,1210 1717,1249 1661,1247',
'C06':'1568,1959 1611,1971 1601,2014 1563,2004',
'H10':'1552,1351 1612,1352 1607,1390 1551,1388',
'H11':'1552,1405 1612,1405 1606,1439 1550,1438',
'H12':'1552,1456 1611,1455 1606,1488 1551,1488',
'H13':'1551,1507 1611,1507 1607,1539 1550,1537',
'H14':'1194,2002 1275,1972 1283,1999 1200,2030',
'H15':'1181,1959 1279,1928 1286,1959 1191,1985',
'H16':'1084,2013 1178,1963 1189,1989 1098,2038',
'H17':'1326,1916 1340,1919 1328,1976 1313,1972',
'H18':'1345,1919 1431,1939 1424,1961 1341,1943',
'H19':'1334,1950 1394,1964 1387,1993 1329,1979',
'H20':'1445,1940 1539,1961 1533,1981 1440,1961',
'H21':'1461,1969 1523,1983 1518,2000 1457,1986',
'H22':'1460,1988 1521,2003 1517,2025 1455,2011',
'H23':'1309,2009 1383,2025 1378,2048 1303,2032',
'H24':'1322,2043 1398,2062 1394,2077 1317,2058',
'H25':'1296,2058 1390,2080 1385,2099 1292,2077',
'H26':'1453,2034 1524,2051 1518,2075 1447,2058',
'H27':'1432,2070 1524,2092 1518,2111 1426,2089',
'H28':'1425,2093 1518,2115 1513,2130 1421,2108',
'H29':'1431,2263 1528,2279 1521,2301 1428,2287',
'H30':'1424,2294 1521,2310 1517,2330 1421,2315',
'H31':'1418,2319 1516,2335 1511,2353 1414,2337',
'H32':'1482,2218 1527,2200 1598,2159 1633,2155 1629,2193 1513,2251 1480,2248',
'H35':'1318,2247 1381,2265 1370,2304 1305,2290',
'H36':'1319,2190 1390,2208 1380,2243 1304,2226',
'H43':'607,2351 683,2344 680,2371 609,2378',
'H45':'611,2401 664,2395 661,2426 610,2431',
'H46':'517,2358 590,2352 593,2384 519,2389',
'H47':'517,2407 596,2401 596,2435 519,2441'}
# Candidate points in the database remain exact object origins. Width and depth read from M06 roof spans.
pointspans={'T02':(22,87,0),'T09':(46,69,-12),'T13':(65,27,-12),'T19':(21,55,-2),
'T20':(95,20,-2),'T23':(70,22,-10),'T24':(65,23,-10),'T33':(42,20,-2),'T36':(38,51,0),'T40':(49,19,45)}
# Convert span samples from image pixels to projected horizontal distances.
slotsets=[list(range(10,14)),[14,15,16],[17,18,19],[20,21,22],[23,24,25],[26,27,28],[29,30,31],[35,36],[43,45,46,47]]
zones=unary_union([Polygon(pts(i)) for i in range(1,9)])
rows={}
for b in db:
    k=b['id'];c=b['center_xy_m_est'];p=None
    if b['roof_xy_m_est']!=u:
        p=Polygon(b['roof_xy_m_est']);kind='A · TASK01屋面'
    elif c!=u:
        w,d,a=pointspans[k];p=rect(c,w*sx,d*sy,a);kind='B · 原中心/M06跨度估算'
    elif k in extra:
        p=polygon(extra[k]);kind='C · M06候选屋面/编号待核'
    elif k=='L06':
        # Only a site proxy inside F37. Do not claim to recover actual construction outline.
        p=Polygon(pts(37)).buffer(-22,join_style=2);kind='D · F37场地内预留体块'
    else:kind='U · 无坐标/仅审阅架'
    if p is not None:
        assert p.is_valid and p.area>1,k
        if c==u:c=list(p.centroid.coords[0])
    group=next((','.join('H%02d'%i for i in g) for g in slotsets if k.startswith('H') and k[1:].isdigit() and int(k[1:]) in g),'')
    rows[k]=dict(b=b,c=c,p=p,kind=kind,group=group)
print('SLOTS',[(k,v['kind'][0]) for k,v in rows.items() if not v['p']],flush=True)
# Alignment and widths in metres. F09...16 have unaltered centreline vertices.
routes={i:(LineString(pts(i)),w) for i,w in zip(range(9,17),(16,15,9,8,8,6.5,7,8))}
supp=[
('上海路南接',10,'2334,2070 2334,2117'),('东门广场连接',9,'2386,1511 2371,1510 2291,1513 2220,1513'),
('东门北接',7,'2371,1510 2374,1501'),('东门南接',6,'2263,1579 2266,1541 2291,1513'),
('东门广场北轴',6,'2291,1513 2288,1443 2284,1396'),('东南门引道',8,'1635,1951 1635,1977'),
('河西宿舍支路',4.8,'1536,1344 1534,1580 1534,1592'),('球场东步道',3.2,'1796,1343 1795,1512 1760,1582'),
('河西滨水步道',3.5,'1940,1151 1893,1338 1846,1580 1800,1780 1771,1908 1756,1954 1745,1998'),
('河东步道',3.8,'1962,1340 1914,1583 1870,1772 1828,1974 1810,2007'),
('教学区南北支路',5.8,'2124,1143 2102,1298 2092,1341 2096,1589 2082,1740'),
('东北楼群步道',4,'2204,1113 2191,1220 2190,1342'),('图书馆东侧支路',5,'2361,1446 2361,1300 2374,1204'),
('图书馆北步道',3.5,'2191,1297 2361,1298'),('艺术片区步道',4,'1900,1664 2048,1690 2010,1928 1993,2050'),
('田径场西支路',5,'1389,1584 1389,1898 1386,1917'),('国际片区步道',4,'1389,1682 1254,1676 1240,1750'),
('环形广场联络',4,'1251,1787 1300,1790 1389,1790'),('游泳馆南步道',3.8,'1636,1926 1769,1945'),
('南区公寓支路',5,'1302,1916 1294,1992 1269,2075 1237,2115 1244,2154'),
('南区组团间路',5,'1440,1939 1423,2013 1411,2054 1404,2077 1389,2132'),
('南区横向步道',3.2,'1294,1992 1423,2024 1544,2042'),
('南区东侧路',5,'1627,1979 1615,2040 1588,2125 1483,2162 1420,2208 1400,2264 1385,2348'),
('牛山北支路',4.7,'856,2189 808,2149 781,2105 740,2101 577,2119 577,2242'),
('牛山横向步道',4,'777,2235 599,2241 500,2248 495,2404 494,2453'),
('牛山公寓步道',3.6,'594,2240 594,2338 602,2390 602,2446'),('牛山中轴',5,'777,2235 854,2192'),
('西南运动场北路',3.6,'355,2356 494,2351 693,2347 734,2348')]
for i,(name,w,tr) in enumerate(supp,100):routes[i]=(LineString(trace(tr)),w)
if '--survey' in sys.argv:
    for k,d in rows.items():
        p=d['p']
        if p is None:continue
        hits=[(j,round(p.intersection(g.buffer(w/2)).area)) for j,(g,w) in routes.items() if p.intersection(g.buffer(w/2)).area>1]
        near=[(j,round(p.intersection(v['p']).area)) for j,v in rows.items() if j>k and v['p'] and p.intersection(v['p']).area>0]
        if hits or near or not zones.contains(p.centroid):print(k,'road',hits,'adj',near,'zone',zones.contains(p.centroid))
    sys.exit(0)


# Resolve only for visualisation, retaining all raw rows and original origins.
roadArea=unary_union([line.buffer(w/2,quad_segs=5) for line,w in routes.values()])
for k,r in rows.items():
    p=r['p'];r['adjust']=''
    if p is None:continue
    if k=='T09':
        r['p']=p.difference(rows['T08']['p'].buffer(.2));r['adjust']='与教8相接，按既有屋面切除候选体块交集'
    elif r['kind'][0]=='C' and p.intersects(roadArea):
        r['p']=max(polys(p.difference(roadArea.buffer(.4))),key=lambda z:z.area)
        r['adjust']='候选屋檐按道路退让，保留判读中心'
    if not zones.covers(p.centroid):r['adjust']+=' 工作区示意面外缘待核'
    r['p']=sh.orient_polygons(r['p'].simplify(.12))
    assert r['p'].area>p.area*.35,(k,p.area,r['p'].area)
solid=unary_union([r['p'] for r in rows.values() if r['p'] is not None])
roads=roadArea.difference(solid.buffer(.04))
river=LineString(pts(17)); waterShape=river.buffer(18,quad_segs=12)
# Terrain from every grid node. Keep an independent raw mesh and edit only derived heights.
arr=np.loadtxt(base/inp[4],delimiter=',',skiprows=1,usecols=(0,1,2))
X,Y=np.unique(arr[:,0]),np.unique(arr[:,1])
assert len(X)*len(Y)==len(arr)==12354
Z=np.full((len(Y),len(X)),np.nan);Z[np.searchsorted(Y,arr[:,1]),np.searchsorted(X,arr[:,0])]=arr[:,2]
assert np.isfinite(Z).all()
def interp(A,x,y,xx=X,yy=Y):
    u=np.interp(x,xx,np.arange(len(xx)));v=np.interp(y,yy,np.arange(len(yy)))
    i=np.minimum(np.int32(u),len(xx)-2);j=np.minimum(np.int32(v),len(yy)-2)
    a=u-i;b=v-j
    return (A[j,i]*(1-a)+A[j,i+1]*a)*(1-b)+(A[j+1,i]*(1-a)+A[j+1,i+1]*a)*b
zero=float(interp(Z,0,0));Z-=zero
def blur(a):
    for j in (0,1):
        axis=a.swapaxes(j,0); t=np.pad(axis,((1,1),(0,0)),mode='edge')
        a=((t[:-2]+2*t[1:-1]+t[2:])/4).swapaxes(0,j)
    return a
# Soft noise treatment, no exaggeration. 6 subdivisions of each input interval.
xs=np.interp(np.arange((len(X)-1)*6+1)/6,np.arange(len(X)),X)
ys=np.interp(np.arange((len(Y)-1)*6+1)/6,np.arange(len(Y)),Y)
xx,yy=np.meshgrid(xs,ys)
land=blur(interp(blur(Z),xx,yy))
land-=interp(land,0,0,xs,ys)
def local(g,d=0):
    a,b,c,e=g.bounds
    return np.s_[np.searchsorted(ys,b-d):np.searchsorted(ys,e+d),np.searchsorted(xs,a-d):np.searchsorted(xs,c+d)]
def dist(g,ix):return sh.distance(g,sh.points(xx[ix],yy[ix]))
def sculpt(g,z,d):
    ix=local(g,d+1); f=smooth(1-dist(g,ix)/d)
    land[ix]=land[ix]*(1-f)+z*f
def sample(p):return float(interp(land,*p,xs,ys))
def ctr(g):return g.centroid.coords[0]
for i in range(31,36):
    p=Polygon(pts(i));sculpt(p,sample(ctr(p)),24)
for i,r in rows.items():
    if r['p'] is not None:
        p=r['p'];sculpt(p,sample(ctr(p)),18)
sculpt(Point(0,0).buffer(30),0,16)
sculpt(Point(pts(25)[0]).buffer(21),sample(pts(25)[0]),13)
waterZ=float(np.percentile([sample(p) for p in pts(17)],25)-1.1)
ix=local(river,60);dr=dist(river,ix)
ab=waterZ+1.65
# Bank grading and recessed channel. Raised road deck uses pre-excavation surface.
m=smooth((dr-23)/34)
land[ix]=ab*(1-m)+land[ix]*m
land=blur(land)
deck=land.copy()
land[ix]-=3.45*smooth((dr*0+22-dr)/8)
land=blur(land)
def zarray(v,A=land):return interp(A,v[:,0],v[:,1],xs,ys)
print('TERRAIN',zero,waterZ,land.min(),land.max(),'road',roads.geom_type,'satellite',flush=True)
# Blender scene and materials
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene;scene.name='泉山 | JSNU · TASK02'
scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1
scene['frame']=js(frame);scene['input_hashes']=js(sha);scene['TASK02']='调查白模 · 未测量 · A/B原位，C/D候选，U仅审阅'
def col(parent,name):
    x=bpy.data.collections.new(name);parent.children.link(x);return x
root=col(scene.collection,'JSNU_CAMPUS')
names='REFERENCE TERRAIN SITE_BOUNDARY ROADS WATER PLAZAS BUILDINGS_CONFIRMED BUILDINGS_UNVERIFIED LANDMARKS VEGETATION_PLACEHOLDER CAMERAS LIGHTING'.split()
C=[col(root,f'{i:02}_{n}') for i,n in enumerate(names)]
def hide(c):c.hide_viewport=True;c.hide_render=True
hide(C[0]);hide(C[2])
def mat(name,rgb,rough=.78):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=rough
    return m
white=mat('01 · 统一白模',(.91,.92,.9))
soil=mat('02 · 中性地坪',(.622,.603,.554));path=mat('03 · 步道',(.64,.61,.54))
asphalt=mat('04 · 灰色道路',(.195,.217,.237))
water=mat('05 · 玉泉河',(.105,.51,.74),.34)
green=mat('06 · 绿化占位',(.187,.365,.208))
plaza=mat('07 · 广场石材',(.765,.737,.66))
track=mat('08 · 跑道',(.55,.204,.119));court=mat('09 · 球场',(.22,.388,.374))
bank=mat('10 · 岸线和路缘',(.325,.347,.345));field=mat('11 · 场地草坪',(.263,.452,.229))
def obj(c,n,data,loc=(0,0,0),**props):
    ob=bpy.data.objects.new(n,data);c.objects.link(ob);ob.location=loc
    for k,v in props.items():ob[k]=v
    return ob
def mesh(c,n,v,f,m,loc=(0,0,0),**props):
    me=bpy.data.meshes.new(n)
    if isinstance(v,np.ndarray) and isinstance(f,np.ndarray):
        me.vertices.add(len(v));me.vertices.foreach_set('co',np.ascontiguousarray(v,dtype='f').ravel())
        me.loops.add(f.size);me.loops.foreach_set('vertex_index',np.ascontiguousarray(f,dtype='i').ravel())
        me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype='i'))
        me.update(calc_edges=True)
    else:me.from_pydata(v,[],f);me.update()
    me.materials.append(m)
    return obj(c,n,me,loc,**props)
def grid(name,x,y,z,group):
    a,b=np.meshgrid(x,y);n=len(x);i=np.arange(a.size).reshape(a.shape)[:-1,:-1].ravel()
    quads=np.array((i,i+1,i+n+1,i+n)).T
    return mesh(group,name,np.stack((a,b,z),2).reshape(-1,3),quads,soil,source='terrain.csv',datum_m=zero)
raw=grid('DEM · 12354 原始相对样本',X,Y,Z,C[0])
tm=grid('QS_LOCAL_01 · 连续地形',xs,ys,land,C[1])
tm.data.polygons.foreach_set('use_smooth',np.ones(len(tm.data.polygons),dtype=bool))
tm['sample_count']=len(arr);tm['estimated']=True;tm['water_level_local_est']=waterZ
# Bring the archival JPG as a packed, hidden reference. Use image colour just for canopy sampling.
im=bpy.data.images.load(str(base/inp[8]));im.pack();im.name='M06 · Esri World Imagery · reference only'
im.use_fake_user=True
assert list(im.size)==frame['image_size']
ref=obj(C[0],'M06 · 卫星判读基准',None,((1750-2891)*sx,(813-1100)*sy,-.1),source='Esri, Vantor, Earthstar Geographics, GIS User Community')
ref.empty_display_type='IMAGE';ref.data=im;ref.empty_display_size=3500*sx;ref.scale.y=sy/sx
def curve(c,n,p,z,w,m,closed=False,**kw):
    d=bpy.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=w;d.bevel_resolution=0
    s=d.splines.new('POLY');s.points.add(len(p)-1)
    for a,(x,y) in zip(s.points,p):a.co=(x,y,z(x,y) if callable(z) else z,1)
    s.use_cyclic_u=closed;d.materials.append(m)
    return obj(c,n,d,**kw)
for i,a in F.items():
    if pts(i)==u:continue
    if i<=8 or i>=36:
        curve(C[2],a['id']+' · '+a['name'],pts(i)[:-1],lambda x,y:sample((x,y))+.8,.48,white,True,role='估算工作范围，非校界',feature=a['id'])
    if 9<=i<=17:
        curve(C[0],a['id']+' · 原轴 '+a['name'],pts(i),lambda x,y:sample((x,y))+.4,.18,white,feature=a['id'])
obj(C[0],'O | 东门内广场原点',None,crs='QS_LOCAL_01',datum_m=zero)
# Triangular sheets. Cut long spans into tiles before draping, to conform on inclines.
def triangles(g):
    return np.concatenate([sh.get_coordinates(sh.constrained_delaunay_triangles(p)).reshape(-1,4,2)[:,:3,:] for p in polys(g) if p.area>1e-5])
def sheet(c,n,g,m,z=.12,A=land,step=0,level=None,**kw):
    if step:
        a,b,d,e=g.bounds
        l,r=np.meshgrid(np.arange(a-1,d+1,step),np.arange(b-1,e+1,step));l=l.ravel();r=r.ravel()
        tiles=sh.box(l,r,l+step,r+step);sh.prepare(g)
        parts=sh.get_parts(sh.intersection(tiles[sh.intersects(g,tiles)],g))
        parts=parts[sh.get_type_id(parts)==3]
        tri=sh.get_coordinates(sh.constrained_delaunay_triangles(parts)).reshape(-1,4,2)[:,:3,:]
    else:tri=triangles(g)
    u0=tri[:,1]-tri[:,0];v0=tri[:,2]-tri[:,0];flip=u0[:,0]*v0[:,1]<u0[:,1]*v0[:,0]
    tri[flip]=tri[flip,::-1,:]
    v,f=np.unique(tri.reshape(-1,2).round(5),axis=0,return_inverse=True)
    f=f.reshape(-1,3);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    zz=zarray(v,A) if level is None else np.full(len(v),level)
    return mesh(c,n,np.column_stack((v,zz+z)),f,m,estimated=True,**kw)
def piece(name,g,m,group=5,z=.14,**kw):
    return sheet(C[group],name,g,m,z,step=3.8,**kw)
main=unary_union([a.buffer(w/2,quad_segs=5) for a,w in routes.values() if w>=6]).intersection(roads)
walk=roads.difference(main)
for i,(a,w) in routes.items():
    title=F[i]['name'] if i<100 else supp[i-100][0]
    curve(C[0],f'R{i:03} · '+title,list(a.coords),lambda x,y:float(interp(deck,x,y,xs,ys))+.3,.15,asphalt,road_id=i,width_est_m=w,source=f'F{i:02}' if i<100 else 'M06/M01 估算连接')
sheet(C[3],'主路 | 灰色铺面',main,asphalt,.175,deck,3,role='road')
sheet(C[3],'次路与步行连接',walk,bank,.175,deck,3,role='road')
edge=roads.buffer(1.55,quad_segs=3).difference(roads).difference(solid).difference(waterShape.buffer(8))
sheet(C[3],'步行路缘',edge,path,.115,deck,3,role='verge')
sheet(C[4],'F17 | 玉泉河 · 水面',waterShape,water,0,level=waterZ,axis=js(pts(17)),width_est_m=36.,depth_est_m=1.8)
for i in (23,24):
    p=pts(i)[0];s=routes[i-12][0];t=s.project(Point(p));line=LineString([s.interpolate(t-27),s.interpolate(t+27)])
    w=routes[i-12][1]
    sheet(C[3],F[i]['name']+' · 桥面',line.buffer(w/2+1.8,cap_style=2),bank,.22,deck,2,feature=f'F{i}',estimated_width=w+3.6)
    for sign in (-1,1):
        e=line.offset_curve(sign*(w/2+1.3))
        curve(C[3],F[i]['name']+' · 护缘',list(e.segmentize(3).coords),lambda x,y:float(interp(deck,x,y,xs,ys))+.75,.48,white)
print('SITE SURFACES',flush=True)


frees=[]
for i,radius in ((22,32),(25,24)):
    p=pts(i)[0];g=Point(p).buffer(radius,quad_segs=36)
    frees.append(g);piece(F[i]['name'],g,plaza,z=.27,feature=f'F{i}')
    for w in (radius*.39,radius*.82,radius*.95):piece('环形铺装',Point(p).buffer(w,quad_segs=32).boundary.buffer(.55),bank,z=.34)
    piece('中心铺装',Point(p).buffer(radius*.26),path,z=.32)
for i,s in enumerate(['2052,1606 2090,1606 2090,1702 2049,1698','1741,1300 1783,1301 1783,1334 1741,1334']):
    g=polygon(s).difference(solid);frees.append(g);piece('P%d · 停车区候选 M06'%(i+1),g,bank,z=.15,source='M06',status='待核实')
    x,y,X1,Y1=g.bounds
    for a in np.arange(y+2,Y1-2,3.1):
        for b in (x+1,X1-6):curve(C[5],'车位示意',[(b,a),(b+5,a)],lambda X,Y:sample((X,Y))+.21,.09,white)
# Athletic ovals from mapped envelopes, and diagrammatic lane / field markings.
for i in (31,32):
    g=Polygon(pts(i));p=ctr(g);frees.append(g);x,y=p
    a,b,c,d=g.bounds
    long,short=max(c-a,d-b),min(c-a,d-b);R=short*.435;h=long*.46-R
    spine=LineString([(0,-h),(0,h)])
    def xf(s):return translate(rotate(s,0 if i==31 else 93,origin=(0,0)),x,y)
    piece(F[i]['name']+' · 跑道',xf(spine.buffer(R,quad_segs=32)),track,z=.34,feature='F%d'%i)
    piece('内场草坪',xf(spine.buffer(R*.79,quad_segs=32)),field,z=.42)
    for j in range(7):
        curve(C[5],'跑道线',list(xf(spine.buffer(R*(.8+j*.031),quad_segs=32)).segmentize(2).exterior.coords),lambda X,Y:sample((X,Y))+.485,.16,white)
    w=R*.61;l=h+R*.38
    for t in [box(-w,-l,w,l).boundary,LineString([(-w,0),(w,0)]),Point(0,0).buffer(w*.28).boundary]+[box(-w*.54,min(s*l,s*l*.72),w*.54,max(s*l,s*l*.72)).boundary for s in (1,-1)]:
        curve(C[5],'内场线',list(xf(t.segmentize(2)).coords),lambda X,Y:sample((X,Y))+.57,.21,white)
for i in (33,34,35):
    g=Polygon(pts(i));frees.append(g);piece(F[i]['name'],g,court,z=.25,feature='F%d'%i)
    a,b,c,d=g.bounds
    nx,ny={33:(2,4),34:(2,5),35:(3,2)}[i]
    for x in np.linspace(a,c,nx+1)[:-1]:
        for y in np.linspace(b,d,ny+1)[:-1]:
            w,h=(c-a)/nx,(d-b)/ny
            for geom in (box(x+2,y+2,x+w-2,y+h-2).boundary,LineString([(x+2,y+h/2),(x+w-2,y+h/2)]),Point(x+w/2,y+h/2).buffer(2).boundary):
                curve(C[5],'场地划线',list(geom.segmentize(2).coords),lambda X,Y:sample((X,Y))+.36,.145,white)
# White architectural kit, indexed faces and real ledges. One mesh per building record.
class Kit:
    def __init__(self):self.v=[];self.f=[]
    def loft(self,layers,cap=True):
        n=len(self.v);m=len(layers[0][0])
        for j,(rr,z) in enumerate(layers):
            assert len(rr)==m
            self.v.extend([(x,y,z) for x,y in rr])
            if j:
                last=n+(j-1)*m
                for i in range(m):
                    a=last+i;b=last+(i+1)%m
                    self.f.append((a,b,b+m,a+m))
        if cap:
            self.f+=[tuple(reversed(range(n,n+m))),tuple(range(n+(len(layers)-1)*m,n+len(layers)*m))]
    def prism(self,g,a,b):
        for p in polys(g):
            r=ring(p);self.loft([(r,a),(r,b)])
    def finish(self,c,n,m,loc,**props):
        pos=np.array(loc);verts=(np.asarray(self.v)-pos).tolist()
        return mesh(c,n,verts,self.f,m,loc,**props)
for i in [18,19,20]:
    x,y=pts(i)[0];z=sample((x,y));k=Kit()
    for s in (-1,1):
        t=rect((x,y+10*s),3,2) if i==18 else rect((x+10*s,y),2,3)
        k.prism(t,z-2,z+4.2)
    if i==18:
        k.prism(rect((x,y),1.7,8),z-1,z+2.8)
        for s in (-1,1):k.prism(rect((x,y+16*s),1.8,10),z-2,z+1.45)
    else:k.prism(rect((x,y),3,23),z+4.1,z+4.7)
    k.finish(C[8],F[i]['name']+' · 入口示意',white,(x,y,z),feature=f'F{i}',status='位置按总图，门体仅示意',lod='LOD3')
# Green placeholders. Canopy samples restricted to green-dominant pixels of M06.
# Avoid building, road, field and river clearances. No species or stem survey implied.
rgb=np.empty(3500*2200*4,dtype=np.float32);im.pixels.foreach_get(rgb);rgb=rgb.reshape(2200,3500,4)[::-1]
rng=np.random.default_rng(3218)
def plant():
    exclusion=unary_union([solid.buffer(4),roadArea.buffer(3.8),waterShape.buffer(5)]+[p.buffer(2) for p in frees])
    area=zones.union(Polygon(pts(36))).buffer(24).difference(exclusion)
    sh.prepare(area)
    xp,yp=np.meshgrid(np.arange(-1650,100,7.6),np.arange(-790,380,7.6))
    xp=xp.ravel()+rng.uniform(-2,2,xp.size);yp=yp.ravel()+rng.uniform(-2,2,yp.size)
    flag=sh.contains_xy(area,xp,yp)
    a=(2891+xp/sx).astype(int);b=(813-yp/sy).astype(int)
    red,gr,bl=rgb[b,a,:3].T
    flag&=(gr>red*1.08)&(gr>bl*1.15)&(gr>.009)
    flag&=rng.random(len(xp))<.73
    xp=xp[flag];yp=yp[flag];zz=interp(land,xp,yp,xs,ys)
    v=[];f=[]
    for x,y,z in zip(xp,yp,zz):
        r=rng.uniform(2.45,4.35);height=r*rng.uniform(1.95,3.0);n=len(v)
        turn=rng.uniform(0,1)
        for fac,dh in ((.087,-.14),(.087,.27),(.65,.29),(1,.53),(.79,.79),(.35,.976)):
            for j in range(7):
                t=turn+j*2*pi/7
                v.append((x+r*fac*cos(t),y+r*fac*sin(t),z+dh*height))
        for l in range(5):
            for j in range(7):
                a=n+l*7+j;b=n+l*7+(j+1)%7;f.append((a,b,b+7,a+7))
        f.extend([tuple(range(n+35,n+42)),tuple(reversed(range(n,n+7)))])
    ob=mesh(C[9],'M06 · 绿化占位 | 合批树冠',v,f,green,proxy_count=len(xp),source='M06绿色像素，估算，非实测树位')
    print('TREES',len(xp),flush=True)
    return len(xp)
treeN=plant()
# Sample a broad vegetation mask from existing satellite colours. It is not an image texture.
U0=np.clip(np.int32(2891+xx/sx),0,3499);V0=np.clip(np.int32(813-yy/sy),0,2199)
red,g0,blue=rgb[V0,U0,:3].transpose(2,0,1)
grass=blur(blur(blur(((g0>1.1*red)&(g0>1.24*blue)&(g0>.009)).astype(float))))
# Green continuous slopes in the image and inner lawn patches. Pavements stay neutral.
forest=sh.contains_xy(zones.buffer(14).union(Polygon(pts(36))),xx,yy)
grass*=np.where(forest,.79,.38)
gr=tm.data.attributes.new(name="M06_canopy",type="FLOAT",domain='POINT')
gr.data.foreach_set('value',np.ascontiguousarray(grass,dtype='f').ravel())
coat=soil.node_tree;bs=next(n for n in coat.nodes if n.type=='BSDF_PRINCIPLED')
factor=coat.nodes.new('ShaderNodeAttribute');factor.attribute_name='M06_canopy'
mix=coat.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=soil.diffuse_color;mix.inputs[2].default_value=green.diffuse_color
coat.links.new(factor.outputs['Fac'],mix.inputs[0]);coat.links.new(mix.outputs[0],bs.inputs['Base Color'])
del rgb
# Model board sides and backdrop have no geographical meaning.
perimeter=[(x,ys[0]) for x in xs[:-1]]+[(xs[-1],y) for y in ys[:-1]]+[(x,ys[-1]) for x in xs[:0:-1]]+[(xs[0],y) for y in ys[:0:-1]]
side=[(x,y,sample((x,y))) for x,y in perimeter]+[(x,y,-22) for x,y in perimeter]
m=len(perimeter)
mesh(C[1],"展示切面 · 非地理",side,[(i,i+m,(i+1)%m+m,(i+1)%m) for i in range(m)],plaza)
standmat=mat('展示底板',(.81,.832,.85))
back=mesh(C[1],"衬底 · 仅渲染", [(-6400,-6400,-22),(6400,-6400,-22),(6400,6400,-22),(-6400,6400,-22)],[(0,1,2,3)],standmat)
back.hide_viewport=True
# West-side bleachers visible on the M06 aerial and school oblique C1.
kit=Kit()
cx,cy=xy(1469,1730);z=sample((cx,cy))
for j in range(6):
    kit.prism(rect((cx-1.4*j,cy),1.4,83),z-2,z+1+j*.75)
kit.prism(rect((cx-4,cy),15,56),z+9,z+9.65)
for j in range(5):
    kit.prism(rect((cx-9,cy-25+j*12.5),.9,.9),z,z+9.1)
kit.finish(C[5],'F31 西看台占位',white,(cx,cy,z),source='M06 C1',estimated=True)

# Render and navigation. Orthographic width is in local ground metres.
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def camera(n,t,d,width):
    c=bpy.data.cameras.new(n);c.type='ORTHO';c.ortho_scale=width;c.clip_end=8000;c.clip_start=.5
    o=obj(C[10],n,c,Vector(t)+Vector(d),target=js(t));aim(o,t);return o
cams=[
camera('01_校园整体俯视',(-915,-205,0),(0,0,2550),2360),
camera('02_校园东门区域',(-82,22,10),(850,-310,595),494),
camera('03_校园中央区域',(-352,-32,17),(-460,-840,750),790),
camera('04_校园西部区域',(-1108,-457,29),(340,-1080,990),1160),
camera('05_校园滨水区域',(-483,-220,14),(720,-485,502),532)]
scene.camera=cams[0]
for i,c in enumerate(cams):
    marker=scene.timeline_markers.new(c.name,frame=1+10*i);marker.camera=c
scene.frame_end=41;scene.frame_set(1)
world=bpy.data.worlds.new('日光 · 柔和天空');world.use_nodes=True;scene.world=world
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs['Color'].default_value=(.81,.89,1,1);bg.inputs['Strength'].default_value=.545
sun=bpy.data.lights.new('日光 · 西南','SUN');sun.energy=3.9;sun.angle=.072;sun.color=(1,.932,.83)
aim(obj(C[11],'日光 · 西南',sun,(-790,-350,772)),(0,0,0))
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=2
scene.render.resolution_x=1920;scene.render.resolution_y=1200
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100;scene.render.filepath='//../08_Renders/TASK02/'
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=-.12
def view():
    for sc in bpy.data.screens:
        for ar in sc.areas:
            if ar.type=='VIEW_3D':
                s=ar.spaces.active;s.clip_end=10000;s.clip_start=.5
                s.overlay.show_overlays=False;s.shading.color_type='MATERIAL';s.shading.show_cavity=True
                s.region_3d.view_location=(-753,-200,16);s.region_3d.view_distance=1690
                s.region_3d.view_rotation=Quaternion((1,0,0),.43)
                s.region_3d.view_perspective='ORTHO'
view()
def save(k):
    scene['edition']=k
    bpy.ops.wm.save_as_mainfile(filepath=str(dst/f'JSNU_Campus_{k}.blend'),compress=True,copy=True)
    print('SAVED',k,flush=True)
save('Site')


# Keep unresolved records in the campus object tree but suppress their display transform there.
review=bpy.data.scenes.new('待定位 | 10条 · 非地理审阅架')
review.world=world
review['note']='独立对象复核页。排版坐标只用于审阅，禁止转换为地理位置。Home 键适配全部。'
folders={}
def building_col(b,kind):
    n=6 if b['status']=='已确认' else 7
    tag='未定位' if kind=='U' else '候选' if kind in 'CD' else '原位'
    key=(n,tag,b['zone'])
    if key not in folders:
        f=col(C[n],str(n)+' · '+tag+' | '+b['zone'])
        if tag=='未定位':hide(f)
        folders[key]=f
    return folders[key]
# Size of a display-only reference dummy is a dataset median, not an inferred dimension.
lengths=np.array([[b['roof_length_m_est'],b['roof_width_m_est']] for b in db if b['roof_length_m_est']!=u])
med=np.median(lengths,axis=0)
cnt=0
ledger=[]
for k,r in rows.items():
    b=r['b'];p=r['p'];q=Kit();mode=r['kind'][0]
    if mode=='U':
        x,y=((cnt%5)-2)*(med[0]+25),(0.5-cnt//5)*(med[1]+30)
        cnt+=1;p=rect((x,y),*med);z0=z=0.
    else:
        x,y=r['c']
        # Relative plinth accommodates residual DEM gradients without moving the plan.
        ix=local(p,5)
        mask=dist(p,ix)<3.8
        lo,hi=np.percentile(land[ix][mask],[0,100])
        z0=float(lo-.18);z=float(hi+.20)
    est={'T02':(8,3.65),'T09':(16,3.65),'L01':(5,4.1),'L03':(1,16),'L04':(1,13),
         'T42':(6,3.8),'T36':(3,3.7),'L06':(8,3.9),'H34A':(6,3.3),'H34B':(6,3.3),'H34C':(6,3.3)}
    levels,step=est.get(k,(2,3.5) if b['lod']=='LOD1' else (6,3.2) if k[0]=='H' else (2,4.8) if k[0]=='C' else (5,3.8))
    top=z+levels*step
    def rim(g,width):
        rimshape=g.buffer(width,join_style=2,mitre_limit=2)
        if width>0 and k in ('T08','T09'):
            adjacent=rows['T09' if k=='T08' else 'T08']['p']
            rimshape=rimshape.difference(adjacent.buffer(.155))
        return rimshape
    def drum(g,a,b):q.prism(g,a,b)
    cx,cy=ctr(p)
    if k=='L03':
        a,d,e,h=p.bounds;w=(e-a)/2;dep=(h-d)/2
        def oval(f):return ring(sh.orient_polygons(ellipse((cx,cy),w*f,dep*f,25)))
        q.loft([(oval(.86),z0),(oval(.86),z+4),(oval(.82),z+4.5),(oval(.82),top)])
        q.loft([(oval(1),top-.35),(oval(1.03),top+.7),(oval(.93),top+2),(oval(.57),top+3.7),(oval(.25),top+4.15)])
        for j in range(4):
            drum(ellipse((cx,cy),w*(.94-j*.018),dep*(.94-j*.018),25),z+j*.4,z+(j+1)*.4)
    elif k=='L04':
        a,d,e,h=p.bounds;w=(e-a)*.49;length=(h-d)*.49
        drum(rect((cx,cy),2*w,2*length),z0,z+8)
        arc=[(cx+w*cos(t),z+7.98+9*sin(t)) for t in np.linspace(0,pi,25)]
        # Barrel roof extruded along N/S, with coarse transverse ribs.
        def vault(y1,y2,rise):
            j=len(q.v)
            for yy0 in (y1,y2):q.v.extend([(a,yy0,b+rise) for a,b in arc])
            for m in range(24):q.f.append((j+m,j+m+25,j+m+26,j+m+1))
            q.f.extend([tuple(range(j,j+25)),tuple(reversed(range(j+25,j+50))),(j+24,j+49,j+25,j)])
        vault(cy-length,cy+length,0)
        for yy0 in np.linspace(cy-length,cy+length-1,9):vault(yy0,yy0+1,.46)
    else:
        drum(p,z0,top)
        drum(rim(p,.38),top,top+.55)
        if b['lod']!='LOD1' and k!='T02':
            for j in range(1,levels):
                a=z+j*step
                drum(rim(p,.58 if k=='T09' else .34),a-.22,a+.12)
        if k=='T02':
            a,d,e,h=p.bounds
            for yy0 in np.linspace(d+1,h-1,10):drum(rect((e+.23,yy0),1.15,1.35),z,top+.7)
            for yy0 in (d+1.7,h-1.7):drum(rect((cx,yy0),e-a+2,3.6),z0,top+2.2)
            drum(rect((cx,cy),13,27),top+.55,top+4)
            drum(rect((cx,cy),17,30),top+4,top+4.8)
            drum(rect((cx,cy),10,11),top+4.8,top+16.7)
            drum(rect((cx,cy),11.2,12.2),top+16.7,top+17.4)
            drum(rect((cx,cy),.42,.42),top+17.4,top+21)
            # Raised clock disc, white on white, no texture.
            n=len(q.v)
            for xx0 in (cx+5,cx+5.45):
                q.v.extend((xx0,cy+3.8*cos(a),top+11+3.8*sin(a)) for a in np.arange(32)*pi/16)
            q.f+=[tuple(range(n+32,n+64)),tuple(reversed(range(n,n+32)))]
            for j in range(32):
                l=(j+1)%32;q.f.append((n+j,n+l,n+32+l,n+32+j))
        elif k=='L01':
            a,d,e,h=p.bounds;drum(rect((cx, d+6),19,15),z0,top+2.7)
            for j in range(4):drum(rect((cx,d-1-j),23,3),z-.2,z+.95-.22*j)
        elif k=='T09':
            drum(rect((cx,cy),17,21),top+.55,top+3.5)
        elif b['lod']!='LOD1':
            # An inset cap indicates the roof without assigning unverified rooftop equipment.
            drum(rim(p,-1.05),top+.55,top+.78)
    if k in ('T08','T09'):r['adjust']+=' 相接处收窄外挑层线'
    ht=round(max(a[2] for a in q.v)-z,2)
    tag=mode+' · '+k+' | '+b['name']+' | '+b['zone']
    o=q.finish(building_col(b,mode),tag,white,(x,y,z))
    for key,val in b.items():o[key]=js(val) if isinstance(val,list) else val
    o['record_json']=js(b);o['building_id']=k;o['position_type']=r['kind'];o['slot_ambiguity']=r['group'] or u
    o['coord_space']='REVIEW_ONLY' if mode=='U' else frame['id']
    o['height_m_est']=ht;o['base_local_m_est']=z if mode!='U' else u;o['levels_proxy']=levels
    o['height_basis']='体量假设，非实测。分段数不代表实际层数'
    o['mass_envelope']=js(ring(p)) if mode!='U' else u
    o['adjustment']=r['adjust'] or u
    if mode=='U':
        review.collection.objects.link(o)
        label=bpy.data.curves.new('索引'+k,'FONT');label.body=k;label.align_x='CENTER';label.size=6;label.materials.append(asphalt)
        obj(review.collection,'审阅 '+k,label,(x,y-med[1]*.5-10,0))
    ledger.append(dict(id=k,name=b['name'],status=b['status'],placement=r['kind'],xy_m_est=js(r['c']) if mode!='U' else u,
        base_local_est=round(z,2) if mode!='U' else u,roof_top_above_base_est=ht,levels_proxy=levels,ambiguous_group=r['group'] or u,conflict=r['adjust'] or u))
with (dst/'TASK02_placements.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,ledger[0]);writer.writeheader();writer.writerows(ledger)
note=bpy.data.texts.new('README · TASK02')
note.write('泉山 · QS_LOCAL_01  |  东门广场为零点，东X北Y上Z，米。\n1 / 11 / 21 / 31 / 41 帧切换五个静态机位。\nA 原屋顶  B 原候选中心  C 影像候选槽位  D 工地预留  U 无法地理定位。\n场景下拉的待定位审阅架显示 U 类模板。其排版坐标无地理意义。\n楼层与高度全部是估算。楼号与相邻组团顺序核实前不得用作测绘。\n00_REFERENCE 含原始高程、道路参考与打包的 Esri World Imagery，默认隐藏。02_SITE_BOUNDARY 为工作分区。')
bpy.context.view_layer.update()
save('Master')
# Standalone building stage: detach only the generated site, with identical object-space transforms.
for i in [0,1,2,3,4,5,8,9]:
    for o in list(C[i].objects):bpy.data.objects.remove(o,do_unlink=True)
im.use_fake_user=False;bpy.data.images.remove(im)
save('Buildings')
print('DONE',len(ledger),flush=True)

