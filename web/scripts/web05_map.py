"""Trace the model's XZ raster at 0.5 m, preserving holes for Canvas even-odd fills."""
import numpy as np, json
from scipy import ndimage as nd
from skimage.morphology import skeletonize
from skimage.measure import find_contours, approximate_polygon
from pathlib import Path
def layer(name):
    return np.fromfile('.cache/'+name+'.bin','uint8').reshape(2700,3800)
def rings(mask,tol=1.4):
    result=[]
    for p in find_contours(mask, .5):
        if len(p)<12: continue
        xy=approximate_polygon(p,tol)[:,::-1]*.5-[1700,450]
        if len(xy)>=4: result.append(xy.ravel().tolist())
    return result
b=layer('buildings')
roads=layer('roads_road')>0
stone=layer('roads_stone')>0
plaza=layer('landscape_stone')>0
ids=json.loads(Path('.cache/building_ids.json').read_text())
features=json.loads(Path('public/data/navigation_sources.json').read_text('utf8'))['features']
# Cluster branch pixels of the road and pavement skeleton at junctions.
s=skeletonize(nd.binary_opening(roads|stone,iterations=3))
branches=s&(nd.convolve(s.astype('uint8'),np.ones((3,3)))>=4)
labels,count=nd.label(nd.binary_dilation(branches,iterations=9))
junctions=[[round(x/2-1700),round(y/2-450)] for y,x in nd.center_of_mass(branches,labels,range(1,count+1))]
result=dict(junctions=junctions,roads=rings(roads),paths=rings(stone),plazas=rings(plaza),water=rings(layer('water')),green=rings(layer('landscape_grass'),3),
            buildings={k:rings(b==i,.95) for i,k in enumerate(ids) if i},
            bridges=[dict(id=f['id'],name=f['name'],xz=f['xz'][0]) for f in features if f['id'] in ['F23','F24']])
Path('public/data/navigation/map.json').write_text(json.dumps(result,separators=(',',':'),ensure_ascii=False),'utf8')
mask=(roads|stone|plaza)&(b==0)
distance=nd.distance_transform_edt(mask)
# Poisson-like sample with centreline priority and finer spacing at narrow sections.
zs,xs=np.where(distance>=2)
taken=np.zeros_like(mask)
points=[]
for i in np.argsort(-distance[zs,xs],kind='stable'):
    z,x=zs[i],xs[i]
    if taken[z,x]: continue
    d=distance[z,x]/2
    points.append([x/2-1700,z/2-450,round(d,1)])
    r=8 if d>=2.4 else 5
    taken[z-r:z+r+1,x-r:x+r+1]=True
Path('.cache/nodes05.json').write_text(json.dumps(points))
print(len(points))
