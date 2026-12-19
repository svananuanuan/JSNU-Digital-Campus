// Read the same mesh buffers and vegetation as campus.prepare without a GPU.
import fs from 'node:fs'
import {MeshoptDecoder} from 'meshoptimizer'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {build} from 'esbuild'
export const data=name=>JSON.parse(fs.readFileSync('public/data/'+name+'.json'))
export const places=data('places').filter(p=>p.walkSpawn)
export const features=data('navigation_sources').features
export const output=(name,obj)=>fs.writeFileSync('public/data/navigation/'+name+'.json',JSON.stringify(obj))
await build({entryPoints:['src/ground.ts'],bundle:true,external:['three'],format:'esm',outfile:'.cache/ground05.mjs'})
const {Ground}=await import('../.cache/ground05.mjs')
const loader=new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
export const sources=[]
for(const f of data('campus_manifest').files){
 if(!(f.kind==='terrain'&&f.lod===0||f.kind==='collision'&&f.zone!=='campus'||f.kind!=='collision'&&(f.lod===null||f.lod===2&&['buildings','landmarks'].includes(f.kind))))continue
 const buf=fs.readFileSync('public/'+f.path)
 const length=buf.readUInt32LE(12),g=JSON.parse(buf.subarray(20,20+length))
 // Discard texture references only in this in-memory copy.
 if(g.materials)g.materials=g.materials.map(({name})=>({name}))
 buf.fill(32,20,20+length)
 buf.write(JSON.stringify(g),20,length)
 const {scene:root}=await loader.parseAsync(buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.length),'')
 sources.push({kind:f.kind,root})
}
const veg=data('vegetation_instances')
const plants=new Map(Object.entries(veg.zones).map(([k,v])=>[k,JSON.parse(fs.readFileSync('public/'+v.path))]))
globalThis.requestAnimationFrame=setImmediate
sources.sort((a,b)=>Number(b.kind==='terrain')-Number(a.kind==='terrain'))
export const ground=await new Ground(data('zones')).build(sources,plants,veg.prototypes)
if(process.argv.includes('--raster')){
 const w=3800,h=2700,layers={},ids=['']
 for(const {kind,role,p,ix} of ground.meshes){
  if(kind==='terrain')continue
  const building=['buildings','landmarks'].includes(kind)
  const key=building?'buildings':kind==='water'?'water':kind+'_'+role
  if(!building&&!['water','roads_road','landscape_grass','roads_stone','landscape_stone','roads_solid'].includes(key))continue
  const a=layers[key]??=Buffer.alloc(w*h)
  let value=1
  if(building){
   const id=[...ground.targets].find(([id,ms])=>ms.some(m=>m.geometry.attributes.position.array===p))[0]
   if(!ids.includes(id))ids.push(id)
   value=ids.indexOf(id)
  }
  for(let i=0;i<ix.length;i+=3){
   const [u,v,r]=[ix[i]*3,ix[i+1]*3,ix[i+2]*3].sort((a,b)=>p[a+2]-p[b+2])
   const x=k=>2*(p[k]+1700),z=k=>2*(p[k+2]+450)
   const at=(b,c,j)=>x(b)+(x(c)-x(b))*(j-z(b))/(z(c)-z(b))
   for(let j=Math.max(0,Math.ceil(z(u)));j<Math.min(z(r),h);j++){
    const s=at(u,r,j),t=j<z(v)?at(u,v,j):at(v,r,j)
    const lo=Math.max(0,Math.ceil(Math.min(s,t))),hi=Math.min(w,Math.ceil(Math.max(s,t)))
    if(hi>lo)a.fill(value,j*w+lo,j*w+hi)
   }
  }
 }
 for(const [key,a] of Object.entries(layers))fs.writeFileSync('.cache/'+key+'.bin',a)
 fs.writeFileSync('.cache/building_ids.json',JSON.stringify(ids))
 for(const p of places){
  const [x,y,z]=p.walkSpawn.position
  const i=Math.round((z+450)*2)*w+Math.round((x+1700)*2)
  if(!layers.roads_road[i])console.log(p.id,ground.clear(x,z),Object.keys(layers).filter(k=>layers[k][i]))
 }
}
