"""在任意目录运行 python -B .../build.py。仅重建派生成果，Python 3.10+ 和 Pillow。"""
import csv,json,math,hashlib,statistics
from pathlib import Path
from collections import Counter
from PIL import Image
from inventory import items,zones,U
from siteplan import frame,uv,xy,sx,sy,features,terrain,shape
here=Path(__file__).resolve().parent
root=here.parent
ref,site,bld=[root/x for x in ('00_Reference','01_Site','02_Buildings')]
def readcsv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def js(x,indent=None):return json.dumps(x,ensure_ascii=False,allow_nan=False,indent=indent,separators=(',',':'))
def out(p,s):p.write_text(s,encoding='utf8')
def field(a):return js(a) if isinstance(a,list) else str(a)
def csvout(file,cols,rows):
    with file.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(cols); w.writerows(rows)
src={r['id']:r for r in readcsv(ref/'sources.csv')}
records=[]
for i in sorted(items,key=lambda a:a['id']):
    b=i.copy()
    cen,poly,l,w,area=shape(b.pop('grid'))
    b.update(frame=frame['id'],center_xy_m_est=cen,roof_xy_m_est=poly,roof_length_m_est=l,roof_width_m_est=w,
       roof_envelope_m2_est=area,footprint_xy_m=U,length_m=U,width_m=U,height_m=U,floors=U,base_z_m=U,
       geometry='估算·屋顶包络' if poly!=U else ('估算·候选点' if cen!=U else U),
       position_confidence=U if cen==U else ('中' if b['id'] in 'T02 T07 T08 T09 T15 T17 T31 T36 T37 T38 T39 T42 L01 L03 L04 C01 C02 C03 C05 C07'.split() else '低'))
    records.append(b)
