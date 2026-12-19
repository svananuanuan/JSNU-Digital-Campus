from core62 import *
def arc(p,cx,cy,r,a,b,z,h,t,m,panes=0):
    for i in range(20):
        l=radians(a+(b-a)*i/20);u=radians(a+(b-a)*(i+1)/20)
        p.poly([(cx+q*cos(k),cy+q*sin(k)) for k,q in [(l,r),(u,r),(u,r-t),(l,r-t)]],z,h,m)
        if panes and i%panes==0:
            x=cx+r*cos(l);y=cy+r*sin(l);p.pipe((x,y,z),(x,y,z+h),.057,ss,6)
def apply():
    out={}
    def building(k,a):
        global place
        r=start(k);place=mtx(*r.location,a)
        return Part(k,'主体、台基及退台',k,place)
    def finish(k,e,t,f,c,l,extra=''):
        out[k]=shot(k,place@V(e),place@V(t),f,c,l,extra)
    p=building('C01',87);B=p.box
    # A25 oblique entrance and separate high service roof; street facade from campus map
    plan=[(-16,-19),(4,-19),(17,-10),(17,18),(-16,18)]
    p.poly(plan,-3,3.17,ash);p.poly(plan,.17,7.04,sg);p.poly(plan,7.21,.19,roof)
    p.poly([(-16,3),(17,3),(17,18),(-16,18)],7.4,1.1,ash)
    p.end(True)
    p=Part('C01','北折角与双层通窗门面','C01 A25',place);B=p.box
    p.at(-6,-19);B(0,-1.48,-1.23,20.82,3.63,2.68,ash);p.steps(0,-3.28,.11,18,6)
    for i in range(5):
        x=(i-2)*3.96
        B(x,-.37,3.51,3.95,.67,6.7,ash)
        for z in [1.86,4.71]:
            if i==2 and z<2:continue
            p.window(x,-.727,z,3.61,1.87,5,ss,glass[2],.34)
        B(x-1.91,-.78,3.13,.22,.59,6.03,ss)
    p.window(0,-.93,1.49,3.64,2.75,4,ss)
    B(0,-.81,6.59,20.18,.85,1.29,sg);p.sign('泉 山 校 区 一 食 堂',0,-1.301,6.61,13.96,.77,gold)
    p.at(10.5,-14.52,34.7)
    p.window(0,-.169,2.39,6.42,4.25,6);B(0,-.66,4.83,7.55,1.51,.29,sg)
    p.at(17,3.95,90);p.window(0,-.18,5.28,26,1.82,23);p.end()
    finish('C01',(-9,-35.31,1.32),(-6,-19,3.61),73,'重切临场地斜角，双层横向玻璃、金属立柱、入口与校区题字。','近照朝向按球场东侧道路估计，食堂后勤翼边界未核。','A25')
    p=building('C02',-11);B=p.box
    p.poly([(-23,-14),(11,-14),(22,-4),(22,15),(-23,15)],-3,14.34,sg)
    p.poly([(-23,-14),(11,-14),(22,-4),(22,15),(-23,15)],11.34,.2,ash)
    B(-8,15.7,3.15,26,6.74,8.7,sg);B(-8,15.7,7.56,26.33,6.91,.23,roof)
    B(-5,9,14.1,1.37,1.73,5.8,sg);B(-2,9,14.1,1.37,1.73,5.8,sg);p.end(True)
    p=Part('C02','河畔弧形高厅、玻璃和两层侧窗','C02 S25_4',place);B=p.box
    p.at(14.6,-9.23,42)
    for z,h,r,t,m,n in [(.08,9.02,10,.48,glass[1],2),(9.1,3.06,13,3.82,sg,0),(3.3,2.35,10.2,.22,paint,0)]:
        arc(p,0,5.1,r,-143,-38,z,h,t,m,n)
    for x in (-6.5,6.5):
        p.pipe((x,-5.61,.01),(x,-5.61,9.23),.32,ss,20)
        B(x*1.32,-.44,4.59,1.42,6.45,9.23,sg)
    B(0,-.1,-1,16.56,12.01,2.3,gr);p.window(0,-5.24,1.63,7.2,3.13,7,dk)
    for i in range(5):B(0,-5.06,i*1.72+1.93,7.68,.16,.078,ss)
    p.at(22,5.43,90)
    for j in [2.74,7.71]:p.window(0,-.15,j,10.95,2.97,10,ss)
    p.at(-5,-14);p.window(0,-.14,7.2,28,2.73,28,ss)
    p.end()
    finish('C02',(37,-26,1.12),(16,-9,5.63),81,'矩形食堂改为折角屋面、外悬弧面、退入高厅与双金属柱，补河边长窗及后排竖井。','照片左端被树挡。未补全楼名，入口角度和面宽仍估算。','S25_4')
    p=building('C03',2);B=p.box
    B(-1,3,3.74,36,60,12.74,sg);B(-1,3,10.24,36.1,60.1,.27,roof)
    B(-13,-29.9,3.65,10,6.1,13.1,sg)
    B(-.32,-27.8,4.77,15.5,2,10.08,gr)
    for x in [-17.87,16.86]:B(x,3,10.54,.25,59.99,.49,al)
    p.end(True)
    p=Part('C03','园丁餐厅 · 弧窗端厅与内凹门廊','C03 S25_4 S25_3',place);B=p.box
    p.at(0,-32.8);B(0,1.26,-1.46,17.1,6.21,3.19,gr);p.steps(0,-1.83,.14,16,13);p.pipe((7.12,9.92,-2),(7.12,9.92,-.88),11.06,ash,45)
    for z,h,m in [(-.9,1.6,ash),(.7,2.96,glass[2]),(3.66,1.49,sg),(5.15,2.78,glass[3]),(7.93,2.27,sg)]:
        arc(p,7.12,9.92,11.1,-90,0,z,h,.42,m,2 if m in glass else 0)
    B(8.37,1.6,4.84,2.86,5.35,10.12,sg)
    for j in range(2):p.window(-11.28,-.33,2.06+4.24*j,6.01,2.68,4,al,glass[2])
    for u in [-7,-3,2,6.7]:p.pipe((u,-.19,.03),(u,-.19,4.43),.205,ss,16)
    p.window(.23,3.77,1.99,14.94,3.74,10,ss,glass[1])
    B(0,1.63,4.8,15.65,6.15,1.6,sg)
    B(0,2.86,7.24,15.47,4.65,3.33,sg)
    p.sign('园 丁 餐 厅',0,.474,7.43,12,1.35,coal)
    p.sign('泉 山 校 区 三 食 堂',0,-1.51,4.79,12.45,.94,clay)
    p.at()
    for j in range(2):B(-3+j*13,3,11.38,1.78,38,2.03,ash)
    p.end()
    finish('C03',(0,-56,.94),(0,-31,5.26),77,'重做南面双题字、圆弧玻璃转角、两段退台、深凹门廊和屋顶纵脊。','三、四及教工餐厅共楼。两侧后墙被遮，进深和厅内门扇估算。','S25_3 S25_4')
    start('C05')
    out['C05']=c05_front()
    archive('C06');obj['C06']['QS62_form']='校图共址，保留原假设，单独位置未证实'
    old.name='03 | 原候选 · 共址复核留档'
    return out

