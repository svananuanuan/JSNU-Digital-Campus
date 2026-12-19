import {Vector3 as V} from 'three'
import type {Ground} from './ground'
export type Endpoint={name:string,pos:V,id?:string,current?:boolean}
type Graph={nodes:[number,number,number,string][],edges:[number,number,number,string][]}
type Entrances=Record<string,{position:number[],node:number|null}>
type Link=[number,number]
const key=(x:number,z:number)=>Math.floor(x/20)+4096*Math.floor(z/20)
const distance=(p:V,q:V)=>p.distanceTo(q)
const angle=(a:V,b:V)=>Math.atan2(b.x-a.x,a.z-b.z)
const wrap=(r:number)=>Math.atan2(Math.sin(r),Math.cos(r))
class Heap{
 items:Link[]=[]
 push(i:number,f:number){
  let k=this.items.length
  while(k>0){
   const j=(k-1)>>1
   if(this.items[j][1]<=f)break
   this.items[k]=this.items[j];k=j
  }
  this.items[k]=[i,f]
 }
 pop(){
  const a=this.items,i=a[0][0],last=a.pop()!
  if(a.length){
   let k=0
   while(2*k+1<a.length){
    let j=2*k+1
    if(a[j+1]?.[1]<a[j][1])j++
    if(a[j][1]>=last[1])break
    a[k]=a[j];k=j
   }
   a[k]=last
  }
  return i
 }
}
export class Network{
 private points:V[]
 private adj:Link[][]
 private bins=new Map<number,number[]>()
 constructor(graph:Graph,private entrances:Entrances,private junctions:number[][]=[]){
  this.points=graph.nodes.map(([x,y,z,t],i)=>{
   const k=key(x,z)
   if(!this.bins.has(k))this.bins.set(k,[])
   if(t!=='access')this.bins.get(k)!.push(i)
   return new V(x,y,z)
  })
  this.adj=this.points.map(()=>[])
  for(const [i,j,d] of graph.edges){
   const cost=Math.max(distance(this.points[i],this.points[j]),d)
   this.adj[i].push([j,cost]);this.adj[j].push([i,cost])
  }
 }
 private links(e:Endpoint,g:Ground):Link[]{
  if(e.id){
   const i=this.entrances[e.id]?.node
   return i==null?[]:[[i,0]]
  }
  const p=e.pos,k=key(p.x,p.z),near:Link[]=[],valid:Link[]=[]
  for(let u=-3;u<=3;u++)for(let w=-3;w<=3;w++){
   for(const j of this.bins.get(k+u+4096*w)||[]){
    const d=p.distanceTo(this.points[j])
    if(d<56)near.push([j,d])
   }
  }
  for(const [i,d] of near.sort((a,b)=>a[1]-b[1]).slice(0,45)){
   if(valid.length&&(d>valid[0][1]+5||valid.length>=5))break
   const v=this.points[i]
   if(g.trace(p,v)&&g.trace(v,p))valid.push([i,d])
  }
  return valid
 }
 route(start:Endpoint,end:Endpoint,g:Ground){
  const starts=this.links(start,g),ends=new Map(this.links(end,g))
  if(!starts.length||!ends.size)return null
  const n=this.points.length,cost=new Float64Array(n).fill(Infinity)
  const parent=new Int32Array(n).fill(-1),visited=new Uint8Array(n),heap=new Heap()
  const add=(i:number,d:number,prev:number)=>{
   if(cost[i]<=d)return
   parent[i]=prev;cost[i]=d;heap.push(i,d+distance(this.points[i],end.pos))
  }
  for(const [i,d] of starts)add(i,d,-1)
  let best=Infinity,goal=-1
  while(heap.items.length&&heap.items[0][1]<best){
   const i=heap.pop()
   if(visited[i])continue
   visited[i]=1
   if(ends.has(i)&&cost[i]+ends.get(i)!<best){best=cost[i]+ends.get(i)!;goal=i}
   for(const [j,d] of this.adj[i])add(j,cost[i]+d,i)
  }
  if(goal<0)return null
  const raw=[end.pos]
  for(let i=goal;i!==-1;i=parent[i])raw.push(this.points[i])
  raw.push(start.pos);raw.reverse()
  // Only straighten on continuous, collision-tested paving close to the A* chain.
  const points=[start.pos],line=new V(),delta=new V()
  for(let i=0;i<raw.length-1;){
   let j=Math.min(i+10,raw.length-1)
   if(i===0&&j>2&&j===raw.length-1)j-=2
   for(;j>i+1;j--){
    line.subVectors(raw[j],raw[i]).normalize()
    let ok=true
    for(let k=i+1;k<j;k++){
     if(delta.subVectors(raw[k],raw[i]).cross(line).length()>2.6){ok=false;break}
    }
    if(ok&&g.trace(raw[i],raw[j],true))break
   }
   if(points.at(-1)!.distanceTo(raw[j])>.02)points.push(raw[j])
   i=j
  }
  if(points.length===1)points.push(end.pos)
  return new Route(points,end,g,this.junctions)
 }
}
export class Route{
 length=0
 progress=0
 remaining=0
 off=false
 arrived=false
 access=new Set<number>()
 junctions:number[]=[]
 turns:{at:number,dir:string}[]=[]
 marks=[0]
 constructor(public points:V[],public end:Endpoint,private g:Ground,junctions:number[][]){
  for(let i=1;i<points.length;i++){
   const a=points[i-1],b=points[i],n=Math.ceil(a.distanceTo(b)/.4)
   let prev=a,unpaved=0
   for(let j=1;j<=n;j++){
    const v=a.clone().lerp(b,j/n)
    v.y=g.height(v.x,v.z,prev.y)
    if(!g.paved)unpaved+=prev.distanceTo(v)
    this.length+=prev.distanceTo(v);prev=v
   }
   if(unpaved>1)this.access.add(i)
   for(const [x,z] of junctions){
    const dx=b.x-a.x,dz=b.z-a.z
    const t=((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz)
    if(t>=0&&t<=1&&Math.hypot(a.x+dx*t-x,a.z+dz*t-z)<8){
     const at=this.marks[i-1]+t*(this.length-this.marks[i-1])
     if(at>5)this.junctions.push(at)
    }
   }
   this.marks.push(this.length)
   if(i+1<points.length){
    const diff=wrap(angle(b,points[i+1])-angle(a,b))
    if(Math.abs(diff)>.63)this.turns.push({at:this.length,dir:diff>0?'right':'left'})
   }
  }
  this.junctions.sort((a,b)=>a-b)
  this.remaining=this.length
 }
 track(p:V){
  let min=Infinity,s=0
  const a=new V(),v=new V(),q=new V()
  for(let i=1;i<this.points.length;i++){
   const b=this.points[i-1]
   v.subVectors(this.points[i],b)
   const f=Math.max(0,Math.min(1,a.subVectors(p,b).dot(v)/(v.lengthSq()||1)))
   q.copy(b).addScaledVector(v,f)
   const d=q.distanceTo(p)
   if(d>=min||d>10)continue
   q.y=this.g.height(q.x,q.z)
   if(!Number.isFinite(q.y)||!this.g.trace(p,q))continue
   min=d;s=this.marks[i-1]+f*(this.marks[i]-this.marks[i-1])
  }
  this.off=min>9
  if(this.off)return
  this.progress=s
  this.remaining=Math.max(0,this.length-s)+min
  this.arrived=this.remaining<4&&distance(p,this.end.pos)<3.5&&this.g.trace(p,this.end.pos)
 }
 get next(){return this.turns.find(t=>t.at>this.progress+1)}
}
