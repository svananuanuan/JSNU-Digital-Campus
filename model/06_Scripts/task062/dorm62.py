from core62 import *
# Tangent plane from four overlapping S24 frames, checked with the GIS blue location markers.
# Four different courts. Coordinates below are exterior face positions in the common plane.
def apply():
    eye=(-717.5,-409,52);ang=-11.9;O=mtx(*eye[:2],0,ang);out={}
    for i in range(17,29):start('H'+str(i))
    def panel(k,label):
        return Part('H'+str(k),label,ref+' · GIS '+str(k)+' / M06',O@mtx(0,0,base))
    def wing(k,x1,x2,y1,y2,groups,stair,ducts,head,front,backstep,short=False):
        w=x2-x1;d=y2-y1;x=(x1+x2)/2;y=(y1+y2)/2
        p=panel(k,'屋身与坡地基座');B=p.box
        B(x,y,-1.42,w,d,3.04,gr);B(x,y,9.46,w-.5,d-1.92,18.72,sg)
        B(x,y,18.95,w,d,.26,roof);p.end(True)
        p=panel(k,'错台长窗与端部楼梯窗');B=p.box
        for side in [front,-front]:
            p.at(x,y+side*d/2,0 if side<0 else 180)
            sections=groups if side==front else list(reversed(groups))
            a=-w/2;unit=w/sum(sections)
            for i,n in enumerate(sections):
                length=unit*n;u=a+length/2
                inset=0 if side==front else (backstep if i%2==0 else .06)
                if side==front and i in stair:
                    B(u,-.23,9.49,length,1.64,18.97,sg)
                    for j in range(6):p.window(u,-1.09,1.82+j*3.12,1.17,1.36,2,al,blue)
                    B(u,-.27,19.18,length,1.78,.58,sg)
                else:
                    # Window strips are recessed behind a continuous spandrel at each storey.
                    frame=al if side==front else sg
                    for j in range(6):
                        z=.1+j*3.12
                        B(u,inset+.1,z+.55,length,.46,1.1,sg)
                        B(u,inset+.1,z+2.96,length,.46,.32,sg)
                        p.window(u,inset+.042,z+1.95,length-.32,1.7,n,frame,[blue,glass[3],blue,blue,glass[2]][(i*7+j+k)%5])
                        if side==front and j and i not in (0,len(groups)-1):
                            for end in ([-1,1] if n>=8 else [-1]):
                                cx=u+end*(length/2-.77)
                                B(cx,inset-.32,z+.62,.8,.44,.57,al)
                                p.pipe((cx,inset-.55,z+.62),(cx,inset-.57,z+.62),.21,dk,10)
                    for v in [u-length/2+.09,u+length/2-.09]:B(v,.41,9.45,.18,1.28,18.71,sg)
                    B(u,inset+.07,19.1,length,.31,.9,sg)
                a+=length
        p.at(x+head*w/2,y,head*90)
        B(0,.102,9.47,d,.24,18.93,sg)
        B(0,-.023,.86,d,.047,1.66,gr)
        for j in range(1,6):
            z=1.7+j*3.12
            p.window(0,-.133,z,1.42,1.51,2,al,blue)
            B(0,-.31,z+.89,1.93,.59,.099,ash)
            B(0,-.052,z-1.42,d-.06,.073,.041,ash)
        if short:
            u=(-1 if k in (19,26) else 1)*(d/2-1.46)
            B(u,-.083,4.47,.75,.11,.59,coal);p.sign(str(k),u,-.163,4.47,.51,.31,al)
        B(0,.09,19.21,d,.22,.68,sg);p.end()
        p=panel(k,'分区平屋顶与排气座');B=p.box
        B(x-head*(w/2-.12),y,19.23,.24,d,.61,sg)
        B(x,y,19.15,w-.23,.13,.149,ss)
        for a in ducts:
            B(x,y+a,19.144,w-.31,.071,.075,ss)
            for i in range(round(w/3.9)):
                q=x1+1.77+i*3.9
                B(q,y+a,19.23,.33,.33,.32,ash);B(q,y+a,19.45,.47,.47,.13,al)
        if k in [20,23,17]:
            B(x-head*w*.31,y-.59,20.07,2.74,2.52,2,sg)
            B(x-head*w*.31,y-.59,21.13,2.94,2.7,.12,ash)
        p.end()
    def link(k,mid,width,lo,hi,n,hw):
        q=panel(k,'院底横向合建翼');B=q.box;l=hi-lo
        B(mid,(lo+hi)/2,7.66,width-.62,l,21.94,sg)
        B(mid,(lo+hi)/2,18.8,width,l,.36,roof)
        for side in (-1,1):
            q.at(mid+side*width/2,(hi+lo)/2,side*90)
            q.bays(0,0,l,n,.09,6,3.12,hw,1.63,2,sg,al,blue)
            B(0,.113,19.05,l,.23,.87,sg)
        q.end(True)
    def hall(k,xx,ys,yl,head,breadth,offset,steps):
        # Low glazed gallery. The front edge is rounded at the joint with the numbered gable.
        p=panel(k,'圆角门厅、内院连廊与宽阶');B=p.box
        p.at(xx,(ys+yl)/2,head*90)
        l=abs(yl-ys);h=l/2;side=head*(1 if ys>yl else -1)
        u=side*(h-2.55)
        B(0,breadth/2-.35,1.49,l-4.94,breadth,5.39,sg)
        B(-side*(h-1.24),breadth/2-.35,1.49,2.56,breadth,5.39,sg)
        B(side*(h-1.26),breadth*.68,1.51,2.53,breadth*.61,5.35,sg)
        B(0,breadth/2-.36,4.23,l-5.06,breadth,.18,ash)
        p.pipe((u,2.12,-1.15),(u,2.12,4.29),2.51,sg,24)
        B(0,breadth/2-.37,4.29,l-5.06,.09,.079,ss)
        for x in [-1,1]:
            a=x*(h/2+1.33)
            p.window(a,-.473,2.24,h-7.31,1.99,max(3,int(h-7)),al,blue)
        B(offset,-.44,2.37,8.94,.52,4.16,al);p.window(offset,-.763,2.02,7.69,3.11,8,ss,glass[3])
        B(offset,-1.31,3.86,10.7,2.66,.26,al);p.steps(offset,-.78,.49,9.38,steps)
        B(0,-.351,4.32,l-5.11,.155,.38,al);p.end()
    # Per-wing strip subdivisions, set-backs and roof equipment from each view
    for i,(base,keys) in enumerate([(12.55,(17,18,19)),(7.94,(20,21,22)),(8.22,(28,27,26)),(10.11,(25,24,23))]):
        ref='S24_'+str(i+1)
        if i==0:
            wing(17,-88,-12,52,71,[5,9,9,9,9,9,9,9,9,9,9,5],[],[-1.7,2.4],1,-1,.57)
            wing(19,-85,-36,12,31,[5,9,9,9,9,9,7],[],[-1.9,1.9],1,-1,.69,True)
            link(18,-81.7,12.5,31,52,4,1.65);hall(19,-36,21.6,52,1,5.73,.4,5)
        elif i==1:
            wing(20,7.8,90,55.8,76,[5,9,9,9,9,9,9,9,9,9,9,9,5],[],[-2.2,1.8],-1,-1,.39)
            wing(22,32,86.6,12,33.6,[5,9,9,9,9,9,9,5],[],[-4.1,-.78,2.15],-1,1,.47,True)
            link(21,83.2,13.51,33.6,55.8,4,1.53);hall(22,32,22.8,55.8,-1,6.5,-.56,3)
        elif i==2:
            wing(28,13.9,89,-74,-54,[6,9,4,9,9,9,9,9,4,9,9,5],[2,8],[-2.5,1.21],-1,1,.36)
            wing(26,33.7,86,-34,-12.7,[6,8,9,9,9,9,8,4],[],[-2.45,1.32],-1,-1,.56,True)
            link(27,81,12.34,-54,-34,3,1.8);hall(26,33.7,-23.42,-54,-1,5.31,.54,5)
        else:
            wing(25,-92,-16,-70,-51,[5,9,9,4,9,9,9,9,9,9,9,5],[3],[-2,1.66],1,1,.54)
            wing(23,-90,-38.1,-35,-13.8,[5,9,9,9,9,9,9,5],[],[-2.85,.21,2.71],1,1,.83,True)
            link(24,-86,12,-51,-35,3,1.52);hall(23,-38.1,-24.2,-51,1,6.4,-.36,4)
        a=radians(138.7-90*i+ang)
        for j,k in enumerate(keys):
            out['H'+str(k)]=shot(ref,eye,(-717.5+50*cos(a),-409+50*sin(a),19),99.2,
                ['长翼改连续绿窗、窗间机位、折进屋顶和端侧窄窗','将原候选体修正为连接两翼的横楼，按院内可见独立窗设开间','按门牌所在山墙重做单列雨篷窗、平顶、首层圆角连接厅和台阶'][j],
                ['蓝点与长翼对应。外侧受遮挡，分窗、机位和屋面构件数量为估计','横翼分号据校图蓝点。被遮挡较多，仅作组团形体修订，不计独立重建','山墙与入口可见，长边开间和坡地接缝估算，低厅为组团共用'][j], 'S24_5 H17 W03')
    return out
