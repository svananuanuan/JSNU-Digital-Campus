import {ground as g,places,output,features} from './web05_ground.mjs'
import fs from 'node:fs'
import {Vector3} from 'three'
const nodes=[],edges=[],bins=new Map(),adj=[],entrances={},types=[]
const cell=(x,z)=>Math.floor(x/12)+4096*Math.floor(z/12)
function insert(v,type){
 const i=nodes.length,k=cell(v.x,v.z)
 if(!bins.has(k))bins.set(k,[])
 bins.get(k).push(i);nodes.push(v);types.push(type);adj.push([])
 return i
}
const footprints=fs.readFileSync('.cache/buildings.bin')
function clear(a,b,paved=false){
 const n=Math.ceil(a.distanceTo(b)*10)
 for(let i=0;i<=n;i++){
  const x=a.x+(b.x-a.x)*i/n,z=a.z+(b.z-a.z)*i/n
  if(footprints[Math.round((z+450)*2)*3800+Math.round((x+1700)*2)])return false
 }
 return g.trace(a,b,paved)&&g.trace(b,a,paved)
}
function link(i,j,type){
 const a=nodes[i],b=nodes[j]
 if(!clear(a,b,type!=='access'))return false
 edges.push([i,j,+a.distanceTo(b).toFixed(4),type])
 adj[i].push(j);adj[j].push(i)
 return true
}
const bridges=features.filter(f=>['F23','F24'].includes(f.id))
const samples=JSON.parse(fs.readFileSync('.cache/nodes05.json'))
// F13/F14 junction. Keep intermediate samples on the paved north side of the gate posts.
for(let x=-558;x< -544;x+=2)samples.unshift([x,358,2])
for(const [x,z,d] of samples){
 const y=g.height(x,z),v=new Vector3(x,y,z)
 if(!Number.isFinite(y)||!g.paved||!g.trace(v,v))continue
 const type=bridges.find(({xz:[[bx,bz]]})=>Math.abs(x-bx)<21&&Math.abs(z-bz)<8)?.id??(g.road?'road':d>7?'plaza':'path')
 const k=cell(x,z),i=insert(v,type)
 for(let u=-1;u<=1;u++)for(let w=-1;w<=1;w++)for(const j of bins.get(k+u+w*4096)||[]){
  if(i!==j&&v.distanceTo(nodes[j])<9.6)link(i,j,type)
 }
}
const n=nodes.length
function components(){
 const seen=Array(nodes.length).fill(-1),groups=[]
 for(let i=0;i<n;i++){
  if(seen[i]>=0)continue
  const ids=[i];seen[i]=groups.length
  for(const j of ids)for(const k of adj[j])if(seen[k]<0){seen[k]=groups.length;ids.push(k)}
  groups.push(ids)
 }
 return groups.sort((a,b)=>b.length-a.length)
}
// Join only adjacent paving edges across small mesh seams, never across water or walls.
for(let round=0;round<3;round++){
 const groups=components()
 const owner=new Map(groups.flatMap((ids,k)=>ids.map(i=>[i,k])))
 const joined=new Set()
 for(let i=0;i<n;i++){
  const a=nodes[i],k=cell(a.x,a.z)
  for(let u=-1;u<=1;u++)for(let w=-1;w<=1;w++)for(const j of bins.get(k+u+w*4096)||[]){
   if(owner.get(i)<=owner.get(j)||a.distanceTo(nodes[j])>6)continue
   const pair=owner.get(i)+':'+owner.get(j)
   if(!joined.has(pair)&&link(i,j,'access'))joined.add(pair)
  }
 }
}
const groups=components()
for(const group of groups.filter(a=>a.length>4)){
 const range=s=>[Math.min(...group.map(i=>nodes[i][s])),Math.max(...group.map(i=>nodes[i][s]))]
 console.log(group.length,range('x'),range('z'))
}
const main=groups[0]
for(const part of groups.slice(1,25)){
 let d=Infinity,pair
 for(const i of part)for(const j of main){
  const dist=nodes[i].distanceTo(nodes[j])
  if(dist<d){d=dist;pair=[nodes[i],nodes[j]]}
 }
 console.log(part.length,Math.round(d),pair.map(p=>[p.x,p.z]),g.trace(...pair))
}
for(const p of places){
 const v=new Vector3().fromArray(p.walkSpawn.position),i=insert(v,'entrance')
 const near=main.map(j=>[v.distanceTo(nodes[j]),j]).filter(([d])=>d<175).sort((a,b)=>a[0]-b[0])
 for(const [d,j] of near){
  if(!adj[i].length&&d>near[0][0]+15)break
  if(adj[i].length>=3||adj[i].length&&d>v.distanceTo(nodes[adj[i][0]])+5)break
  link(i,j,'access')
 }
 // Test a single bend around obstructions on the way to the nearest pavement.
 if(!adj[i].length&&near.length){
  const candidates=[]
  for(const [d,j] of near.slice(0,22)){
   const b=nodes[j]
   for(const t of [.25,.5,.75])for(let r=-40;r<=40;r+=4){
    const x=v.x+(b.x-v.x)*t+(b.z-v.z)*r/d,z=v.z+(b.z-v.z)*t-(b.x-v.x)*r/d
    const mid=new Vector3(x,g.height(x,z),z)
    if(Number.isFinite(mid.y))candidates.push([v.distanceTo(mid)+b.distanceTo(mid),mid,j])
   }
  }
  for(const [dist,mid,j] of candidates.sort((a,b)=>a[0]-b[0])){
   if(dist>180||!clear(v,mid)||!clear(mid,nodes[j]))continue
   const m=insert(mid,'access');link(i,m,'access');link(m,j,'access');break
  }
 }
 // The north spawn of H34A is behind the entire H34 row. Test the outside
 // of the measured collision bounds, without treating the access as a road.
 if(!adj[i].length&&p.id==='H34A'){
  const box=g.boxes.get(p.id)
  outer:for(const x0 of [box.min.x,box.max.x])for(let r=2;r<=17;r++){
   const x=x0+Math.sign(x0-v.x)*r
   for(let z=v.z;z<box.min.z-1;z+=2){
    const m=new Vector3(x,g.height(x,z),z)
    if(!Number.isFinite(m.y)||!clear(v,m))continue
    for(const [d,j] of near){
     const b=nodes[j]
     if(Math.abs(b.x-x)>4||!clear(m,b))continue
     const k=insert(m,'access');link(i,k,'access');link(k,j,'access');break outer
    }
   }
  }
 }
 if(!adj[i].length)console.log('NO',p.id,near[0])
 else if(v.distanceTo(nodes[adj[i][0]])>30)console.log('long',p.id,v.distanceTo(nodes[adj[i][0]]))
 entrances[p.id]={node:adj[i].length?i:null,position:v.toArray()}
}
const keep=components()[0].sort((a,b)=>a-b),idx=new Map(keep.map((v,i)=>[v,i]))
for(const e of Object.values(entrances))e.node=idx.get(e.node)??null
const graph={nodes:keep.map(i=>[nodes[i].x,+nodes[i].y.toFixed(5),nodes[i].z,types[i]]),
 edges:edges.filter(([a])=>idx.has(a)).map(([a,b,d,t])=>[idx.get(a),idx.get(b),d,t])}
console.log(graph.nodes.length,graph.edges.length)
output('graph',graph);output('entrances',entrances)
