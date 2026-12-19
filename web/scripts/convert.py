"""Build indexed intermediate buffers for meshopt packaging. Coordinates are metres."""
from pathlib import Path
import json,csv,sys,collections,os,math
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull,cKDTree
D=collections.defaultdict
cache=Path('.cache')
src=Path('../model')
out=Path('public/data')
def read(f):return json.loads(Path(f).read_text('utf-8-sig'))
def save(f,v):Path(f).write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf8')
def rows(path,key='编号'):
 with open(src/path,encoding='utf-8-sig') as f:return {i[key]:i for i in csv.DictReader(f)}
def rnd(a,n=5):return np.round(np.array(a,dtype='d'),n).tolist()
R=np.array([[1,0,0],[0,0,1],[0,-1,0]],'f')
A=np.eye(4);A[:3,:3]=R
s=read(cache/'scene.json');meshes=s['meshes'];objects=s['objects']
roots=read('reports/roots.json');mats=read('reports/materials.json')
db=rows('02_Buildings/building_inventory.csv','id')
place=rows('03_Model/TASK02_placements.csv','id')
grades=rows('03_Model/Refined_Buildings_TASK06_2/grades.csv')
geo=rows('03_Model/Refined_Buildings_TASK06_2/geometry.csv')
refs=rows('00_Reference/TASK06_2/buildings.csv')
site=read(src/'01_Site/site_plan.json')
features=site['features']
zones={x['id']:dict(id=x['id'],name=x['name'],boundary=[[a,-b] for a,b in x['xy_m_est']],buildings=[]) for x in features[:8]}
zoneid={x['name']:x['id'] for x in zones.values()}
plants=[o for o in objects if o['plant']]
anchors=[(np.array(o['matrix'])[:2,3],o['zone']) for o in plants if o['zone'] in range(1,9)]
tree=cKDTree([i[0] for i in anchors]);nums=np.array([i[1]for i in anchors])
def nearest(x):return nums[tree.query(x)[1]]
def zone(n):return 'F%02d'%n
def path(kind,z,l):return f'models/{kind}/{z}'+(f'_L{l}' if l!=None else '')+'.glb'
records={}
for k,g in grades.items():
 b=db.get(k,{})
 z=zoneid[b['zone']] if b else 'F01'
 lm=g['地标']=='是';un=g['统计组']=='待落位';arch=k=='C06'
 xyz=None if un else json.loads(geo[k]['根坐标']) if arch else roots[k]['xyz']
 active=not (un or arch)
 if active:zones[z]['buildings'].append(k)
 assert roots[k]['props']['QS62_grade']==g['真实性']
 records[k]=dict(id=k,name=g['名称'],zone=z,zoneName=zones[z]['name'],type=b.get('category','地标'),grade=g['真实性'],landmark=lm,
  status='unlocated' if un else 'archived' if arch else 'placed',sourceXYZ=xyz,position=rnd(R@xyz) if xyz else None,bbox=None,
  models=[path('landmarks' if lm else 'buildings',z,l) for l in range(3)] if active else [],reference=refs.get(k),evidence=g['证据'],uncertainty=g['待核'],originalXY=place.get(k,{}).get('xy_m_est'),sourceName=roots[k]['name'])
assert len(records)==102 and len(db)==100
uvlo,uvhi=np.array(read(cache/'uv.json'))
def classify(n):
 f=mats[n]['family']
 if '绿地与场地' in n:return 'terrain'
 if f=='河水' or '浅水池' in n:return 'water'
 if f=='窗玻璃' or n.endswith(('玻璃','· 窗')):return 'glass'
 if f=='灯罩与标识':return 'night'
 if f=='金属与烤漆' or mats[n]['metal'] and mats[n]['metal']>.35:return 'metal'
 if '灰色道路' in n:return 'road'
 if '草坪' in n or '山地林冠' in n:return 'grass'
 if f=='铺装与干挂石材' or '方格灰石' in n:return 'stone' if max(mats[n]['color'][:3])<.55 else 'solid'
 if f=='陶砖与面砖':return 'brick'
 if f=='枝叶与花丛' or '树叶' in n:return 'foliage'
 return 'solid'
