import type {Place} from './directory'
import {title} from './directory'
import type {Route} from './routing'
type Rings=number[][]
type Plan={green:Rings,water:Rings,roads:Rings,paths:Rings,plazas:Rings,buildings:Record<string,Rings>,bridges:{xz:number[],name:string}[]}
type Point={x:number,z:number}
type View=Point&{scale:number,rotation:number}
type State={focus:Point,walking:boolean,heading:number,route?:Route,category:string,selected?:Place}
export const view=():View=>({x:0,z:0,scale:1,rotation:0})
const blue='#3478F6',red='#E85D55',green='#22A06B'
function path(rings:Rings){
 const p=new Path2D()
 for(const ring of rings){
  p.moveTo(ring[0],ring[1])
  for(let i=2;i<ring.length;i+=2)p.lineTo(ring[i],ring[i+1])
  p.closePath()
 }
 return p
}
export function matches(p:Place,category:string){
 return !category||p.category===category||category==='校园地标'&&p.landmark
}
export class CampusMap{
 private layers:Path2D[]
 private buildings:Map<string,Path2D>
 private hits:{x:number,y:number,w:number,p:Place}[]=[]
 private places:Place[]
 constructor(private data:Plan,places:Place[]){
  this.layers=[data.green,data.water,data.plazas,data.paths,data.roads].map(path)
  this.buildings=new Map(Object.entries(data.buildings).map(([id,r])=>[id,path(r)]))
  const key=['F18','T02','L01','F06','L03','C01','T22','T23','dorm','T09','L04','C07','T40','H31','H38','H34A','H14','T14']
  const rank=(p:Place)=>key.includes(p.id)?key.indexOf(p.id):p.landmark?20:30
  this.places=[...places].sort((a,b)=>rank(a)-rank(b))
 }
 pick(canvas:HTMLCanvasElement,v:View,x:number,y:number){
  const hit=this.hits.find(h=>Math.abs(h.x-x)<h.w&&Math.abs(h.y-y)<12)
  if(hit)return hit.p
  const ctx=canvas.getContext('2d')!
  ctx.save();ctx.resetTransform()
  const p=this.places.find(p=>{
   const b=this.buildings.get(p.id)
   return b&&ctx.isPointInPath(b,(x-canvas.clientWidth/2)/v.scale+v.x,(y-canvas.clientHeight/2)/v.scale+v.z,'evenodd')
  })
  ctx.restore()
  return p
 }
 draw(canvas:HTMLCanvasElement,v:View,s:State,mini=false,quality=2){
  const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(mini?1+quality*.5:2,devicePixelRatio)
  if(!w||!h)return
  if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
   canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)
  }
  const c=canvas.getContext('2d')!,k=v.scale,rot=v.rotation
  const screen=(x:number,z:number)=>[w/2+k*((x-v.x)*Math.cos(rot)-(z-v.z)*Math.sin(rot)),h/2+k*((z-v.z)*Math.cos(rot)+(x-v.x)*Math.sin(rot))]
  c.setTransform(dpr,0,0,dpr,0,0)
  c.fillStyle='#e8f1e8';c.fillRect(0,0,w,h)
  c.save();c.translate(w/2,h/2);c.rotate(rot);c.scale(k,k);c.translate(-v.x,-v.z)
  c.lineJoin=c.lineCap='round'
  this.layers.forEach((p,i)=>{
   c.fillStyle=['#cce6ca','#94d1ed','#fffcf3','#fffef9','#fff'][i]
   c.strokeStyle=['#c4e0c2','#7dc0df','#dcded3','#d7dcd3','#c8d4ce'][i]
   c.lineWidth=(i===4?2.5:1.3)/k
   c.stroke(p);c.fill(p,'evenodd')
  })
  for(const {xz:[x,z]} of this.data.bridges){
   c.fillStyle='#fff';c.fillRect(x-20,z-4,40,8)
   c.fillStyle='#8ca4b2';for(const dz of [-5,4])c.fillRect(x-20,z+dz,40,1)
  }
  for(const p of this.places){
   const b=this.buildings.get(p.id)
   if(!b)continue
   const on=!mini&&(p===s.selected||s.category&&matches(p,s.category))
   c.save();c.translate(0,1.6/k);c.fillStyle='#b4c5cc';c.fill(b,'evenodd');c.restore()
   c.lineWidth=1/k;c.strokeStyle=on?blue:'#a6b9c5'
   c.fillStyle=on?'#a5cbff':p.landmark?'#f1dec1':'#d3dfe7'
   c.fill(b,'evenodd');c.stroke(b)
  }
  const route=s.route
  if(route){
   const line=new Path2D()
   route.points.forEach(({x,z},i)=>i?line.lineTo(x,z):line.moveTo(x,z))
   c.lineWidth=(mini?6:9)/k;c.strokeStyle='white';c.stroke(line)
   c.lineWidth=(mini?3.5:5.5)/k;c.strokeStyle=blue
   if(!route.access.size)c.stroke(line)
   else for(let i=1;i<route.points.length;i++){
    const a=route.points[i-1],b=route.points[i]
    c.setLineDash(route.access.has(i)?[7/k,9/k]:[])
    c.beginPath();c.moveTo(a.x,a.z);c.lineTo(b.x,b.z);c.stroke()
   }
  }
  c.restore()
  if(!mini)this.hits=[]
  const occupied:number[][]=[]
  c.textAlign='center';c.textBaseline='middle';c.lineJoin='round'
  function label(text:string,x:number,y:number,color:string,size:number){
   c.font='600 '+size+'px "Microsoft YaHei",sans-serif'
   const half=c.measureText(text).width/2+6
   if(x<half||x>w-half||y<12||y>h-12||occupied.some(([a,b,r])=>Math.abs(x-a)<half+r&&Math.abs(y-b)<size+11))return 0
   occupied.push([x,y,half])
   c.lineWidth=3.5;c.strokeStyle='#ffffffec';c.strokeText(text,x,y)
   c.fillStyle=color;c.fillText(text,x,y)
   return half
  }
  const [fx,fy]=screen(s.focus.x,s.focus.z)
  occupied.push([fx,fy,16])
  if(route)for(const p of [route.points[0],route.end.pos]){
   const [x,y]=screen(p.x,p.z);occupied.push([x,y,13])
  }
  if(!mini&&k>.48){
   for(const {xz:[a,b],name} of this.data.bridges){
    const [x,y]=screen(a,b);label(name,x,y-16,'#24769f',12)
   }
   const [x,y]=screen(-314,-40);label('玉 泉 河',x,y,'#21769f',13)
  }
  for(const [i,p] of this.places.entries()){
   if(mini&&i>=[8,16,28][quality])break
   if(!mini&&!matches(p,s.category))continue
   if((mini||!s.category)&&i>=18&&k<(mini?1.65:i<27?.89:1.2))continue
   const [a,,b]=p.position!,[x,y]=screen(a,b)
   const text=title(p).split(' · ')[0].replace('学生宿舍','宿舍 ')
   const half=label(text,x,y,p===s.selected?blue:i<18?'#24496a':'#456075',mini?10:i<18?14:12)
   if(half&&!mini)this.hits.push({x,y,w:half,p})
  }
  function pin(p:Point,color:string,symbol:string){
   let [x,y]=screen(p.x,p.z)
   if(mini){
    const r=Math.max(Math.abs(x-w/2)/(w/2-12),Math.abs(y-h/2)/(h/2-12),1)
    x=w/2+(x-w/2)/r;y=h/2+(y-h/2)/r
   }
   c.beginPath();c.arc(x,y,mini?7:13,0,Math.PI*2);c.fillStyle=color;c.fill()
   c.strokeStyle='#fff';c.lineWidth=2;c.stroke()
   if(!mini){c.font='bold 13px sans-serif';c.fillStyle='white';c.fillText(symbol,x,y)}
  }
  if(route){pin(route.points[0],green,'起');pin(route.end.pos,red,'终')}
  c.save();c.translate(fx,fy);c.rotate(s.heading+rot)
  const radius=s.walking?32:mini?65:91
  const gradient=c.createRadialGradient(0,0,0,0,0,radius)
  gradient.addColorStop(0,'#3478f687');gradient.addColorStop(1,'#3478f600')
  c.fillStyle=gradient;c.beginPath();c.moveTo(0,0);c.arc(0,0,radius,-2.22,-.92);c.fill()
  c.beginPath();c.moveTo(0,-13);c.lineTo(9,10);c.lineTo(0,6);c.lineTo(-9,10);c.closePath()
  c.fillStyle=blue;c.strokeStyle='white';c.lineWidth=3;c.stroke();c.fill();c.restore()
  if(mini){
   c.save();c.translate(16,16);c.rotate(rot);c.fillStyle='#234461';c.font='bold 11px sans-serif';c.fillText('N',0,0);c.restore()
  }else{
   const m=[1,2,5,10,20,50,100,200,500].filter(m=>m*k<100).at(-1)||1
   c.fillStyle='#375772';c.fillRect(w-26-m*k,h-20,m*k,2)
   c.font='12px sans-serif';c.fillText(m+' 米',w-26-m*k/2,h-31)
  }
 }
}
