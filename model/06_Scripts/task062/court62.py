from core62 import *
def apply(ed):
    import random
    rng=random.Random(853);trees=[o for o in s.objects if o.get('tree') and not o.hide_render]
    changed={};new=[]
    col=group('05 | 组团树池与铺面',top)
    # Only move estimated planting positions blocking the documented open forecourts.
    for k,w,lim in [('H35',4,21),('H36',3.2,18),('T31',5.1,34),('C01',4.1,15),('T14',2.7,11),('T15',4.6,20),('T16',4,15),('T17',3.3,27),('C02',3.4,15),('C03',3,14),('T41',6.5,23),('C07',4,24),('T19',4.2,23),('H32',3.8,21),('T42',3,20),('H00',3,18)]:
        if k not in ed:continue
        r=ed[k];u=V(r['eye']).xy;v=(V(r['target']).xy-u).normalized();t=V((-v.y,v.x))
        for o in trees:
            d=o.location.xy-u;l=d.dot(v);side=d.dot(t)
            if -3<l<lim and abs(side)<w+.24*max(l,0):
                changed[o.name]=[k,list(o.location)]
                xy=u+l*v+t*(w+1.04+.27*max(l,0))*(1 if side>0 else -1)
                o.location=(*xy,elev(*xy));o['QS62_move']=k+' 开敞场地估算移植'
    if 'H19' in ed:
        xf=mtx(-717.5,-409,0,-11.9)
        types={name:sorted({o.data for o in s.objects if o.get('kind')==name},key=lambda a:a.name) for name in ('庭荫乔木','行道乔木','灌木','红叶灌木')}
        def tree(x,y,r,h,kind='庭荫乔木'):
            q=xf@V((x,y,0));z=elev(q.x,q.y)
            ob=make(col,'SM_泉南 · '+kind,rng.choice(types[kind]));ob.location=(q.x,q.y,z-.05)
            ob.rotation_euler.z=rng.uniform(0,6.28);ob.scale=(r,r*rng.uniform(.76,1.21),h)
            ob['source']='S24_1–5 · 种植带范围拟合';new.append(ob.name)
        for a,b,c,d in [(-86,-44,39,2),(-84,-40,45,1),(40,75,44,2),(-77,-46,-43,2),(44,76,-44,3),(-90,-44,2,3),(43,86,1,2),(-33,-21,3,2),(18,29,-3,2)]:
            for x in range(a,b,6):
                tree(x+rng.uniform(-1.25,1.25),c+rng.uniform(-d,d),rng.uniform(3.14,5.3),rng.uniform(8.3,14.1))
        for a,b,c in [(-22,11,44),(19,14,48),(-26,-47,-18),(21,-46,-17)]:
            for y in range(b,c,8):
                tree(a+rng.uniform(-2,2),y,3.29,rng.uniform(9,13),'行道乔木')
        for a,b in [(-35,22),(30,21),(-35,-23),(31,-24)]:
            for y in range(-6,7):tree(a+(3 if a<0 else -3),b+y,1.01,1.13,'灌木')
        p=Part('QS24','四院之间八边形铺地','S24_5',xf);B=p.box
        def pts(r):return [(r*cos(i*pi/4),r*sin(i*pi/4)) for i in range(8)]
        p.poly(pts(10.6),8.58,1.51,ash);p.poly(pts(10.25),10.09,.05,gr)
        for i,(x,y) in enumerate(pts(10.17)):
            a,b=pts(10.17)[(i+3)%8];p.pipe((x,y,10.148),(a,b,10.148),.079,ash,6)
        p.end()
        for j in range(90):
            t=j*pi/45
            if abs(sin(t))>.24:tree(11.63*cos(t),11.63*sin(t),1.21,rng.uniform(.6,.97),'灌木' if j%13<9 else '红叶灌木')
    if 'T22' in ed:
        xf=obj['T22'].matrix_world@mtx(0,0,0,-11)
        p=Part('T22','院内种植池、坐凳及散射补光','S18_2 S18_3',xf)
        for x,y,r in [(-10,-2,2.84),(10,-2.2,2.31)]:
            p.pipe((x,y,.19),(x,y,.53),r,sg,36)
            p.pipe((x,y,.53),(x,y,.59),r-.16,mat('细叶草坪'),36)
            ob=make(col,'SM_美院 · 院树',next(o.data for o in trees if o.get('kind')=='庭荫乔木'))
            ob.location=xf@V((x,y,.51));ob.scale=(2.95,2.36,6.3);new.append(ob.name)
        p.end()
        d=bpy.data.lights.new('QS62 · 美院日景环境补光','AREA');d.shape='DISK';d.size=13;d.energy=6900
        ob=make(s.collection,'美院 · 估算天光',d);ob.location=xf@V((0,-4,16))
        ob.rotation_euler=V((.07,.62,-1)).to_track_quat('-Z','Y').to_euler()
    save(A/'courts.json',dict(relocation=changed,plantings=len(new)))