def rgb(n):
 if '山地林冠' in n:return [.038,.093,.022]
 if '反射玻璃' in n:
  c=['26404C','1E323D','455860','293E40','394C54','1C292A'][int(n[-1])]
  return ((np.array(list(bytes.fromhex(c)))/255+.055)/1.055)**2.4
 return mats[n]['color'][:3]
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def components(t,v):
 x,y=t[:,[0,1]].ravel(),t[:,[1,2]].ravel()
 count,lab=connected_components(coo_matrix((np.ones(len(x),'b'),(x,y)),shape=(len(v),)*2),directed=False)
 lo=np.full((count,3),np.inf);hi=-lo
 np.minimum.at(lo,lab,v);np.maximum.at(hi,lab,v)
 ids=lab[t[:,0]]
 return ids,lo,hi,np.bincount(ids,minlength=count)
def get(o):
 j=o['mesh'];m=meshes[j]
 base='_base' if m.get('baseTris') else ''
 a=dict(np.load(cache/f'{j}{base}.npz'))
 M=np.array(o['matrix']);mat=R@M[:3,:3]
 a['v']=(a['v']@mat.T+R@M[:3,3]).astype('f')
 a['n']=unit(a['n']@np.linalg.inv(mat)).astype('f')
 if np.linalg.det(mat)<0:a['t']=a['t'][:,::-1]
 a['names']=m['materials']
 return a
def split(a,mask):
 return {k:v[mask] if k in ['m','smooth','t','Q6_room','Q6_core'] else v for k,v in a.items()}
stats=collections.Counter()
def coalesce(parts):
 chunks=[];offset=0
 for a in parts:
  v=a['v'];t=a['t'];p=v[t]
  normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
  ok=np.linalg.norm(normal,axis=1)>1.e-9
  stats['degenerate']+=int((~ok).sum())
  names=a['names'];idx=a['m']
  color=np.array([rgb(n) for n in names],'f')[idx]
  if 'Q6_room' in a:
   glass=np.array([classify(n)=='glass' for n in names])[idx]
   color[glass]*=(.68+.68*a['Q6_room'][glass,None])
  kind=np.array([classify(n) for n in names])[idx]
  chunks.append((v,a['n'],t[ok]+offset,unit(normal[ok]),color[ok],kind[ok],a['smooth'][ok]))
  offset+=len(v)
 return [np.concatenate(x) for x in zip(*chunks)]
def dedup(x):
 a=np.ascontiguousarray(x)
 _,i,r=np.unique(a.view(np.dtype((np.void,a.dtype.itemsize*a.shape[1]))).ravel(),return_index=True,return_inverse=True)
 return i,r
def index(p,n,c,uv):
 # Quantise only to submillimetre precision. Normals are re-normalised after packing.
 p=np.rint(p*2048)/2048
 n=unit(np.rint(n*2047))
 x=np.concatenate([p,n,np.clip(np.rint(c*255),0,255),uv],1).astype('f')
 i,t=dedup(x);x=x[i];t=t.reshape(-1,3)
 key=np.sort(t,axis=1);keep=(key[:,0]!=key[:,1])&(key[:,1]!=key[:,2])
 _,sel=np.unique(np.ascontiguousarray(key).view('V24').ravel(),return_index=True)
 ok=np.zeros(len(t),bool);ok[sel]=True
 stats['duplicateOrCollapsed']+=int((~(ok&keep)).sum())
 t=t[ok&keep]
 used,t=np.unique(t,return_inverse=True)
 return x[used],t.astype('I').ravel()
def primitive(v,n,t,fn,col,smooth,kind):
 p=v[t].reshape(-1,3)
 nn=np.repeat(fn,3,axis=0)
 sm=np.repeat(smooth,3)
 nn[sm]=n[t.ravel()[sm]]
 bad=(nn*nn).sum(1)<.1
 nn[bad]=np.repeat(fn,3,axis=0)[bad]
 c=np.repeat(col,3,axis=0)
 uv=np.empty((len(p),0),'f')
 if kind=='terrain':
  uv=(p[:,[0,2]]*[1,-1]-uvlo)/(uvhi-uvlo);uv[:,1]=1-uv[:,1];c[:]=1
 elif kind in ['grass','road','water','stone','brick']:
  scale={'grass':12,'road':6,'water':6,'stone':3.28,'brick':1.68}[kind]
  ax=np.repeat(np.abs(fn).argmax(1),3)
  uv=np.stack([np.where(ax==0,p[:,2],p[:,0]),np.where(ax==1,p[:,2],-p[:,1])],1)/scale
  uv=np.rint(uv*4096)/4096
  if kind in ['road','water']:c[:]=1
  else:c/=dict(grass=[.144,.233,.044],stone=[.46,.43,.37],brick=[.31,.074,.037])[kind]
 return index(p,nn,c,uv)
