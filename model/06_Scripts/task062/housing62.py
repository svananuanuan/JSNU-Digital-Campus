from core62 import *
def apply():
    global p,B
    out={}
    def begin(i,angle,ref):
        global xf,k,r,p,B
        k='H%02d'%i;r=start(k);xf=mtx(*r.location,angle)
        p=Part(k,'分段主体与真实屋顶边界',ref,xf);B=p.box
    def block(x,y,w,d,h):
        p.at();B(x,y,h/2-2.05,w,d,h+4.1,sg);B(x,y,h+.08,w,d,.16,ash)
        for a in [-1,1]:
            B(x+w*.5*a,y,h+.33,.19,d,.65,sg);B(x,y+d*.5*a,h+.33,w,.19,.65,sg)
    def detail(label,ref):
        global p,B
        p.end(True);p=Part(k,label,ref,xf);B=p.box
    # Niushan: entrance links span between separate blocks on the sloping site.
    # Independent end widths, exposed service cores and panel banks traced from H37.
    for i,w,d,cores,nb,links,banks in [
        (37,64,15.8,[-19.6,21.7],10,[],[(-24,-12),(-10,8),(12,25)]),
        (38,45,14.7,[-14.7,8.1],8,[(2,37)],[(-16,3),(7,17)]),
        (39,63,15.9,[-20.4,19.6],10,[],[(-25,-8),(-7,16),(18,27)]),
        (40,61,15.2,[-18.1,19.6],10,[(23.6,39)],[(-22,-6),(-5,13),(17,24)]),
        (41,62,15.5,[-18.7,16.5],10,[],[(-26,-1),(1,21)]),
        (42,62,15.9,[-19.4,18.9],10,[(-10,41)],[(-21,4),(8,22)])]:
        begin(i,4.5,'H37');h=19.8
        block(0,0,w,d,h);detail('砖色楼梯塔、深窗列、屋顶分段集热板','H37 GIS M06')
        for sign in [-1,1]:
            p.at(0,sign*d/2,0 if sign<0 else 180)
            cs=sorted([-sign*t for t in cores])
            divs=[-w/2,cs[0]-4,cs[0]+4,cs[1]-4,cs[1]+4,w/2]
            for j,n in [(0,2 if divs[1]-divs[0]>7 else 1),(2,nb-4),(4,2 if divs[5]-divs[4]>7 else 1)]:
                a,b=divs[j:j+2];step=(b-a)/n
                p.bays((a+b)/2,-.5,b-a,n,.12,6,3.27,step*(.78 if j==2 else .62),1.58,4 if j==2 else 2,sg,dk,glass[2])
            for u in cs:
                B(u,-.98,9.43,7.99,2.42,21.69,br)
                B(u,-1.04,20.37,8.18,2.82,.19,gr)
                for j in range(6):
                    x=u+(-2.55 if u>0 else 2.55);p.window(x,-2.32,2.1+j*3.24,1.53,1.68,2,gr)
                    B(x,-2.53,1.29+j*3.24,1.92,.76,.18,gr)
            p.at(w*sign/2,0,90*sign)
            for j in range(6):p.window(-4.9,-.23,1.97+j*3.27,1.11,1.39,1)
        p.at()
        for a,b in banks:
            for y in [-3.31,1.79]:
                n=round((b-a)/2)
                for j in range(n):
                    B(a+(j+.5)*(b-a)/n,y,20.86,(b-a)/n-.1,4.29,.16,glass[1])
                for z in [-2.19,2.19]:B((a+b)/2,y+z,20.59,b-a,.09,.77,ss)
        for x,t in links:
            q=xf.inverted()@obj['H'+str(t)].location
            length=q.y-14.9;top=max(4.21,q.z+3.79)
            B(x,q.y/2,top/2-1.51,6.45,length,top+3.02,sg)
            B(x,q.y/2,top+.07,6.75,length+.16,.2,ash)
            p.at(x+3.23,q.y/2,90)
            p.window(0,-.21,top-1.54,length-2,1.86,12)
        p.end()
        out[k]=shot('H37',(-1191,-546,101),(-1346,-672,15),65,
            '牛山连片宿舍中按校图定位该翼，重做双梯塔、窗带、分段屋顶板组'+('与跨院低厅' if links else '及端部窄窗')+'。',
            '主立面按组团航拍逐翼对应，设备类型、背面与塔宽估算。校图与旧资料南侧编号有冲突，未外推至其他组团。','M06 W03')
    # Four parallel dormitories on the west of the courts. Last block has a jog in the roof.
    for i,w,d,offset,recess in [(10,47,18.4,3.1,-6.2),(11,46.4,18.9,.8,4.65),(12,46.1,18.7,-1.3,3.8),(13,42.9,18.1,-1.2,-8.1)]:
        begin(i,-1,'H10 S25_3')
        h=19.21
        block(0,offset,w,d,h)
        if i==13:block(10.43,offset-2.1,18.58,d-1,h-.11)
        detail('西排六层外窗与下凹竖向开间','H10 S25_3 GIS')
        for side in [-1,1]:
            p.at(side*w/2,offset,side*90)
            for j in range(6):p.window(.76,-.18,1.88+3.14*j,1.54,1.51,2,ss)
        for side in [-1,1]:
            p.at(0,offset+side*d/2,0 if side<0 else 180)
            mid=-side*recess
            for a,b,n in [(-w/2,mid-1.62,round((mid+w/2)/3.76)),(mid+1.62,w/2,round((w/2-mid)/3.76))]:
                y=-2.19 if i==13 and side==-1 and a>mid else -.54
                p.bays((a+b)/2,y,b-a,n,.06,6,3.17,(b-a)/n-.43,1.86,4)
                for l in range(n+1):B(a+l*(b-a)/n,y-.04,9.65,.16,.48,19.16,al)
                B((a+b)/2,y,18.96,b-a,.46,1.11,paint)
            B(mid,-.29,9.54,3.28,1.35,19.84,sg)
            for j in range(6):p.window(mid,-1.081,2.16+j*3.14,1.51,1.28,2)
        p.end()
        out[k]=shot('H10',(-436,-81,65),(-551,39,12),65,'据四排屋顶与校图南北次序重分端墙和六层密窗，设置凹凸梯间及檐带。','H10–13 顺序按校图定位点。与旧手绘资料有冲突，分格和遮蔽面估算。','S25_3 M06')
    # Staggered blocks at the west edge of the ball courts
    for i,a,b,dy,short,sidecells in [(6,34.8,19.8,6.5,1.2,6),(7,32.7,19.1,6.14,1.4,5),(8,34.2,19.6,6.9,1.57,6),(9,33.6,19.3,6.67,1.73,6)]:
        begin(i,.3,'H10 S25_3')
        block(-b/2,-dy*.45,a,14.15,19.13);block(a/2,dy*.55,b,14.15,19.13-short)
        detail('前后错开的双翼、圆形梯窗与坡形红檐','H10 S25_3 A25')
        for x,y,w,h,n in [(-b/2,-dy*.45,a,19.13,11),(a/2,dy*.55,b,19.13-short,sidecells)]:
            for side in [-1,1]:
                p.at(x,y+side*7.075,0 if side<0 else 180)
                step=w/n
                p.bays(0,-.4,w,n,.03,6,(h-.11)/6,1.36,1.61,2,sg,ss)
                B(0,-.34,h-.05,w,.61,.98,paint)
                for j in range(n//2+1):B(-w/2+2*j*step,-.58,h-.04,.19,.46,1.18,sg)
                for j in range(6):
                    z=1.82+j*(h-.11)/6
                    for u in range(1,n,2):B((u-n/2)*step,-.6,z-.55,.66,.44,.53,al)
            p.at(x+(1 if x>0 else -1)*w/2,y,90 if x>0 else -90)
            for j in range(6):p.window(.14,-.19,1.91+(h-.11)*j/6,1.18,1.31,2)
        p.at(a/2,dy*.55+7.1,180);B(1,-.45,8.63,2.65,1,18.56,sg)
        for j in range(5):p.pipe((1,-1,4.56+j*2.93),(1,-1.08,4.56+j*2.93),.41,dk,16)
        p.end()
        out[k]=shot('H10',(-435,-91,67),(-546,34,12),68,'将单一长条改为两段错台宿舍，分开高低屋顶、单列梯窗、红檐与设备墙。','高差、北侧端窗与空调机位依组团可见轮廓估算，未用统一楼号牌。','S25_3 A25')
    # M06: three red slabs. GIS blue pins locate 35 on the NE slab, 36 on the middle slab.
    # The southern slab is marked as staff accommodation, not either of these two dorms.
    for i,width,centers,n in [(35,49,[-12.8,12.8],5),(36,58,[-15.6,15.6],7)]:
        if i==35:
            o=obj['H35'];o['QS62_original']=list(o.location)
            o.location=(-718,-541,elev(-718,-541)+.26);bpy.context.view_layer.update()
        begin(i,168,'H35 GIS M06')
        h=55.28
        B(0,1.84,24.71,width,15.84,60.78,br);B(0,1.84,55.22,width+.3,16.13,.32,roof)
        for u in centers:
            B(u,-7.06,24.96,8.94,6.99,60.91,paint);B(u,-7.06,57.06,8.96,6.98,3.29,iv)
            B(u,-7.09,58.79,9.24,7.37,.2,al)
        p.end(True);p=Part(k,'九组团 · 双梯核、顶部浅色楼层和深色基座','H35 GIS M06',xf);B=p.box
        for u in centers:
            for j in range(19):
                for v in [-1.18,1.18]:p.window(u+v,-10.71,1.83+3.04*j,1.14,1.44,1,dk)
            B(u,-10.69,9.13,9.21,.44,.4,iv)
        for a,b,c in [(-width/2,centers[0]-4.5,3),(centers[0]+4.5,centers[1]-4.5,n),(centers[1]+4.5,width/2,3)]:
            for j,z,wall in [(3,0,clay),(13,9.12,br),(2,48.64,iv)]:
                p.bays((a+b)/2,-6.57,b-a,c,z,j,3.04,1.55,1.39,2,wall,dk)
            B((a+b)/2,-6.75,9.14,b-a,.37,.41,iv)
        p.at(0,9.78,180);p.bays(0,-.55,width,n+9,.09,18,3.04,1.76,1.48,2,br,dk)
        p.end()
        out[k]=shot('H35',xf@V((-13,-48,1.97)),xf@V((1,-5,24.92)),61,'六层候选改为高层双梯核、砖色开窗立面及浅色高区。'+('按校图与M06改到东北楼位。' if i==35 else '保留中楼原点。'),'官网共用一图，约18道主窗层及局部出屋顶构件，非实测层数。两楼分缝、入口与背面未核。','M06 W03')
        if i==36:
            out[k]['ref']='H36'
    # Five riverside blocks. Northern balconies in S25_1 / A25, paired openings to the south in H01.
    from dining62 import arc
    for i,width,depth,cells,balconies in [(1,51,15.4,14,[-14.4,13.3]),(2,50,15.2,14,[-15.3,14.8]),(3,46.2,14.1,13,[-12.8,13.1]),(4,40.8,14.3,11,[-12,11.4]),(5,32,13.7,8,[])]:
        begin(i,-1.4,'H01 A25 S25_1')
        wings=[(0,0,width,depth,cells)] if i<5 else [(-8.1,-3.93,16.6,13.71,4),(8.26,3.93,16.2,13.68,4)]
        for x,y,w,d,n in wings:block(x,y,w,d,18.91)
        detail('河畔宿舍 · 端墙、阳台及洗晒面','H01 A25 S25_1 A03 W07')
        for x,y,w,d,n in wings:
            for side in [-1,1]:
                p.at(x,y+side*d/2,0 if side<0 else 180)
                p.bays(0,-.396,w,n,.05,6,3.14,1.38,1.52,2,sg,al,glass[3])
                if side<0:
                    for j in range(6):
                        for l in range(n):
                            a=(l-(n-1)/2)*w/n
                            B(a+.97,-.6,j*3.14+1.01,.77,.54,.57,al)
                            if j>0:B(a,-.79,j*3.14+1.04,1.69,.73,.055,ss)
                else:
                    for a in balconies:
                        for j in range(1,6):
                            z=j*3.14+.13
                            arc(p,a,-.35,1.56,180,360,z,.99,.16,al)
                            p.pipe((a,-.35,z-.13),(a,-.35,z+.063),1.57,sg,20)
                if i==5:B(0,-.41,18.7,w,.46,1.18,gold)
            for side in [-1,1]:
                p.at(x+side*w/2,y,90*side)
                for j in range(6):p.window(0,-.144,1.79+j*3.14,1.25,1.31,2)
        p.end()
        out[k]=shot('H01',(-436,-81,64),(-371,43,11),68,'按河西球场、河岸及桥头次序重做'+('错位双体、金色檐带与窄端窗。' if i==5 else '南侧洗晒面、北侧弧阳台和单列山墙窗。'),'未读到各自门牌，按连续屋顶次序辨认，阳台、空调与遮挡窗数估算。','A25 S25_1 W07')
    return out
