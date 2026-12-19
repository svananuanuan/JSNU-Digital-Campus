"""Internal inspection contact sheet. Source files left unchanged."""
from PIL import Image,ImageOps,ImageDraw
from pathlib import Path as P
import sys
folder={'w':'00_Reference/TASK06_2/Web','p':'08_Renders/TASK06_2/Preview','v':'00_Reference/TASK06_1_VR/Quanshan','f':'08_Renders/TASK06_2/Final','b':'08_Renders/TASK06_2/Comparison/Before'}
mode,w,cols,tag,*ks=sys.argv[1:];w=int(w);cols=int(cols)
paths=sorted(P(folder[mode]).glob('*.*'));paths=[p for p in paths if p.suffix.lower() in ('.jpg','.png','.jpeg') and (not ks or p.stem in ks)]
print(len(paths))
height=int(w*.69) if mode=='w' else int(w*.563)
out=Image.new('RGB',(w*cols,(height+25)*((len(paths)+cols-1)//cols)),(30,40,50));draw=ImageDraw.Draw(out)
for i,p in enumerate(paths):
    a=Image.open(p);size=a.size;a.draft('RGB',(w,height));a=ImageOps.exif_transpose(a);a.thumbnail((w,height))
    x,y=i%cols*w,i//cols*(height+25);out.paste(a,(x,y))
    draw.text((x+4,y+height+1),p.stem+'   '+str(size),'white',font_size=16)
out.save('06_Scripts/task062/'+tag+'.jpg',quality=92)