def c05_front():
    # The 71 x 26 m body is centred at local (0,2). Preserve its footprint on the turn.
    r=obj['C05'];xf=mtx(*r.location,78)
    place=xf@mtx(0,-4)
    p=Part('C05','主体、台基及退台','C05',place);B=p.box
    B(0,2,6.33,71,26,18.44,sg);B(0,2,15.63,71.18,26.19,.16,ash)
    B(0,-11.88,.52,30,2.32,4.28,ash);p.end(True)
    p=Part('C05','石阶、落地绿幕墙与圆柱','C05 S24_3',place);B=p.box
    p.window(0,-11.31,9.33,38.6,12.61,29,dk,blue)
    for i in range(1,9):B(0,-11.44,3.09+1.42*i,38.63,.09,.055,ss)
    for side in (-1,1):
        for i in [5.34,15.47]:
            p.pipe((side*i,-12.11,2.67),(side*i,-12.11,15.92),.49,al,20)
            p.pipe((side*i,-12.11,2.43),(side*i,-12.11,2.94),.63,sg,20)
        for j in range(3):p.window(27.45*side,-11.2,3.38+j*4.36,14.45,2.24,12)
    p.window(0,-12,4.12,8.6,2.9,6,ss)
    B(0,-12.14,6.02,7.38,1.47,1.65,al);p.sign('泉五食堂',0,-12.927,6.06,6.66,1.18,clay)
    p.sign('大学生餐厅',0,-11.72,10.27,.99,6.63,gold,True)
    # Reconcile the lower road-side terrain with the original entrance landing.
    p.steps(0,-13,2.71,24.49,23,.167,.28)
    for i in range(12):
        for j in range(5):
            corners=[]
            for a,b in [(0,0),(1,0),(1,1),(0,1)]:
                x=(i+a-6)*1.45
                y=-23.36-((27.94+.09975*x)-23.36)*(1-(j+b)/5)
                q=xf@V((x,y,0))
                corners.append((x,y+4,elev(*q.xy)-r.location.z+.032))
            p.geo(corners,[(0,1,2),(0,2,3)],ash)
    p.end()
    shifts={}
    for tree in s.objects:
        if not tree.get('tree'):continue
        u=xf.inverted()@tree.location
        if abs(u.x)<12.4 and -25.5<u.y<-14:
            x,y=((-20.6,-18.5) if u.y>-21 else (12.95 if u.x>0 else -12.95,-23.1))
            q=xf@V((x,y,0));prev=list(tree.location)
            tree.location=(q.x,q.y,elev(*q.xy));tree['QS62_move']='C05 台阶避让'
            shifts[tree.name]=[prev,list(tree.location)]
    r['QS62_entrance']='R122 · 南区东侧路';r['QS62_normal']=list(xf.to_3x3()@V((0,-1,0)))
    save(A/'C05_road.json',dict(front_normal=list(r['QS62_normal']),trees=shifts,road='R122',landing=list(place@V((0,-13,2.71)))))
    return shot('C05',place@V((-.5,-26,-.06)),place@V((0,-12,6.13)),68,'沿主体中心旋转 180°，泉五食堂门头、玻璃门厅和台阶面向 R122 南区东侧路。','正门方向按现场反馈校正。台阶级数、路面衔接及树位估算，侧翼和六食堂门面待核。','S24_3')
