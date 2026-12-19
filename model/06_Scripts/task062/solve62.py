"""Invert the four archived VR views in a common local tangent plane. Pixel landmarks selected manually."""
import numpy as np, math as m, json
from pathlib import Path
from scipy.optimize import least_squares
# NW NE SW SE, unknowns occluded
p=[
[[None,(805,335),(345,249),(539,414)],[(805,162),(1349,286),(649,183),(1245,347)]],
[[(823,374),(1175,238),(1088,511),(1338,290)],[(315,295),(899,176),(389,376),(1011,201)]],
[[(544,511),(375,316),(837,401),(524,259)],[(1139,467),(675,259),(1239,383),(764,240)]],
[[(1349,272),(1088,462),None,(850,328)],[(1011,234),(543,391),(949,202),(450,326)]]]
def inv(point,k,params,h=25):
    a,b,f=params
    t=m.radians(a-90*k);u=m.radians(b)
    X=(point[0]-800)/f;Y=(450-point[1])/f
    d=h/(m.sin(u)-Y*m.cos(u));l=d*(m.cos(u)+Y*m.sin(u))
    return np.array([l*m.cos(t)+X*d*m.sin(t),l*m.sin(t)-X*d*m.cos(t)])
def residual(params):
    rr=[]
    for k,pair in enumerate(p):
        for quad in pair:
            q=[inv(x,k,params) if x else None for x in quad]
            for i,j,ax in [(0,1,1),(2,3,1),(0,2,0),(1,3,0)]:
                if quad[i] and quad[j]:rr.append((q[i][ax]-q[j][ax]))
    return rr+[(params[1]-34), (params[2]-648)/20]
params=least_squares(residual,[130,34,648],loss="soft_l1").x
print(params)
def dump(h):
    for k,pair in enumerate(p):
        for quad in pair:
            print(k,[np.round(inv(x,k,params,h),2).tolist() if x else None for x in quad])
dump(25)
for k,top,bottom in [(0,(539,414),(597,666)),(0,(1245,347),(1174,578)),(1,(389,376),(455,588)),(1,(1088,511),(1013,690)),(2,(544,511),(615,714)),(3,(1088,462),(1045,658))]:
    print(k,'observed height',round(25*(np.linalg.norm(inv(top,k,params))/np.linalg.norm(inv(bottom,k,params))-1),2))