class File:
 def __init__(self,kind,z,l):
  self.desc=dict(kind=kind,zone=z,lod=l,path=path(kind,z,l),nodes=[])
  self.key=Path(self.desc['path']).stem+'_'+kind
  self.buf=open(cache/(self.key+'.bin'),'wb')
 def add(self,key,material,verts,idx,translations=None):
  if not len(idx):return
  assert np.isfinite(verts).all()
  block=dict(id=key,material=material,offset=self.buf.tell(),width=verts.shape[1],count=len(verts),indices=len(idx))
  self.desc['nodes'].append(block)
  verts.astype('f').tofile(self.buf);idx.astype('I').tofile(self.buf)
  if translations is not None:
   block['instances']=len(translations)
   translations.astype('f').tofile(self.buf)
 def finish(self):
  self.buf.close()
  if self.desc['nodes']:save(cache/(self.key+'.part'),self.desc)
def box(lo,hi):
 v=np.array([[x,y,z] for x in [lo[0],hi[0]] for y in [lo[1],hi[1]] for z in [lo[2],hi[2]]],'f')
 h=ConvexHull(v);t=h.simplices.copy();p=v[t]
 flip=(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])*h.equations[:,:3]).sum(1)<0
 t[flip]=t[flip,::-1]
 return v,t
def collision(f,k,v,t):
 f.add(k,'collision',v,t.ravel())


def modules(f,k,data,mask):
 # Translate identical closed 12-triangle window and door components.
 v,n,t,fn,c,kind,sm=data
 ids,lo,hi,count=components(t,v)
 ids12=np.flatnonzero(count==12)
 q=np.argsort(ids,kind='stable')
 groups=q[(np.cumsum(count)-count)[ids12,None]+np.arange(12)]
 groups=groups[(mask[groups]&np.isin(kind[groups],['solid','metal','glass'])).all(1)]
 if not len(groups):return
 pts=v[t[groups]].reshape(len(groups),-1,3)
 origins=pts[:,0].copy()
 rel=(pts-origins[:,None]).reshape(len(groups),-1)
 signatures=np.concatenate([np.rint(rel*500),np.rint(c[groups].reshape(len(groups),-1)*255),np.searchsorted(['glass','metal','solid'],kind[groups])],axis=1).astype('i')
 first,mapping=dedup(signatures)
 for label in np.argsort(-np.bincount(mapping))[:5]:
  batch=np.flatnonzero(mapping==label)
  if len(batch)<32:break
  a=first[label];ii=groups[a];mat=kind[ii[0]]
  if not np.all(kind[ii]==mat) or (np.abs(rel[batch]-rel[a]).max()>.001):continue
  p,ix=primitive(v-origins[a],n,t[ii],fn[ii],c[ii],sm[ii],mat)
  if not len(ix):continue
  f.add(k,mat,p,ix,origins[batch])
  stats['reusedModules']+=len(batch)
  mask[groups[batch]]=False
def emit(f,k,data,mask):
 v,n,t,fn,c,kind,sm=data
 kind=kind.copy()
 if f.desc['lod']==2 and f.desc['kind'] in ('buildings','landmarks'):
  kind[np.isin(kind,['stone','brick','metal','night'])]='solid'
 for mat in np.unique(kind[mask]):
  a=mask&(kind==mat)
  f.add(k,str(mat),*primitive(v,n,t[a],fn[a],c[a],sm[a],mat))
