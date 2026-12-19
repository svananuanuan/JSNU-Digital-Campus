"""Re-use original transforms and optimise once per shared plant mesh."""
from convert import *
def crown(points,names,leaf,l,tall):
 # Spatial partitions of original leaf points. Use directional extremes to preserve outlines.
 chunks=[points]
 depth=([5,3,1] if tall else [2,1,0])[l]
 for _ in range(depth):
  parts=[]
  for pts in chunks:
   axis=np.ptp(pts,axis=0).argmax()
   half=len(pts)//2
   perm=np.argpartition(pts[:,axis],half)
   parts.extend([pts[perm[:half]],pts[perm[half:]]])
  chunks=parts
 vs=[];ts=[];ms=[];ns=[]
 rng=np.random.default_rng(123)
 dirs=np.concatenate([np.eye(3),-np.eye(3),unit(rng.normal(size=([32,22,15] if tall else [24,10,3])[l]*3).reshape(-1,3))])
 for j,pts in enumerate(chunks):
  sample=pts[np.unique((pts@dirs.T).argmax(0))]
  if len(sample)<4 or np.linalg.matrix_rank(sample-sample.mean(0))<3:continue
  h=ConvexHull(sample);t=h.simplices.copy();p=sample[t]
  rev=(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])*h.equations[:,:3]).sum(1)<0
  t[rev]=t[rev,::-1]
  ts.append(t+sum(map(len,vs)));vs.append(sample)
  ms.extend([leaf[j%len(leaf)]]*len(t))
  ns.append(unit((sample-sample.mean(0))/np.maximum(np.ptp(sample,axis=0),1e-6)))
 return dict(v=np.concatenate(vs),n=np.concatenate(ns),t=np.concatenate(ts),m=np.array(ms),names=names,smooth=np.ones(len(ms),bool))
def plant(o,l):
 a=get(dict(o,matrix=np.eye(4)))
 v,t=a['v'],a['t']
 names=a['names'];name=meshes[o['mesh']]['name']
 ids,lo,hi,count=components(t,v)
 size=np.linalg.norm(hi-lo,axis=1)
 branch='枝杈' in name
 tall=any(i in name for i in ['乔木','垂枝','林冠','常绿'])
 if branch or '草丛' in name:
  limit=([36,9,2] if branch else [72,40,20])[l]
  return [split(a,np.isin(ids,np.argsort(-size)[:limit]))]
 bark=np.array(['树皮' in n for n in names])[a['m']]
 leaf=np.unique(a['m'][~bark])
 parts=[]
 if bark.any():
  original=np.unique(ids[bark])
  kept=original[np.argsort(-size[original])[:[36,7,1][l]]]
  parts.append(split(a,bark&(np.isin(ids,kept)|(count[ids]>=28))))
 points=v[np.unique(t[~bark])]
 clusters=(~bark)&(count[ids]>=36)
 if l==0 and clusters.any():
  # Original individual leaf clusters, no world-space expansion of the plants.
  # Reduce each cluster to its directional support points, preserving material assignment.
  rng=np.random.default_rng(300)
  directions=unit(rng.normal(size=(18,3)))
  vs=[];ts=[];ns=[];ms=[];offset=0
  for i in np.unique(ids[clusters]):
   which=np.flatnonzero(ids==i)
   pts=v[np.unique(t[which])]
   keep=np.unique((pts@directions.T).argmax(0))
   u=pts[keep]
   if len(u)<4 or np.linalg.matrix_rank(u-u.mean(0))<3:continue
   h=ConvexHull(u);tr=h.simplices.copy();p=u[tr]
   rev=(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])*h.equations[:,:3]).sum(1)<0
   tr[rev]=tr[rev,::-1]
   vs.append(u);ts.append(tr+offset);offset+=len(u)
   ns.append(unit((u-u.mean(0))/np.maximum(np.ptp(u,axis=0),1e-6)))
   ms.extend([a['m'][which[0]]]*len(tr))
  parts.append(dict(v=np.concatenate(vs),n=np.concatenate(ns),t=np.concatenate(ts),m=np.asarray(ms),names=names,smooth=np.ones(len(ms),bool)))
 else:
  if clusters.any():points=v[np.unique(t[clusters])]
  parts.append(crown(points,names,leaf,l,tall))
 if l==0:
  rng=np.random.default_rng(572)
  blades=np.unique(ids[(~bark)&(count[ids]<=12)])
  if len(blades):
   sel=rng.choice(blades,min(len(blades),290 if tall else 52),replace=False)
   parts.append(split(a,np.isin(ids,sel)))
 return parts
byMesh={o['mesh']:o for o in plants}
def code(j):return 'veg_'+str(j)
meta={code(j):dict(name=meshes[j]['name'],branch='枝杈' in meshes[j]['name'],triangles=[]) for j in byMesh}
for l in range(3):
 f=File('vegetation','shared',l)
 for j,o in byMesh.items():
  v,n,t,fn,c,kind,sm=coalesce(plant(o,l))
  c*=.76+.31*np.clip(v[t].mean(1)[:,1:2]/max(.1,float(v[:,1].max())),0,1)
  x,i=primitive(v,n,t,fn,c,sm,'vegetation')
  f.add(code(j),'vegetation',x,i)
  meta[code(j)]['triangles'].append(len(i)//3)
 f.finish()
 print(l,len(f.desc['nodes']),flush=True)
sets=D(lambda:D(list))
for o in plants:
 M=np.asarray(o['matrix'])
 z=o['zone']
 if z not in range(1,9):z=int(nearest(M[:2,3]))
 w=A@M@A.T
 assert np.linalg.det(w[:3,:3])>0
 sets[zone(z)][code(o['mesh'])].append(rnd(w.T.ravel(),6)+[o['zone']])
index={}
for z,items in sets.items():
 file='vegetation_'+z+'.json'
 save(out/file,items)
 index[z]=dict(path='data/'+file,count=sum(map(len,items.values())),triangles=[sum(len(x)*meta[k]['triangles'][l] for k,x in items.items()) for l in range(3)])
save(out/'vegetation_instances.json',dict(prototypes=meta,models=[path('vegetation','shared',l) for l in range(3)],format='Each row: Three.js Matrix4 column-major 16 floats in metres, then original zone number (36 woodland, null if unspecified).',zones=index,count=len(plants)))
print(index)

