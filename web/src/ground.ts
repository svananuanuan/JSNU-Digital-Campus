import {Box3,Group,Mesh,Vector3,Raycaster,MathUtils} from 'three'
import {scenes} from './places.js'

const {min,max,abs,floor}=Math
export const radius=.30, eyeHeight=1.65
const step=.34, size=6, stride=2**21
const cell=(x:number,z:number)=>floor(x/size)+floor(z/size)*4096
const clamp=(n:number)=>MathUtils.clamp(n,0,1)
type Layer='terrain'|'roads'|'landscape'|'water'|'buildings'|'landmarks'|'collision'
type Source={kind:Layer,root:Group}
type Zone={boundary:number[][]}
type Face={p:ArrayLike<number>,ix:ArrayLike<number>,kind:Layer,role:string}
type Bin={faces:number[],walls:number[],trees:number[]}
type Plants=Map<string,Record<string,number[][]>>
type Prototypes=Record<string,{name:string,branch:boolean}>
// Outdoor approach points and view targets in the existing Three.js metre frame.
const approaches:Record<string,number[]>={
 F18:[32,-2,60,-2], T02:[-7,0], F26:[-185,-24,-202,-28], L01:[-13,-58], T09:[-165,-62],
 L03:[-393,149], L04:[-422,281], F17:[-337,56,-350,116], T22:[-215,174],
 T23:[-245,281], F06:[-908,241,-905,190], C01:[-427,43], dorm:[-397,-62,-374,-84]
}
export class Ground {
 private bins=new Map<number,Bin>()
 private meshes:Face[]=[]
 private boxes=new Map<string,Box3>()
 private targets=new Map<string,Mesh[]>()
 private ray=new Raycaster()
 private dir=new Vector3()
 private zones:Zone[]
 private candidate=new Vector3()
 private staticHeight=NaN
 paved=false
 road=false
 bridge=false
 treeCount=0
 constructor(zones:Zone[]){this.zones=zones}
 private bin(key:number){
  let b=this.bins.get(key)
  if(!b)this.bins.set(key,b={faces:[],walls:[],trees:[]})
  return b
 }
 async build(sources:Source[],vegetation:Plants,types:Prototypes){
  let last=performance.now()
  for(const {kind,root} of sources){
   if(kind==='collision'){
    for(const obj of root.children)this.boxes.set(obj.userData.assetId,new Box3().setFromObject(obj))
   }else{
    root.updateMatrixWorld()
    root.traverse(obj=>{
     if(!(obj instanceof Mesh))return
     const id=obj.userData.buildingId
     if(id){
      if(!this.targets.has(id))this.targets.set(id,[])
      this.targets.get(id)!.push(obj)
     }
     this.index({kind,role:obj.material.name,p:obj.geometry.attributes.position.array,ix:obj.geometry.index!.array})
    })
   }
   if(performance.now()-last>13){
    await new Promise(requestAnimationFrame)
    last=performance.now()
   }
  }
  if(!this.boxes.size||this.boxes.size!==this.targets.size||[...this.boxes.keys()].some(id=>!this.targets.has(id)))throw Error('建筑碰撞数据不完整')
  for(const items of vegetation.values())for(const [id,rows] of Object.entries(items)){
   const proto=types[id]
   if(proto.branch||!/乔木|垂枝树|林冠|常绿冠/.test(proto.name))continue
   for(const m of rows){
    const x=m[12],z=m[14],r=MathUtils.clamp((proto.name.includes('小乔木') ? .095 : .155)*Math.hypot(m[0],m[2]),.065,.34)
    for(let i=floor((x-r-radius)/size);i<=floor((x+r+radius)/size);i++)
     for(let j=floor((z-r-radius)/size);j<=floor((z+r+radius)/size);j++)
      this.bin(i+j*4096).trees.push(x,z,r,m[13])
    this.treeCount++
   }
  }
  return this
 }
 // Keep offsets into cached indexed GLB buffers. Only near-vertical faces
 // participate in wall tests. A padded grid includes both sides of a seam.
 private index(mesh:Face){
  const {p,ix,kind}=mesh,base=this.meshes.length*stride
  this.meshes.push(mesh)
  if(ix.length>=stride)throw Error('网格索引超出范围')
  const solid=kind!=='terrain'&&kind!=='water'
  for(let i=0;i<ix.length;i+=3){
   const a=ix[i]*3,b=ix[i+1]*3,c=ix[i+2]*3
   const x=p[a],y=p[a+1],z=p[a+2],u=p[b]-x,v=p[b+1]-y,w=p[b+2]-z,h=p[c]-x,k=p[c+1]-y,l=p[c+2]-z
   const ny=w*h-u*l,nx=v*l-w*k,nz=u*k-v*h
   const walk=ny*ny>1e-14&&(kind==='terrain'||ny*ny>1.35*(nx*nx+nz*nz))
   const wall=solid&&!walk&&max(0,v,k)-min(0,v,k)>.018&&nx*nx+nz*nz>1e-12
   if(!wall&&!walk)continue
   const r=wall?radius+.001:0
   const left=floor((x+min(0,u,h)-r)/size),right=floor((x+max(0,u,h)+r)/size)
   const top=floor((z+min(0,w,l)-r)/size),bottom=floor((z+max(0,w,l)+r)/size)
   for(let j=top;j<=bottom;j++)for(let n=left;n<=right;n++){
    const bin=this.bin(n+j*4096)
    ;(wall?bin.walls:bin.faces).push(base+i)
   }
  }
 }
 // Zone outlines omit the banks and a few connecting roads. Include a
 // 30 m verge to join them, with the terrain mesh as the hard outer bound.
 inside(x:number,z:number){
  for(const zone of this.zones){
   const line=zone.boundary
   let odd=false
   for(let i=1;i<line.length;i++){
    const a=line[i-1],b=line[i],dx=b[0]-a[0],dz=b[1]-a[1],u=x-a[0],v=z-a[1]
    if((a[1]>z)!==(b[1]>z)&&u<dx*v/dz)odd=!odd
    const t=clamp((u*dx+v*dz)/(dx*dx+dz*dz||1))
    if((u-dx*t)**2+(v-dz*t)**2<900)return true
   }
   if(odd)return true
  }
  return false
 }
 height(x:number,z:number,prev=NaN){
  const bucket=this.bins.get(cell(x,z))
  if(!bucket||!this.inside(x,z))return NaN
  let surface=-Infinity,stone=-Infinity,land=-Infinity,paving=-Infinity,water=-Infinity,top=-Infinity
  const cap=Number.isFinite(prev)?prev+step:Infinity
  for(const key of bucket.faces){
   const {p,ix,kind,role}=this.meshes[floor(key/stride)]
   const i=key%stride,a=ix[i]*3,b=ix[i+1]*3,c=ix[i+2]*3
   const rx=x-p[a],rz=z-p[a+2],u=p[b]-p[a],v=p[b+2]-p[a+2],s=p[c]-p[a],t=p[c+2]-p[a+2]
   const d=u*t-v*s,h=(rx*t-rz*s)/d,k=(rz*u-rx*v)/d
   if(h<-.000001||k<-.000001||h+k>1.000001)continue
   const y=p[a+1]+h*(p[b+1]-p[a+1])+k*(p[c+1]-p[a+1])
   if(role==='stone'&&(kind==='roads'||kind==='landscape'))stone=max(stone,y)
   if(kind==='terrain')land=max(land,y)
   else if(kind==='water')water=max(water,y)
   else if(kind==='roads'&&role==='road')paving=max(paving,y)
   else{
    if(y<=max(land,paving)+.52)surface=max(surface,y)
    if(y<=cap)top=max(top,y)
   }
  }
  if(!Number.isFinite(land))return NaN
  this.bridge=water>-Infinity&&paving>water+.4&&(abs(z-56)<8||abs(z+144.2)<8)
  if(water>-Infinity&&!this.bridge)return NaN
  this.road=paving>land-.05
  this.paved=this.road||stone>=land-.15&&stone<=max(land,paving)+.52
  this.staticHeight=max(land,paving,surface)
  return Number.isFinite(prev)?max(land,paving,top):this.staticHeight
 }
 // Reject a navigation segment on the first collision. Unlike manual motion,
 // a route may never slide along a wall or snap to a different elevation.
 trace(a:Vector3,b:Vector3,paved=false){
  const n=Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.z-a.z)/.065))
  let prev=a.y
  for(let i=0;i<=n;i++){
   const x=a.x+(b.x-a.x)*i/n,z=a.z+(b.z-a.z)*i/n
   const y=this.height(x,z,prev)
   if(!Number.isFinite(y)||abs(y-prev)>step||abs(y-this.staticHeight)>.02||paved&&!this.paved||this.resolve(this.candidate.set(x,y,z)))return false
   prev=y
  }
  return abs(prev-b.y)<.025
 }
 private push(x:number,z:number,r:number,out:Vector3){
  const dx=out.x-x,dz=out.z-z,d2=dx*dx+dz*dz
  if(d2>=r*r)return false
  if(d2<1e-12){out.x=NaN;return true}
  const f=(r+.00001)/Math.sqrt(d2)
  out.x=x+dx*f;out.z=z+dz*f
  return true
 }
 private resolve(out:Vector3){
  const bin=this.bins.get(cell(out.x,out.z))
  if(!bin)return false
  let touched=false
  const y=out.y
  for(let i=0;i<bin.trees.length;i+=4){
   const a=bin.trees
   if(y+1.75>a[i+3]&&y<a[i+3]+6)touched=this.push(a[i],a[i+1],radius+a[i+2],out)||touched
  }
  for(const key of bin.walls){
   const {p,ix}=this.meshes[floor(key/stride)]
   const i=key%stride
   let a=ix[i]*3,b=ix[i+1]*3,c=ix[i+2]*3
   if(max(p[a+1],p[b+1],p[c+1])<=y+step||min(p[a+1],p[b+1],p[c+1])>y+1.78)continue
   if(out.x<min(p[a],p[b],p[c])-radius||out.x>max(p[a],p[b],p[c])+radius||
      out.z<min(p[a+2],p[b+2],p[c+2])-radius||out.z>max(p[a+2],p[b+2],p[c+2])+radius)continue
   const ab=(p[a]-p[b])**2+(p[a+2]-p[b+2])**2
   const ac=(p[a]-p[c])**2+(p[a+2]-p[c+2])**2,bc=(p[b]-p[c])**2+(p[b+2]-p[c+2])**2
   if(ac>ab&&ac>=bc)b=c
   else if(bc>ab)a=c
   const dx=p[b]-p[a],dz=p[b+2]-p[a+2]
   const t=clamp(((out.x-p[a])*dx+(out.z-p[a+2])*dz)/(dx*dx+dz*dz||1))
   touched=this.push(p[a]+dx*t,p[a+2]+dz*t,radius,out)||touched
  }
  return touched
 }
 private advance(pos:Vector3,dx:number,dz:number){
  const next=this.candidate.set(pos.x+dx,pos.y,pos.z+dz)
  for(let i=0;i<4;i++){
   if(!this.resolve(next))break
   if(i===3)return false
  }
  if((next.x-pos.x)**2+(next.z-pos.z)**2>dx*dx+dz*dz+.00001)return false
  const y=this.height(next.x,next.z,pos.y)
  if(!Number.isFinite(y)||abs(y-pos.y)>step)return false
  pos.set(next.x,y,next.z)
  return true
 }
 move(pos:Vector3,dx:number,dz:number){
  const count=Math.ceil(Math.hypot(dx,dz)/.065)
  for(let i=0;i<count;i++){
   if(!this.advance(pos,dx/count,dz/count)&&dx&&dz){
    if(!this.advance(pos,dx/count,0))this.advance(pos,0,dz/count)
   }
  }
 }
 clear(x:number,z:number){
  const y=this.height(x,z)
  if(!Number.isFinite(y))return false
  for(const b of this.boxes.values()){
   if(x>b.min.x-.45&&x<b.max.x+.45&&z>b.min.z-.45&&z<b.max.z+.45)return false
  }
  for(let j=0;j<=8;j++){
   const t=j*Math.PI/4,r=j ? .85 : 0,u=x+r*Math.cos(t),v=z+r*Math.sin(t)
   const h=this.height(u,v,y)
   if(!Number.isFinite(h)||abs(h-y)>step||this.resolve(this.candidate.set(u,h,v)))return false
  }
  return true
 }
 spawn(id:string|undefined,center:Vector3,heading:number,first:boolean){
  const key=id||(first?'F18':'')
  const approach=approaches[key]??[center.x,center.z]
  const target=scenes.find(s=>s.id===key)?.pose[1] as number[]|undefined
  let best:Vector3|undefined,score=Infinity
  for(let r=0;r<=120&&r<=score;r+=1.25){
   const n=max(1,Math.ceil(r*4))
   for(let i=0;i<n;i++){
    const x=approach[0]+r*Math.cos(i*2*Math.PI/n),z=approach[1]+r*Math.sin(i*2*Math.PI/n)
    const y=this.height(x,z),cost=r+(this.road?0:key?15:6)
    if(cost>=score||!Number.isFinite(y)||!this.clear(x,z))continue
    best=new Vector3(x,y,z);score=cost
   }
  }
  if(!best)throw Error('附近没有安全落脚点，请在景点面板选择入口')
  const yaw=first&&!id?Math.PI/2:target?Math.atan2(best.x-(approach[2]??target[0]),best.z-(approach[3]??target[2])):heading
  let pitch=({T02:.32,L03:.23,T09:.38,F18:0,F17:.01,F26:.23} as Record<string,number>)[id||'']??(id ? .13 : .025)
  if(id&&this.boxes.has(id)){
   // Thin sculptures and arcades have gaps. Check the sight line against the
   // actual triangles so the initial reticle does not label a building behind.
   const origin=best.clone();origin.y+=eyeHeight
   const dir=new Vector3()
   for(let i=0;i<20;i++){
    const angle=pitch+(i%2?-1:1)*Math.ceil(i/2)*.035
    dir.set(-Math.sin(yaw)*Math.cos(angle),Math.sin(angle),-Math.cos(yaw)*Math.cos(angle))
    if(this.look(origin,dir)===id){pitch=angle;break}
   }
  }
  return {pos:best,yaw,pitch}
 }
 // Only intersect nearby buildings whose WEB01 proxy intersects the view ray.
 look(origin:Vector3,direction:Vector3){
  this.ray.set(origin,direction)
  this.ray.far=65
  let hit:string|undefined
  for(const [id,box] of this.boxes){
   if(box.distanceToPoint(origin)>this.ray.far||!this.ray.ray.intersectBox(box,this.dir))continue
   const face=this.ray.intersectObjects(this.targets.get(id)!,false)[0]
   if(face){hit=id;this.ray.far=face.distance}
  }
  return hit
 }
}
