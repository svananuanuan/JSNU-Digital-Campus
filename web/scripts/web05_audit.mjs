// Independent replay of serialized graph data and the routes after straightening.
import {ground as g,data,places} from './web05_ground.mjs'
import fs from 'node:fs'
import {build} from 'esbuild'
import {Vector3} from 'three'
await build({entryPoints:['src/routing.ts'],bundle:true,external:['three'],format:'esm',outfile:'.cache/routing.mjs'})
const {Network}=await import('../.cache/routing.mjs')
const graph=data('navigation/graph'),entries=data('navigation/entrances')
const net=new Network(graph,entries,data('navigation/map').junctions)
const ep=id=>({id,pos:new Vector3().fromArray(entries[id].position)})
const buildings=fs.readFileSync('.cache/buildings.bin')
const audit={nodes:graph.nodes.length,edges:graph.edges.length,failedEdges:[],failures:[],routes:{},bridges:{F23:0,F24:0},samples:0}
const xyz=graph.nodes.map(v=>new Vector3().fromArray(v))
for(const [i,j] of graph.edges){
 if(!g.trace(xyz[i],xyz[j])||!g.trace(xyz[j],xyz[i]))audit.failedEdges.push([i,j])
}
for(const {id} of places){
 const r=net.route(ep('F18'),ep(id),g)
 if(!r){audit.failures.push([id,'no route']);continue}
 const v=r.points[0].clone()
 let maxError=0
 for(let i=1;i<r.points.length;i++){
  const a=r.points[i-1],b=r.points[i],n=Math.ceil(a.distanceTo(b)/.25)
  if(!g.trace(a,b))audit.failures.push([id,'trace',i])
  for(let j=1;j<=n;j++){
   const x=a.x+(b.x-a.x)*j/n,z=a.z+(b.z-a.z)*j/n
   g.move(v,x-v.x,z-v.z)
   const y=g.height(x,z)
   audit.samples++
   if(g.bridge)audit.bridges[z<0?'F23':'F24']++
   if(buildings[Math.round((z+450)*2)*3800+Math.round((x+1700)*2)]){
    audit.failures.push([id,'building',x,z]);break
   }
   const error=Math.hypot(v.x-x,v.z-z,v.y-y)
   maxError=Math.max(maxError,error)
   if(!(error<.025)){audit.failures.push([id,'position',x,z,error]);break}
  }
 }
 audit.routes[id]={length:+r.length.toFixed(2),maxError:+maxError.toFixed(6)}
}
console.log(audit.nodes,audit.edges,audit.samples,audit.bridges,audit.failedEdges.slice(0,6),audit.failures.slice(0,8))
fs.writeFileSync('reports/web05/audit.json',JSON.stringify(audit,null,2))
if(audit.failedEdges.length||audit.failures.length)process.exitCode=1
