"""Forward check of 30 manually identified roof controls on the 1600x900 archived images."""
from ledger62 import *
import numpy as np, math, ast
p=ast.literal_eval(next(x for x in ast.parse(P(__file__).with_name('solve62.py').read_text('utf8')).body if isinstance(x,ast.Assign) and x.targets[0].id=='p').value)
geo=ast.parse(P(__file__).with_name('dorm62.py').read_text('utf8'))
bounds={n.args[0].value:[ast.literal_eval(q) for q in n.args[1:5]] for n in ast.walk(geo) if isinstance(n,ast.Call) and getattr(n.func,'id','')=='wing'}
def unit(v):return v/np.linalg.norm(v)
a=math.radians(-11.9);c,s=math.cos(a),math.sin(a)
basis=np.array([[c,-s,0],[s,c,0],[0,0,1]])
from scipy.optimize import least_squares
out=[];poses={}
for i,((k1,k2),base) in enumerate(zip([(19,17),(22,20),(26,28),(23,25)],[12.55,7.94,8.22,10.11])):
    key='S24_'+str(i+1);r=next(r for r in data(A/'shots.json') if r['key']==key)
    assert Image.open(r['path']).size==(1600,900)
    eye=np.array(r['eye']);front=unit(np.array(r['target'])-eye);right=unit(np.cross(front,[0,0,1]));up=np.cross(right,front);f=800/math.tan(math.radians(r['hfov']/2))
    controls=[]
    for k,quad in zip((k1,k2),p[i]):
        x1,x2,y1,y2=bounds[k]
        for corner,xy,uv in zip(('NW','NE','SW','SE'),[(x1,y2),(x2,y2),(x1,y1),(x2,y1)],quad):
            if not uv:continue
            world=basis@np.array([*xy,base+19.08])+[-717.5,-409,0]
            controls.append((k,corner,uv,world-eye))
    def direction(angles):
        x,y=np.radians(angles)
        return np.array([np.cos(x)*np.cos(y),np.sin(x)*np.cos(y),-np.sin(y)])
    def project(angles):
        d=direction(angles);u=unit(np.cross(d,[0,0,1]));v=np.cross(u,d)
        return np.array([np.array([800,450])+f*np.array([t@u,-t@v])/(t@d) for k,corner,uv,t in controls])
    init=[138.7-11.9-i*90,np.degrees(np.arctan2(33,50))]
    observed=np.array([t[2] for t in controls])
    opt=least_squares(lambda a:(project(a)-observed).flatten(),init,loss='soft_l1',f_scale=18,bounds=(np.array(init)-5,np.array(init)+5))
    refined=opt.x
    target=(eye+direction(refined)*np.hypot(50,33)).tolist()
    poses[key]=dict(target=target)
    print(key,np.round(refined,2))
    for (k,corner,uv,t),old,proj in zip(controls,project(init),project(refined)):
        out.append(dict(视图=key,编号='H'+str(k),屋面局部角=corner,实景X=uv[0],实景Y=uv[1],初始偏差像素=round(np.linalg.norm(old-uv),2),模型X=round(proj[0],2),模型Y=round(proj[1],2),偏差像素=round(np.linalg.norm(proj-uv),2)))
save(A/'poses.json',poses)
assert len(out)==30
table(O/'Comparison'/'S24_controls.csv',out)
for key in ['S24_1','S24_2','S24_3','S24_4','']:
    d=[r['偏差像素'] for r in out if key in r['视图']];print(key,len(d),round(np.median(d),1),max(d))