def architecture():
 byid=D(list)
 for o in objects:
  if not o['plant'] and o['id'] and records[o['id']]['models']:byid[o['id']].append(o)
 assert len(byid)==91
 for z,zn in zones.items():
  col=File('collision',z,None)
  for typ in ['buildings','landmarks']:
   files=[File(typ,z,l) for l in range(3)]
   for k in zn['buildings']:
    rec=records[k]
    if rec['landmark']!=(typ=='landmarks'):continue
    parts=[get(o) for o in byid[k]]
    data=coalesce(parts)
    v,n,t,fn,c,kind,sm=data
    pts=v[t.ravel()]
    lo,hi=pts.min(0),pts.max(0)
    rec['bbox']=[rnd(lo),rnd(hi)]
    rec['sourceObjects']=len(parts)
    collision(col,k,*box(lo,hi))
    ids,lower,upper,count=components(t,v)
    dims=np.sort(upper-lower,axis=1)
    area=np.zeros(len(count))
    p=v[t]
    np.add.at(area,ids,np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)*.5)
    for l,f in enumerate(files):
     mask=np.ones(len(t),bool)
     if l:
      threshold=(.85 if l==1 else 3.2)*(.61 if typ=='landmarks' else 1)
      keep=(area>threshold)|(dims[:,2]>(3 if l==1 else 12))
      if k=='F18':
       # Preserve columns but omit sub-pixel inscription strokes at distance.
       keep&=~((count>180)&(dims[:,2]<2.1))
      if k=='F26':keep=area>(.04 if l==1 else .2)
      mask=keep[ids]|((kind=='glass')&(area[ids]>(.14 if l==1 else .65)))
     if l<2 and any('门窗' in o['name'] or '窗' in o['name'] or '门框' in o['name'] for o in byid[k]):
      modules(f,k,data,mask)
     emit(f,k,data,mask)
   for f in files:f.finish()
  col.finish()
  print('architecture',z,stats,flush=True)
 save(out/'buildings.json',[records[k] for k in records if k in db])
 save(out/'landmarks.json',[i for i in records.values() if i['landmark']])
 save(out/'zones.json',list(zones.values()))
 save('reports/architecture.json',stats)
def environment():
 a=get(next(o for o in objects if o['group']=='01_TERRAIN'))
 for l in range(4):
  t=np.fromfile(cache/f'ground{l}.bin',dtype='i').reshape(-1,3)
  f=File('terrain' if l!=3 else 'collision','campus',l if l!=3 else None)
  if l==3:
   ix,tr=np.unique(t,return_inverse=True);collision(f,'ground',a['v'][ix],tr)
  else:
   x=dict(a,t=t,smooth=np.ones(len(t),bool),m=np.zeros(len(t),'i'))
   d=coalesce([x]);emit(f,'ground',d,np.ones(len(d[2]),bool))
  f.finish()
 groups=D(list)
 for o in objects:
  if o['plant'] or o['id'] or o['group']=='01_TERRAIN':continue
  cat='water' if o['group']=='04_WATER' else 'roads' if o['group']=='03_ROADS' or any(x in o['name'] for x in ['桥','F23','F24','步行带','路缘']) else 'landscape'
  groups[cat].append(get(o))
 for typ,parts in groups.items():
  data=coalesce(parts)
  v,n,t,fn,c,kind,sm=data
  ids=nearest(v[t].mean(1)[:,[0,2]]*[1,-1])
  for z in np.unique(ids):
   f=File(typ,zone(z),None)
   emit(f,typ+'_'+zone(z),data,ids==z);f.finish()
  print(typ,len(t),flush=True)
 def feature(x):
  return dict(id=x['id'],name=x['name'],type=x['type'],sourceXY=x['xy_m_est'],xz=None if isinstance(x['xy_m_est'],str) else [[a,-b] for a,b in x['xy_m_est']] if isinstance(x['xy_m_est'][0],list) else [x['xy_m_est'][0],-x['xy_m_est'][1]],sources=x['sources'])
 save(out/'navigation_sources.json',dict(frame=site['frame'],features=[feature(x) for x in features[8:] if x['id']<='F28'],note='原始估算线及点，未生成寻路图。桥面及道路网格在 roads，玉泉河在 water。'))
 save('reports/environment.json',stats)
if __name__=='__main__':
 if 'site' in sys.argv:environment()
 if 'architecture' in sys.argv:architecture()



