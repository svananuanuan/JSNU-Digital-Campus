from pathlib import Path as P
from PIL import Image,ImageDraw
d=P('00_Reference/TASK06_1_VR/Quanshan')
def inspect():
    out=Image.new('RGB',(1200,600));t=ImageDraw.Draw(out)
    for i,(k,x,y) in enumerate([(1,609,590),(2,1016,644),(3,633,635),(4,1035,613),(1,191,834),(3,210,880)]):
        im=Image.open(d/f'S24_{k}.jpg')
        out.paste(im.crop((x-35,y-25,x+35,y+25)).resize((400,300)),(i%3*400,i//3*300))
    out.save('06_Scripts/task062/signs.jpg',quality=98)
    im=Image.open('00_Reference/maps/M06_World_Imagery.jpg')
    out=im.crop((1840,1160,2250,1460)).resize((1640,1200));dr=ImageDraw.Draw(out)
    import csv,json
    for r in csv.DictReader(open('03_Model/Buildings/TASK04_inventory.csv',encoding='utf-8-sig')):
        if r['ID'] not in ['H'+str(n) for n in range(14,29)]+['C05','C06']:continue
        poly=[((2891+x/.827964-1840)*4,(813-y/.824164-1160)*4) for x,y in json.loads(r['原轮廓估算XY米'])]
        dr.line(poly+poly[:1],'#ffb677',2)
        dr.text(tuple(sum(c)/len(c) for c in zip(*poly)),r['ID'],'white',font_size=20)
    out.save('06_Scripts/task062/map.jpg',quality=96)
inspect()