csvpath=bld/'building_inventory.csv'
jpath=bld/'building_inventory.json'
csvout(csvpath,records[0],[[field(v) for v in b.values()] for b in records])
out(jpath,js(records,2))
f=features()
out(site/'site_plan.json',js(dict(frame=frame,features=f,buildings=[{k:b[k] for k in ('id','name','zone','status','center_xy_m_est','roof_xy_m_est','geometry','sources')} for b in records]),2))
out(ref/'maps/M06_World_Imagery.jgw','1\n0\n0\n-1\n13041500.5\n4056399.5\n')
data=terrain(ref,src)
csvout(site/'terrain.csv',['x_m_est','y_m_est','terrain_elevation_m_est','source_id'],data)
def inside(pt,p):
    x,y=pt[:2];flag=False
    for (a,b),(c,d) in zip(p,p[1:]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:flag=not flag
    return flag
cl=['# 建筑与设施分类索引','', '确认指楼号或实体有校方依据。待核实条目包含可能合设的场馆。T 为教楼编号系，H 为学宿，C 为餐饮，L 为其他。索引号不等于门牌。','']
stats=['# 功能分区与地形判读','','分区依据 M01、M05、M06。范围是近似工作区，允许相交和留白。归类按主要功能和导览关系。高程取 D00–D03 在区内的栅格中心值，包含树冠、建筑和边坡影响。','','|区|功能|确认 / 待核|定位估算|地形样本数|高程中位数估算 m|主要对象|','|---|---|---:|---:|---:|---:|---|']
for a in f:
    if a['type']!='区':continue
    n=a['name'];group=[b for b in records if b['zone']==n]
    elev=[p[2] for p in data if inside(p,a['xy_m_est'])]
    good=sum(b['status']=='已确认' for b in group)
    placed=sum(b['center_xy_m_est']!=U for b in group)
    stats.append(f"|{a['id']}|{n}|{good} / {len(group)-good}|{placed}|{len(elev)}|{round(statistics.median(elev))}|{a['note']}|")
    cl.extend([f'## {n}','','|编号|建筑或设施|类别|身份|精度与顺序|空间资料|','|---|---|---|---|---|---|'])
    for b in group:cl.append('|{id}|{name}|{category}|{status}|{lod} · {priority}|{geometry}|'.format(**b))
    cl.append('')
out(bld/'classification.md','\n'.join(cl))
stats+=['','投影瓦片的采样间隔在这里约16米，原始地形分辨率和垂直精度 UNKNOWN。西部和牛山整体高于东门，坡地与河道分开复测。区内中位数不代表建筑地坪，未写入 Z。地形 CSV 为周边矩形裁窗，含非校区地物。']
out(site/'zones.md','\n'.join(stats))
template=(here/'atlas.html').read_text(encoding='utf-8-sig')
out(site/'index.html',template.replace('/*DATA*/',js(dict(B=records,F=f,S=src,frame=frame)).replace('</','<\\/')))
# 回读、追溯和几何检查
checks=[]
def check(ok,label):
    if not ok:raise ValueError(label)
    checks.append(label)
def unique(rows,k):return len(set(x[k] for x in rows))==len(rows)
def valid(v):
    if isinstance(v,dict):return all(valid(i) for i in v.values())
    if isinstance(v,list):return len(v)>0 and all(valid(i) for i in v)
    return v is not None and str(v).strip()!=''
def in_image(p):
    u,v=uv(*p);return 0<=u<=3500 and 0<=v<=2200
t=readcsv(csvpath);j=json.loads(jpath.read_text(encoding='utf8'))
plan=json.loads((site/'site_plan.json').read_text(encoding='utf8'))
check(t==[{k:field(v) for k,v in b.items()} for b in j] and j==records,'CSV 与 JSON 逐字段回读一致')
check(valid([j,plan,list(src.values())]),'无空串或 null，缺失值哨兵 UNKNOWN')
check(all(x['campus']=='泉山校区' and not any(n in str(x) for n in ['云龙校区','奎园校区','贾汪校区','潘安湖校区','湖西校区']) for x in j),'校区字段与异校区名称筛查')
check(unique(j,'id') and unique(j,'name') and unique([r for r in j if r['building_no']!=U],'building_no') and unique([r for r in t if r['center_xy_m_est']!=U],'center_xy_m_est'),'编号、名称、已录楼号和估算中心无精确重复')
check(unique(f,'id') and all(x['frame']==frame['id'] and x['zone'] in zones.values() for x in j),'分区与坐标代号一致')
check(all(b['sources'] and set(b['sources'].split())<=src.keys() for b in j+f) and all(b['photos']==U or all(src[i]['category']=='照片' for i in b['photos'].split()) for b in j),'建筑、照片和总图来源编号可解析')
check(len(src)==len(readcsv(ref/'sources.csv')) and all(r['source_url'].startswith(('https://','http://')) and r['parent'] in [U,*src] for r in src.values()),'资料编号、上游关系和 URL 格式')
local=[r for r in src.values() if r['file']!=U]
check(all(hashlib.sha256((ref/r['file']).read_bytes()).hexdigest()==r['sha256'] for r in local) and unique(local,'sha256'),'本地原始资料哈希一致且内容无精确重复')
for r in local:
    if r['pixels']!=U:
        with Image.open(ref/r['file']) as im:im.verify()
ext=json.loads((ref/src['R02']['file']).read_text())['extent']
check([round(ext[k]) for k in ('xmin','ymin','xmax','ymax')]==frame['extent'] and ext['spatialReference']['latestWkid']==3857 and list(Image.open(ref/src['M06']['file']).size)==frame['image_size'],'底图范围、像素宽高、投影与同范围服务元数据吻合')
check(uv(0,0)==frame['origin_uv'] and uv(1,0)[0]>2891 and uv(0,1)[1]<813 and .82<sy<sx<.84,'原点回代、上北右东和地面比例量级')
geos=[b['roof_xy_m_est'] for b in j if b['roof_xy_m_est']!=U]+[a['xy_m_est'] for a in f if a['type'] in ('区','组团','场地')]
def simple(p):
    def side(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    for a,b in zip(p,p[1:]):
        for c,d in zip(p,p[1:]):
            if side(a,b,c)*side(a,b,d)<0 and side(c,d,a)*side(c,d,b)<0:return False
    return True
check(all(len(p)>=4 and p[0]==p[-1] and simple(p) and all(in_image(q) for q in p) for p in geos),'面闭合、无交叉穿越且在图内')
check(all(in_image(b['center_xy_m_est']) for b in j if b['center_xy_m_est']!=U) and all(in_image(q) for a in f if a['xy_m_est']!=U for q in a['xy_m_est']),'点线图内范围')
check(all(b['center_xy_m_est']==a['center_xy_m_est'] and b['id']==a['id'] for a,b in zip(j,plan['buildings'],strict=True)),'总图与清单所有中心点一致')
check(all(any(a['name']==b['zone'] and inside(b['center_xy_m_est'],a['xy_m_est']) for a in f if a['type']=='区') for b in j if b['center_xy_m_est']!=U),'估算中心全部落在对应工作分区内')
check(all(b['floors']==b['height_m']==b['footprint_xy_m']==b['base_z_m']==U for b in j),'未把屋面、区域地形或局部楼层当作实测值')
check(len(readcsv(site/'terrain.csv'))==len(data) and all(0<p[2]<500 and p[3] in src for p in data),'地形样本回读、来源关联和异常值初筛')
summary=dict(sources=len(src),archived=len(local),categories=dict(Counter(r['category'] for r in src.values())),records=len(j),status=dict(Counter(b['status'] for b in j)),lod=dict(Counter(b['lod'] for b in j)),centers=sum(b['center_xy_m_est']!=U for b in j),roofs=sum(b['roof_xy_m_est']!=U for b in j),photos_linked=sum(b['photos']!=U for b in j),terrain=len(data),features=len(f))
print(summary)
out(root/'01_Site/validation.json',js(dict(summary=summary,passed=checks,open=['单体覆盖率','同楼异名与合设关系','地面控制点误差','影像日期','实际占地、层数、标高与高度']),2))

