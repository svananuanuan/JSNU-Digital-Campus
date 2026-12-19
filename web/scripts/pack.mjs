import fs from 'node:fs'
import path from 'node:path'
import { MeshoptEncoder as E } from 'meshoptimizer'
await E.ready
const read=f=>JSON.parse(fs.readFileSync(f,'utf8'))
const write=(f,o)=>fs.writeFileSync(f,JSON.stringify(o,null,2))
const align=n=>(n+3)&~3
function bounds(a){
 const min=[Infinity,Infinity,Infinity], max=min.map(n=>-n)
 for(let i=0;i<a.length;i++){
  const k=i%3
  min[k]=Math.min(min[k],a[i]);max[k]=Math.max(max[k],a[i])
 }
 return {min,max}
}
function pack(name){
 const meta=read('.cache/'+name)
 const source=fs.readFileSync('.cache/'+name.replace('.part','.bin'))
 const buffer=source.buffer.slice(source.byteOffset,source.byteOffset+source.length)
 const ext='EXT_meshopt_compression',gpu='EXT_mesh_gpu_instancing',basis='KHR_texture_basisu'
 const g={asset:{version:'2.0',generator:'Cloud JSNU WEB01'},scene:0,scenes:[{nodes:[]}],nodes:[],meshes:[],accessors:[],bufferViews:[],materials:[]}
 let length=0,virtual=0,triangles=0,drawn=0
 const chunks=[],extensions=new Set([ext]),textures=new Map(),ids=new Map()
 function accessor(a,count,type,componentType,extra={},mode='ATTRIBUTES'){
  let filter='NONE'
  if(componentType===5126&&type!=='VEC4'){
   // Signed fixed-point mantissas in the EXT_meshopt EXPONENTIAL filter.
   const exponent=type==='VEC2'?-10:-11
   const packed=new Int32Array(a.length)
   for(let i=0;i<a.length;i++){
    const n=Math.round(a[i]*2**(-exponent))
    if(Math.abs(n)>=8388608)throw Error('overflow '+a[i])
    packed[i]=(exponent<<24)|(n&0xffffff)
   }
   a=packed;filter='EXPONENTIAL'
  }else if(componentType===5122)filter='OCTAHEDRAL'
  const stride=a.byteLength/count
  const bytes=E.encodeGltfBuffer(new Uint8Array(a.buffer,a.byteOffset,a.byteLength),count,stride,mode)
  const v={buffer:1,byteOffset:virtual,byteLength:a.byteLength,extensions:{[ext]:{buffer:0,byteOffset:length,byteLength:bytes.length,byteStride:stride,count,mode,filter}}}
  if(mode==='ATTRIBUTES')v.byteStride=stride
  const idx=g.bufferViews.push(v)-1
  chunks.push(bytes,Buffer.alloc(align(bytes.length)-bytes.length))
  length+=align(bytes.length);virtual+=align(a.byteLength)
  return g.accessors.push({bufferView:idx,componentType,count,type,...extra})-1
 }
 function tex(file){
  if(!textures.has(file)){
   extensions.add(basis);g.textures??=[];g.images??=[]
   const source=g.images.push({uri:'../../textures/'+file+'.ktx2'})-1
   textures.set(file,g.textures.push({extensions:{[basis]:{source}}})-1)
  }
  return {index:textures.get(file)}
 }
 function material(role){
  let i=g.materials.findIndex(m=>m.name===role)
  if(i>=0)return i
  const p={metallicFactor:0,roughnessFactor:0.76}
  const m={name:role,pbrMetallicRoughness:p,doubleSided:true,extras:{shaderRole:role}}
  if(['terrain','water','grass','road','stone','brick'].includes(role)){
   p.baseColorTexture=tex(role+'_EMIT')
   p.metallicRoughnessTexture=tex(role+'_ORM');p.roughnessFactor=1
   if(role==='terrain')m.occlusionTexture=tex('terrain_ORM')
   else m.normalTexture={...tex(role+'_NORMAL'),scale:role==='water'?3.8:0.7}

  }
  if(role==='glass'||role==='water'){
   m.alphaMode='BLEND'
   p.baseColorFactor=[1,1,1,role==='water'?0.91:0.82]
   if(role==='glass'){p.roughnessFactor=.17;p.metallicFactor=.12;m.extras.nightEmission=[1,.64,.32]}
  }
  if(role==='metal'){p.metallicFactor=.54;p.roughnessFactor=.33}
  if(role==='night'){m.emissiveFactor=[0,0,0];m.extras.nightEmission=[1,.65,.34];p.roughnessFactor=.27}
  if(['vegetation','foliage'].includes(role))p.roughnessFactor=.86
  return g.materials.push(m)-1
 }
 for(const b of meta.nodes){
  const {id,material:role,offset,width,count,indices,instances}=b
  const source=new Float32Array(buffer,offset,width*count)
  const index=new Uint32Array(buffer,offset+source.byteLength,indices)
  const [remap,N]=E.reorderMesh(index,true,true)
  const pos=new Float32Array(N*3),normal=new Float32Array(N*4),color=new Uint8Array(N*4),uv=new Float32Array(N*2)
  for(let i=0;i<count;i++){
   const k=remap[i],j=i*width
   if(k>=N)continue
   for(let a=0;a<3;a++){pos[3*k+a]=Math.round(source[j+a]*2048)/2048;normal[4*k+a]=source[j+3+a];color[4*k+a]=source[j+6+a]}
   color[4*k+3]=255
   if(width===11){uv[2*k]=source[j+9];uv[2*k+1]=source[j+10]}
  }
  const attributes={POSITION:accessor(pos,N,'VEC3',5126,bounds(pos))}
  const prim={attributes,indices:accessor(N<65535?new Uint16Array(index):index,indices,'SCALAR',N<65535?5123:5125,{},'TRIANGLES')}
  if(width>3){
   extensions.add('KHR_mesh_quantization');attributes.NORMAL=accessor(E.encodeFilterOct(normal,N,8,12),N,'VEC3',5122,{normalized:true})
   attributes.COLOR_0=accessor(color,N,'VEC4',5121,{normalized:true})
   if(width===11)attributes.TEXCOORD_0=accessor(uv,N,'VEC2',5126)
   prim.material=material(role)
  }
  triangles+=indices/3;drawn+=indices/3*(instances||1)
  const extras={assetId:id,zone:meta.zone,kind:meta.kind}
  if(['buildings','landmarks'].includes(meta.kind))extras.buildingId=id
  if(!ids.has(id)){
   ids.set(id,g.nodes.length);g.scenes[0].nodes.push(g.nodes.length)
   g.nodes.push({name:id,extras,children:[]})
  }
  const root=g.nodes[ids.get(id)]
  const mesh=g.meshes.push({name:id+'_'+role,primitives:[prim]})-1
  const child={mesh,extras,name:id+'_'+role+'_'+mesh}
  if(instances){
   extensions.add(gpu)
   const t=new Float32Array(buffer,offset+source.byteLength+index.byteLength,instances*3).map(v=>Math.round(v*2048)/2048)
   child.extensions={[gpu]:{attributes:{TRANSLATION:accessor(t,instances,'VEC3',5126,bounds(t))}}}
  }
  root.children.push(g.nodes.push(child)-1)
 }
 if(!g.materials.length)delete g.materials
 g.extensionsUsed=g.extensionsRequired=[...extensions]
 g.buffers=[{byteLength:length},{byteLength:virtual,extensions:{[ext]:{fallback:true}}}]
 const json=Buffer.from(JSON.stringify(g)),jlen=align(json.length)
 const head=Buffer.alloc(28+jlen,32)
 ;[0x46546c67,2,head.length+length,jlen,0x4e4f534a].forEach((v,i)=>head.writeUInt32LE(v,4*i))
 json.copy(head,20);head.writeUInt32LE(length,20+jlen);head.writeUInt32LE(0x004e4942,24+jlen)
 const target='public/'+meta.path
 fs.mkdirSync(path.dirname(target),{recursive:true})
 fs.writeFileSync(target,Buffer.concat([head,...chunks]))
 delete meta.nodes
 return {...meta,bytes:head.length+length,triangles,drawn,meshes:g.meshes.length,ids:[...ids.keys()],textures:[...textures.keys()]}
}
const files=fs.readdirSync('.cache').filter(x=>x.endsWith('.part')).map(pack)
const veg=read('public/data/vegetation_instances.json')
const zones=read('public/data/zones.json')
const coord={source:'QS_LOCAL_01',units:'m',sourceAxes:['east','north','up'],webAxes:['east','up','south'],matrixRowMajor:[[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]],notes:'World-space vertices. Position metadata is a pivot, do not apply twice.'}
const manifest={version:'WEB01',title:'云游师大 Cloud JSNU',coord,zones:zones.map(x=>x.id),levels:['near','medium','far'],files}
write('public/data/campus_manifest.json',manifest)
const sum=(arr,k)=>arr.reduce((a,b)=>a+b[k],0)
const sizes=Object.fromEntries([...manifest.zones,'campus','shared'].map(z=>[z,sum(files.filter(x=>x.zone===z),'bytes')]))
const lod=[0,1,2].map(l=>{
 const batch=files.filter(f=>f.kind!=='collision'&&(f.lod===null||f.lod===l))
 return {level:l,bytes:sum(batch,'bytes'),uniqueTriangles:sum(batch,'triangles'),drawn:sum(batch.filter(f=>f.kind!=='vegetation'),'drawn')+Object.values(veg.zones).reduce((a,v)=>a+v.triangles[l],0),meshes:sum(batch,'meshes')}
})
const report={files:files.length,totalGLB:sum(files,'bytes'),sizes,lod}
write('reports/assets.json',report);console.log(report)

