from pathlib import Path
import json,subprocess
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import ConvexHull
cache=Path('.cache')
scene=json.loads((cache/'scene.json').read_text('utf8'))
ground=np.load(cache/'0.npz')
for a in ['v','t']:ground[a].tofile(cache/(a+'.bin'))
subprocess.run(['node','scripts/terrain.mjs'],check=True)
lo,hi=np.array(json.loads((cache/'uv.json').read_text()))
# Ground contact AO from projected source footprints and crowns, in terrain UV space.
mask=Image.new('L',(2048,1280))
draw=ImageDraw.Draw(mask)
def pixels(xy):return ((xy-lo)/(hi-lo)*[2047,-1279]+[0,1279]).round().astype(int)
for row in scene['objects']:
 M=np.asarray(row['matrix'])
 if row['plant']:
  u,v=pixels(M[:2,3]);w=max(1,round(np.linalg.norm(M[:2,0])*.67))
  draw.ellipse((u-w,v-w,u+w,v+w),fill=115)
 elif row['id'] and any(M[:3,3]):
  a=np.load(cache/f"{row['mesh']}.npz")['v']@M[:3,:3].T+M[:3,3]
  xy=np.unique(pixels(a[:,:2]),axis=0)
  if len(xy)>3 and np.linalg.matrix_rank(xy-xy.mean(0))==2:
   draw.polygon([tuple(p) for p in xy[ConvexHull(xy).vertices]],fill=205)
a=np.asarray(mask,dtype=float)
ao=(255-.44*gaussian_filter(a,1.7)-.23*gaussian_filter(a,5)).astype('u1')
Image.fromarray(np.stack([ao,np.full_like(ao,235),np.zeros_like(ao)],2)).save(cache/'terrain_ORM.png')
for f in cache.glob('*_ROUGHNESS.png'):
 rough=np.array(Image.open(f))[:,:,0]
 Image.fromarray(np.stack([np.full_like(rough,255),rough,np.zeros_like(rough)],2)).save(cache/(f.stem.split('_')[0]+'_ORM.png'))
basis=cache/'node_modules/basisu/bin/win/x64/basisu.exe'
for f in cache.glob('*.png'):
 if not f.stem.endswith(('_EMIT','_NORMAL','_ORM')):continue
 args=['-ktx2','-mipmap','-file',str(f),'-output_file',str(Path('public/textures')/(f.stem+'.ktx2'))]
 if 'EMIT' not in f.stem:args+=['-linear']
 if 'terrain' not in f.stem:args+=['-uastc']
 if 'NORMAL' in f.stem:args+=['-normal_map']
 subprocess.run([basis,*args],check=True,stdout=subprocess.DEVNULL)
 print(f,flush=True)

