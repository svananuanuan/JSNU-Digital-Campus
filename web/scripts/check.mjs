import fs from 'node:fs'
import path from 'node:path'
import assert from 'node:assert/strict'
import crypto from 'node:crypto'
import {MeshoptDecoder as D} from 'meshoptimizer'
import validator from 'gltf-validator'
await D.ready
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'))
const data=f=>read('public/data/'+f+'.json')
const {files}=data('campus_manifest')
const db=new Map([...data('buildings'),...data('landmarks')].map(i=>[i.id,i]))
const placed=[...db.values()].filter(x=>x.status==='placed')
const source=read('reports/source.json'),roots=read('reports/roots.json')
const hash=source.sha256
assert.match(hash,/^[a-f0-9]{64}$/)
const checks=read('reports/public-sha256.json')
for(const [f,digest] of Object.entries(checks)){
 const bytes=fs.readFileSync('public/'+f)
 assert.ok(!bytes.subarray(0,48).toString().startsWith('version https://git-lfs.github.com'))
 assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),digest,f)
 if(f.endsWith('.ktx2'))assert.equal(bytes.subarray(0,12).toString('hex'),'ab4b5458203230bb0d0a1a0a')
 if(fs.existsSync('dist/index.html'))assert.ok(bytes.equals(fs.readFileSync('dist/'+f)),f)
}
assert.equal(files.length,65)
assert.equal(Object.keys(checks).filter(x=>x.endsWith('.ktx2')).length,17)
assert.equal(Object.keys(checks).filter(x=>x.startsWith('data/navigation/')).length,3)
assert.equal(data('places').filter(x=>['placed','viewpoint'].includes(x.status)).length,94)
assert.equal(db.size,102)
assert.equal(placed.length,91)
assert.equal([...db.values()].filter(r=>!r.position&&!r.models.length).length,10)
let maxPivotError=0,maxBoxError=0,normalError=0,normals=0,modules=0
let issues=[],warnings={},errorCodes={},errors=0
const seen=new Set(),levels=[new Set(),new Set(),new Set()]
const roles=new Set(),textures=new Set()
for(const f of files){
 const file='public/'+f.path,bytes=fs.readFileSync(file)
 assert.equal(bytes.length,f.bytes)
 assert.equal(bytes.readUInt32LE(0),0x46546c67)
 assert.equal(bytes.readUInt32LE(8),bytes.length)
 const j=bytes.readUInt32LE(12),g=JSON.parse(bytes.subarray(20,j+20))
 const bin=bytes.subarray(j+28)
 const decoded=Buffer.alloc(g.buffers[1].byteLength)
 for(const view of g.bufferViews){
  const x=view.extensions.EXT_meshopt_compression
  D.decodeGltfBuffer(decoded.subarray(view.byteOffset,view.byteOffset+view.byteLength),x.count,x.byteStride,bin.subarray(x.byteOffset,x.byteOffset+x.byteLength),x.mode,x.filter)
  delete view.extensions;view.buffer=0
 }
 const floats=i=>{
  const a=g.accessors[i],v=g.bufferViews[a.bufferView]
  return new Float32Array(decoded.buffer,decoded.byteOffset+v.byteOffset,a.count*3)
 }
 for(const m of g.materials||[])roles.add(m.name)
 for(const img of g.images||[]){
  const name=path.resolve(path.dirname(file),img.uri)
  assert.equal(fs.readFileSync(name).subarray(0,12).toString('hex'),'ab4b5458203230bb0d0a1a0a')
  textures.add(img.uri)
 }
 for(const ix of g.scenes[0].nodes){
  const node=g.nodes[ix],id=node.name,bld=node.extras.buildingId
  const min=[Infinity,Infinity,Infinity],max=min.map(x=>-x)
  if(bld){
   assert.equal(id,bld);assert.ok(db.get(id).models.includes(f.path));levels[f.lod].add(id)
  }
  if(f.kind==='collision'&&db.has(id))seen.add(id)
  for(const index of node.children){
   const child=g.nodes[index],p=g.meshes[child.mesh].primitives[0]
   const pos=floats(p.attributes.POSITION)
   const idx=g.accessors[p.indices],iv=g.bufferViews[idx.bufferView]
   const indices=new (idx.componentType===5123?Uint16Array:Uint32Array)(decoded.buffer,decoded.byteOffset+iv.byteOffset,idx.count)
   for(const n of indices)assert.ok(n<pos.length/3)
   const tr=child.extensions?.EXT_mesh_gpu_instancing?.attributes.TRANSLATION
   const origins=tr===undefined?[0,0,0]:floats(tr)
   if(tr!==undefined)modules+=origins.length/3
   if(bld&&f.lod===0){
    for(let k=0;k<3;k++){
     let lo=Infinity,hi=-Infinity
     for(let i=k;i<pos.length;i+=3){lo=Math.min(lo,pos[i]);hi=Math.max(hi,pos[i])}
     for(let i=k;i<origins.length;i+=3){min[k]=Math.min(min[k],lo+origins[i]);max[k]=Math.max(max[k],hi+origins[i])}
    }
   }
   if(f.kind==='collision')continue
   const a=g.accessors[p.attributes.NORMAL],v=g.bufferViews[a.bufferView]
   const n=new Int16Array(decoded.buffer,decoded.byteOffset+v.byteOffset,a.count*4)
   for(let i=0;i<n.length;i+=4)normalError=Math.max(normalError,Math.abs(Math.hypot(n[i],n[i+1],n[i+2])/32767-1))
   normals+=a.count
  }
  if(bld&&f.lod===0){
   const r=db.get(id),[x,y,z]=roots[id].xyz
   maxPivotError=Math.max(maxPivotError,Math.hypot(...r.position.map((v,i)=>v-[x,z,-y][i])))
   const error=Math.max(...[...min,...max].map((v,i)=>Math.abs(v-r.bbox.flat()[i])))
   if(error>.005)console.log(id,error)
   maxBoxError=Math.max(maxBoxError,error)
  }
 }
 // Validate decoded glTF so that the validator can inspect the data behind meshopt.
 g.buffers=[{byteLength:decoded.length,uri:'decoded.bin'}]
 for(const k of ['extensionsRequired','extensionsUsed']){
  g[k]=g[k].filter(x=>x!=='EXT_meshopt_compression')
  if(!g[k].length)delete g[k]
 }
 const report=await validator.validateString(JSON.stringify(g),{maxIssues:2000,externalResourceFunction:async u=>u==='decoded.bin'?decoded:fs.readFileSync(path.resolve(path.dirname(file),u))})
 errors+=report.issues.numErrors
 for(const m of report.issues.messages){
  if(m.severity===0)errorCodes[m.code]=(errorCodes[m.code]||0)+1; if(m.severity===0&&issues.length<7)issues.push([f.path,m])
  if(m.severity===1)warnings[m.code]=(warnings[m.code]||0)+1
 }
}
const veg=data('vegetation_instances')
let instances=0
for(const z of Object.values(veg.zones)){
 for(const [id,items] of Object.entries(read('public/'+z.path))){
  assert.ok(veg.prototypes[id])
  for(const row of items)assert.ok(row.slice(0,16).every(Number.isFinite)&&row[15]===1)
  instances+=items.length
 }
}
const result={sha256:hash,files:files.length,ids:levels.map(s=>s.size),collision:seen.size,uniqueRecords:db.size,instances,modules,normalError,normals,maxPivotError,maxBoxError,roles:[...roles],textureCount:textures.size,errors,errorCodes,warnings,issues}
console.log(result)
fs.writeFileSync('reports/validation.json',JSON.stringify(result,null,2))
assert.ok(levels.every(s=>s.size===placed.length))
assert.equal(seen.size,placed.length)
assert.equal(instances,source.plants)
assert.ok(normalError<0.001&&maxPivotError<0.001&&maxBoxError<0.005)
assert.equal(errors,0)


