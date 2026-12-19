import {qualityController} from './quality.js'
import {foliage} from './foliage.js'
import {Ground} from './ground.ts'
import {walker} from './walk.ts'
import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {KTX2Loader} from 'three/addons/loaders/KTX2Loader.js'
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js'
import {tourController} from './tour.js'
import {lighting} from './light.js'
import {homeViews,panorama,nearZone} from './places.js'

const V=T.Vector3, clamp=T.MathUtils.clamp
const base=import.meta.env.BASE_URL
const narrow=()=>innerWidth<720
const reduced=matchMedia('(prefers-reduced-motion:reduce)')
export function campus(canvas,prefs,ui){
const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,1,.6,5200)
const controls=new OrbitControls(camera,canvas)
controls.enabled=false
controls.enableDamping=true
controls.dampingFactor=.105
controls.maxPolarAngle=Math.PI*.472
controls.minPolarAngle=.1
controls.minDistance=10
controls.maxDistance=2250
controls.screenSpacePanning=false
const state={ready:false,levels:{},mode:'home',instances:0,selected:null,view:0,still:reduced.matches,paused:false,busy:false,frames:0}
const adaptive=qualityController(prefs,()=>{resize();void update()})
const quality=adaptive.get
const light=lighting(scene,camera,renderer,prefs)
// Keep the focus point in the visible part of the campus beside the sheet.
let framing=false,shiftX=0,shiftY=0
function projection(){
 if(shiftX||shiftY)camera.setViewOffset(innerWidth,innerHeight,shiftX*innerWidth,shiftY*innerHeight,innerWidth,innerHeight)
 else camera.clearViewOffset()
}
function frameDetail(on){
 framing=on
 if(!on){shiftX=shiftY=0;projection()}
}
function resize(){
 camera.aspect=innerWidth/innerHeight
 projection()
 const dpr=adaptive.ratio()
 if(renderer.getPixelRatio()!==dpr)renderer.setPixelRatio(dpr)
 if(canvas.width!==Math.floor(innerWidth*dpr)||canvas.height!==Math.floor(innerHeight*dpr))renderer.setSize(innerWidth,innerHeight,false)
 state.effectiveQuality=quality()
 ui.quality?.(quality(),dpr)
}
resize()
let resizeFrame=0
addEventListener('resize',()=>{
 cancelAnimationFrame(resizeFrame)
 resizeFrame=requestAnimationFrame(()=>{
  interruptTouches();resize();adaptive.reset()
  if(state.ready)schedule()
 })
})
const manager=new T.LoadingManager()
// Different model folders use different relative paths to the same shared KTX2.
// Resolve before FileLoader keys both its pending requests and its transcode cache.
manager.setURLModifier(url=>url.endsWith('.ktx2')?new URL(url,document.baseURI).href:url)
// Let the caller decide whether a failed request prevents startup.
async function retry(path,request){
 for(let attempt=0;;attempt++){
  try{return await request()}
  catch(error){
   const status=error.response?.status??error.status
   if(attempt>=2||(status>=400&&status<500&&status!==408&&status!==429)){
    console.warn('校园资源读取失败',path,error)
    throw error
   }
   await new Promise(resolve=>setTimeout(resolve,400*2**attempt))
  }
 }
}
class CampusTextures extends KTX2Loader{
 load(url,onLoad,onProgress,onError){
  retry(url,()=>new Promise((resolve,reject)=>super.load(url,resolve,onProgress,reject)))
   .then(onLoad,onError)
 }
}
const ktx=new CampusTextures(manager).setTranscoderPath(base+'basis/').setWorkerLimit(2).detectSupport(renderer)
const loader=new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder).setKTX2Loader(ktx)
T.Cache.enabled=true
const data=path=>retry(path,async()=>{
 const res=await fetch(base+path)
 if(!res.ok)throw Object.assign(Error(path+' HTTP '+res.status),{status:res.status})
 return res.json()
})
const assets=new Map(),display=new Map(),records=new Map(),vegetation=new Map()
let files,collisionFiles,veg,zones,loaded=0,total=0
const initial=new Set(),failedAssets=new Set()
const original=new WeakMap(),highlighted=new WeakMap(),tinted=new WeakMap()
const shells=new T.Group(),pickGroups=new WeakMap(),bounds=new Map()
let filtered=new Set(),hovered
const rim=new T.MeshBasicMaterial({color:0x9adfff,side:T.BackSide,transparent:true,opacity:.68,depthWrite:false})
scene.add(shells)
function tint(group){
 if(!tinted.has(group)){
  const mat=group.clone()
  mat.onBeforeCompile=group.onBeforeCompile;mat.customProgramCacheKey=group.customProgramCacheKey
  mat.emissive.setHex(0x3693d2);mat.emissiveIntensity=.21
  tinted.set(group,mat)
 }
 return tinted.get(group)
}
function highlight(group){
 group.traverse(obj=>{
  if(!obj.isMesh||!obj.userData.buildingId)return
  if(!original.has(obj))original.set(obj,obj.material)
  const mat=original.get(obj)
  const id=obj.userData.buildingId
  if(state.selected!==id){obj.material=filtered.has(id)||hovered===id?tint(mat):mat;return}
  if(!highlighted.has(mat)){
   const active=mat.clone()
   active.onBeforeCompile=mat.onBeforeCompile;active.customProgramCacheKey=mat.customProgramCacheKey
   active.emissive.setHex(0xffa330);active.emissiveIntensity=.15
   active.color.lerp(new T.Color(0xffdf95),.24)
   highlighted.set(mat,active)
  }
  obj.material=highlighted.get(mat)
 })
}
function mark(id){
 state.selected=id
 for(const [k,g] of display)if(/buildings|landmarks/.test(k))highlight(g)
}
function select(id){
 mark(id);ui.select(records.get(id))
}
function filter(ids){
 if(!ids.length&&!filtered.size)return
 filtered=new Set(ids)
 mark(state.selected)
}
function load(file){
 if(!assets.has(file.path))assets.set(file.path,(async()=>{
  const {scene:group}=await retry(file.path,()=>loader.loadAsync(base+file.path))
  // Parsed groups are retained by assets. Do not retain a second raw GLB copy.
  T.Cache.remove('file:'+base+file.path)
  group.traverse(obj=>{
   if(!obj.isMesh)return
   obj.receiveShadow=true
   const mat=obj.material
   obj.castShadow=['landmarks','buildings','vegetation'].includes(file.kind)&&!mat.transparent
   if(mat.transparent){mat.depthWrite=false;mat.forceSinglePass=true}
   if(mat.name==='glass')obj.renderOrder=2
   if(mat.name==='road'){mat.polygonOffset=true;mat.polygonOffsetFactor=-1;mat.polygonOffsetUnits=-2}
   light.surface(obj,file.kind)
  })
  if(!state.ready&&initial.has(file.path)){
   loaded+=file.bytes;ui.progress(loaded/total,file.kind)
  }
  return group
 })().catch(error=>{
  // Keep the rejected promise until the next recovery pass. Camera changes
  // must not start a new burst of requests for a missing file.
  failedAssets.add(file.path)
  deferRecovery()
  throw error
 }))
 return assets.get(file.path)
}
function replace(key,group){
 if(display.get(key)===group)return
 const old=display.get(key)
 if(old)scene.remove(old)
 display.set(key,group);scene.add(group)
 if(/buildings|landmarks/.test(key)){
  if(!pickGroups.has(group)){
   const index=new Map()
   group.traverse(o=>{
    const id=o.userData.buildingId
    if(!id||!o.isMesh)return
    if(!index.has(id))index.set(id,[])
    index.get(id).push(o)
   })
   pickGroups.set(group,index)
  }
  if(hovered)hover(null)
  highlight(group)
 }
 renderer.shadowMap.needsUpdate=true
}
// Keep per-zone transforms on the CPU, batch by prototype and distance on the GPU.
// Nearby trees on both banks need the same detail, even across a zone boundary.
const batches=new Map(),cullPlants=foliage(camera,batches,state)
const partitionOrigin=new V(Infinity,0,0)
let plantLevel=-1,plantData,plantsFailed=false
function loadPlants(){
 if(!plantData)plantData=(async()=>{
  veg??=await data('data/vegetation_instances.json')
  const results=await Promise.allSettled(zones.map(async ({id})=>{
   if(!vegetation.has(id))vegetation.set(id,await data(veg.zones[id].path))
  }))
  const failed=results.find(r=>r.status==='rejected')
  if(failed)throw failed.reason
 })().catch(error=>{
  plantsFailed=true
  deferRecovery()
  throw error
 })
 return plantData
}
async function forest(){
 await loadPlants()
 const q=quality()
 if(q===plantLevel&&camera.position.distanceToSquared(partitionOrigin)<144)return
 const origin=camera.position.clone()
 const bins=partition()
 const prototypes=await Promise.all(bins.map((bin,l)=>bin.size?load(files.find(f=>f.kind==='vegetation'&&f.lod===l)):null))
 partitionOrigin.copy(origin);plantLevel=q
 let count=0
 for(const mesh of batches.values()){mesh.visible=false;mesh.userData.rows=null}
 prototypes.forEach((prototype,l)=>prototype?.traverse(obj=>{
  if(!obj.isMesh)return
  const id=obj.userData.assetId,rows=bins[l].get(id)
  if(!rows)return
  const key=id+'-'+l
  let inst=batches.get(key)
  if(!inst||inst.instanceMatrix.count<rows.length){
   if(inst){scene.remove(inst);inst.dispose()}
   inst=new T.InstancedMesh(obj.geometry,obj.material,2**Math.ceil(Math.log2(rows.length)))
   inst.name=obj.name
   inst.castShadow=inst.receiveShadow=true
   inst.userData.plant=true
   inst.frustumCulled=false
   inst.instanceMatrix.setUsage(T.DynamicDrawUsage)
   batches.set(key,inst);scene.add(inst)
  }
  inst.userData.rows=rows
  count+=rows.length
 }))
 state.instances=count
 cullPlants(performance.now(),true)
 renderer.shadowMap.needsUpdate=true
}
async function zoneLevel(z,l){
 const list=files.filter(f=>f.zone===z&&f.lod===l)
 const results=await Promise.allSettled(list.map(async f=>replace(z+f.kind,await load(f))))
 const failed=results.find(r=>r.status==='rejected')
 // A mixed zone no longer matches its previous level, even when only one
 // of its buildings or landmarks changed.
 if(failed){delete state.levels[z];throw failed.reason}
 state.levels[z]=l
}
function partition(){
 const bins=[new Map(),new Map(),new Map()]
 const q=quality(),p=camera.position
 for(const items of vegetation.values())for(const [id,rows] of Object.entries(items)){
  for(const row of rows){
   const d=(row[12]-p.x)**2+(row[13]-p.y)**2+(row[14]-p.z)**2
   const bin=bins[q===2&&d<112**2?0:q>0&&d<(q===2?330**2:190**2)?1:2]
   if(!bin.has(id))bin.set(id,[])
   bin.get(id).push(row)
  }
 }
 return bins
}
// Conservative 4 m height cells from the actual terrain. The highest incident
// vertex bounds a triangle even at the edge of a steep embankment.
let heights
const cells=600
function buildFloor(group){
 heights=new Float32Array(cells*360).fill(-12)
 group.traverse(o=>{
  if(!o.isMesh)return
  const p=o.geometry.attributes.position.array,ix=o.geometry.index.array
  for(let i=0;i<ix.length;i+=3){
   const a=ix[i]*3,b=ix[i+1]*3,c=ix[i+2]*3
   const y=Math.max(p[a+1],p[b+1],p[c+1])
   const x0=Math.floor((Math.min(p[a],p[b],p[c])+2100)/4)
   const x1=Math.floor((Math.max(p[a],p[b],p[c])+2100)/4)
   const z0=Math.floor((Math.min(p[a+2],p[b+2],p[c+2])+500)/4)
   const z1=Math.floor((Math.max(p[a+2],p[b+2],p[c+2])+500)/4)
   for(let z=z0;z<=z1;z++)for(let x=x0;x<=x1;x++){
    const j=z*cells+x
    heights[j]=Math.max(heights[j],y)
   }
  }
 })
}
function floor(p){
 return heights?.[Math.floor((p.z+500)/4)*cells+Math.floor((p.x+2100)/4)]??0
}
const previousTarget=new V()
let requestedHeight=0
function limit(){
 const p=controls.target,c=camera.position
 const prev=previousTarget.copy(p)
 p.x=clamp(p.x,-1610,84);p.z=clamp(p.z,-364,775)
 if(flight)requestedHeight=p.y
 p.y=clamp(requestedHeight,Math.max(floor(p),-3),134)
 c.add(p).sub(prev)
 c.y=Math.max(c.y,floor(c)+4.8,3)
 camera.lookAt(p)
}
function desired(){
 const d=controls.getDistance(),q=quality()
 const lod=q===2&&d<220?0:q&&d<(q===2?530:350)?1:2
 const zone=nearZone(controls.target,zones)
 const groundLevel=walk.active?0:lod
 return {lod,zone,terrain:files.find(f=>f.kind==='terrain'&&f.lod===groundLevel)}
}
let recoveryTimer,recoveryDelay=8000
function deferRecovery(){
 if(recoveryTimer)return
 recoveryTimer=setTimeout(recover,recoveryDelay)
}
function recover(){
 clearTimeout(recoveryTimer);recoveryTimer=undefined
 if(!state.ready||document.hidden||!navigator.onLine)return
 if(!failedAssets.size&&!plantsFailed)return
 for(const path of failedAssets)assets.delete(path)
 failedAssets.clear()
 if(plantsFailed){plantData=undefined;plantsFailed=false}
 recoveryDelay=Math.min(recoveryDelay*2,60000)
 void update()
}
addEventListener('online',()=>{recoveryDelay=8000;recover()})
document.addEventListener('visibilitychange',()=>{if(!document.hidden)recover()})

// Limit simultaneous transfers and install each mesh independently. A late
// low-detail response must never overwrite a closer view.
async function fillMissing(queue){
 async function worker(){
  while(queue.length){
   const file=queue.shift(),key=file.zone+file.kind
   if(display.has(key))continue
   let group
   try{group=await load(file)}catch{continue}
   if(!display.has(key))replace(key,group)
  }
 }
 await Promise.all([worker(),worker(),worker()])
}
let scheduled,dirty=false,detailNoticeShown=false
async function update(){
 if(!state.ready)return
 if(state.busy){dirty=true;return}
 state.busy=true
 try{
  const {lod,zone,terrain}=desired()
  const jobs=[fillMissing(files.filter(f=>f.lod===null))]
  for(const {id} of zones){
   const wanted=id===zone.id?lod:2
   if(state.levels[id]!==wanted)jobs.push(zoneLevel(id,wanted))
  }
  if(state.terrain!==terrain.lod)jobs.push(load(terrain).then(g=>{
   replace('terrain',g);state.terrain=terrain.lod
   if(!heights||terrain.lod===0)buildFloor(g)
  }))
  const results=await Promise.allSettled([...jobs,forest()])
  if(failedAssets.size||plantsFailed||results.some(r=>r.status==='rejected')){
   if(!detailNoticeShown){
    detailNoticeShown=true
    ui.toast('部分场景暂未加载，可继续浏览，正在后台重试')
   }
  }else{
   detailNoticeShown=false;recoveryDelay=8000
  }
  light.shadows(controls.target,quality())
 }catch(e){ui.error(e)}
 finally{
  state.busy=false
  if(dirty){dirty=false;void update()}
 }
}
function schedule(){
 clearTimeout(scheduled)
 scheduled=setTimeout(update,140)
}
function settings(rebuild=true){
 if(rebuild){adaptive.reset();resize()}
 controls.rotateSpeed=.76*prefs.speed
 controls.panSpeed=.9*prefs.speed
 controls.zoomSpeed=prefs.speed
 controls.autoRotateSpeed=.42*prefs.speed
 if(state.ready&&rebuild)void update()
}
let flight=null,clock=0,last=0,homeTime=0,autoAfter=0
const eye=new V(),at=new V(),upAxis=new V(0,1,0)
function heroPose(index){
 const [p,t]=homeViews[index].pose.map(a=>[...a])
 if(narrow()){
  const focus=[[-74,21,0],[-338,0,56],[-11,15,-133]][index]
  t[0]=focus[0];t[1]=focus[1]+31;t[2]=focus[2]
  p[1]+=27
 }
 return [p,t]
}
function setPose(pose){
 requestedHeight=pose[1][1]
 controls.target.fromArray(pose[1])
 camera.position.fromArray(pose[0])
 camera.lookAt(controls.target)
}
function interrupt(){
 flight=null
 autoAfter=clock+5
 schedule()
}
function fly(pose,seconds=1.55){
 clearHover()
 const from=controls.target.clone(),to=new V().fromArray(pose[1])
 const start=new T.Spherical().setFromVector3(camera.position.clone().sub(from))
 const end=new T.Spherical().setFromVector3(new V().fromArray(pose[0]).sub(to))
 end.theta=start.theta+Math.atan2(Math.sin(end.theta-start.theta),Math.cos(end.theta-start.theta))
 const lift=Math.min(340,from.distanceTo(to)*.36)
 // Discard leftover orbit damping before taking over the camera.
 controls.autoRotate=false
 controls.enableDamping=false;controls.update();controls.enableDamping=true
 flight={from,to,start,end,lift,time:clock,duration:reduced.matches ? .01 : seconds/prefs.speed}
 clearTimeout(scheduled)
 autoAfter=clock+flight.duration+2
}
function transition(f){
 const k=clamp((clock-f.time)/f.duration,0,1)
 const t=f.entry?k*k*k*(10+k*(6*k-15)):k*k*(3-2*k),mix=(a,b)=>T.MathUtils.lerp(a,b,t)
 const {start:a,end:b}=f
 at.lerpVectors(f.from,f.to,t)
 eye.setFromSphericalCoords(mix(a.radius,b.radius),mix(a.phi,b.phi),mix(a.theta,b.theta)).add(at)
 eye.y+=Math.sin(t*Math.PI)*f.lift
 controls.target.copy(at);camera.position.copy(eye);limit()
 if(k>=1){
  flight=null;homeTime=0
  void update()
 }
}
let prepared
function prepare(){
 if(!prepared){
  const sources=[...files.filter(f=>f.kind==='terrain'&&f.lod===0),
   ...files.filter(f=>f.lod===null||f.lod===2&&['buildings','landmarks'].includes(f.kind)),...collisionFiles]
  prepared=Promise.all([loadPlants(),Promise.all(sources.map(async f=>({kind:f.kind,root:await load(f)})))])
   .then(([,groups])=>new Ground(zones).build(groups,vegetation,veg.prototypes))
   .catch(err=>{prepared=null;throw err})
 }
 return prepared
}
const walk=walker({camera,canvas,target:controls.target,prefs,prepare,
 begin(){
  clearHover();flight=null;clearTimeout(scheduled);down=previousTap=null
  controls.enabled=false;controls.autoRotate=false;select(null)
  controls.enableDamping=false;controls.update();controls.enableDamping=true
 },
 end(){controls.enabled=true;autoAfter=clock+4;void update()},
 inspect:ui.inspect,refresh:update,name:id=>records.get(id)?.name||'',toast:ui.toast,reveal:ui.reveal
})
const tour=tourController({camera,target:controls.target,bounds,floor,climate:light.climate,notify:ui.toast,refresh:update,
 begin(){
  clearHover();clearTimeout(scheduled);flight=null;down=previousTap=null
  controls.autoRotate=false;controls.enabled=false
  controls.enableDamping=false;controls.update();controls.enableDamping=true
 },
 restore(pose){
  setPose(pose);controls.enabled=true;autoAfter=clock+4
  void update()
 }
})
let walkZone
function frame(now){
 const elapsed=(now-last)*.001,dt=clamp(elapsed,0,.06)
 last=now
 if(!state.ready||state.paused||state.contextLost||document.hidden)return
 if(!state.busy)adaptive.observe(elapsed)
 clock+=dt
 if(framing){
  const rate=reduced.matches?1:1-Math.exp(-6*dt)
  const dx=innerWidth>720?Math.min(.17,185/innerWidth):0
  const dy=innerWidth<=720 ? .18 : 0
  if(Math.abs(shiftX-dx)+Math.abs(shiftY-dy)>.0001){
   shiftX+=(dx-shiftX)*rate;shiftY+=(dy-shiftY)*rate;projection()
  }
 }
 if(tour.status.active){
  tour.tick(dt)
  ui.frame(controls.getAzimuthalAngle(),tour.status.stop.name)
 }else if(walk.active){
  walk.tick(dt)
  if(walk.active){
   const zone=nearZone(controls.target,zones)
   if(walk.phase!=='loading'&&walk.phase!=='up'&&(walkZone!==zone||state.terrain!==0&&!state.busy)){
    walkZone=zone;void update()
   }
   ui.frame(walk.yaw,zone.name)
  }else walkZone=null
 }else if(flight)transition(flight)
 else if(state.mode==='home'){
  if(!state.still)homeTime+=dt
  setPose(heroPose(state.view))
  camera.position.sub(controls.target).applyAxisAngle(upAxis,Math.sin(homeTime*.078)*.098).add(controls.target)
  camera.position.y+=Math.sin(homeTime*.12)*2
  camera.lookAt(controls.target)
 }else{
  controls.autoRotate=prefs.spin&&!hovered&&!document.body.dataset.info&&clock>autoAfter
  controls.update(dt);limit()
  ui.frame(controls.getAzimuthalAngle(),nearZone(controls.target,zones).name)
 }
 cullPlants(now)
 ui.environment?.(now)
 ui.navigation?.(now)
 light.render(clock,controls.getDistance(),quality())
 state.frames++
}
function pause(yes){
 state.paused=yes
 last=performance.now()
 renderer.setAnimationLoop(yes||state.contextLost||document.hidden?null:frame)
}
document.addEventListener('visibilitychange',()=>{
 if(document.hidden)interruptTouches()
 pause(state.paused)
})
addEventListener('pagehide',()=>{interruptTouches();renderer.setAnimationLoop(null)})
addEventListener('pageshow',e=>{if(e.persisted)pause(state.paused)})
function home(index=0){
 state.mode='home';state.view=(index+homeViews.length)%homeViews.length
 controls.enabled=false;select(null)
 fly(heroPose(state.view),2.25)
}
function enter(){
 state.mode='explore';controls.enabled=true
 fly(panorama,2.45)
 flight.entry=true
}
function focus(id){
 const rec=records.get(id)
 if(!rec)return
 ui.beforeFocus?.()
 select(id)
 const box=new T.Box3(new V().fromArray(rec.bbox[0]),new V().fromArray(rec.bbox[1]))
 const center=box.getCenter(new V()),size=box.getSize(new V())
 const r=clamp(Math.max(size.y,Math.hypot(size.x,size.z)/Math.min(1.45,camera.aspect))*1.85,32,410)
 const pos=new V().setFromSphericalCoords(r,1.115,controls.getAzimuthalAngle()).add(center)
 fly([pos.toArray(),center.toArray()])
}
function zoom(factor){
 const t=controls.target,p=camera.position.clone().sub(t).setLength(clamp(controls.getDistance()*factor,10,2250)).add(t)
 fly([p.toArray(),t.toArray()],.42)
}
function north(){
 const t=controls.target,p=new V().setFromSphericalCoords(controls.getDistance(),controls.getPolarAngle(),0).add(t)
 fly([p.toArray(),t.toArray()],.9)
}
const ray=new T.Raycaster()
function pick(x,y){
 ray.setFromCamera(new T.Vector2(2*x/innerWidth-1,1-2*y/innerHeight),camera)
 const candidates=[]
 for(const g of display.values()){
  const groups=pickGroups.get(g)
  if(!groups)continue
  for(const [id,meshes] of groups)if(ray.ray.intersectsBox(bounds.get(id)))candidates.push(...meshes)
 }
 if(!candidates.length)return
 const hit=ray.intersectObjects(candidates,false)[0]
 if(!hit)return
 // Suppress hits beyond a terrain ridge, using the cached height grid.
 const v=new V()
 for(let t=8;t<hit.distance-8;t+=8){
  ray.ray.at(t,v)
  if(v.y<floor(v)-1.5)return
 }
 return hit.object.userData.buildingId
}
function hover(id,x,y){
 ui.hover?.(records.get(id),x,y)
 if(hovered===id)return
 hovered=id;shells.clear()
 if(id){
  const center=bounds.get(id).getCenter(new V())
  const scale=1+clamp(camera.position.distanceTo(center)*.00007,.014,.064)
  for(const group of display.values())for(const obj of pickGroups.get(group)?.get(id)??[]){
   if(obj.isInstancedMesh)continue
   const shell=new T.Mesh(obj.geometry,rim)
   shell.position.copy(center).multiplyScalar(1-scale)
   shell.scale.setScalar(scale);shells.add(shell)
  }
 }
 mark(state.selected)
}
let down,previousTap,hoverTimer
// OrbitControls owns the gesture until pointerup/cancel. Flush outstanding
// contacts on rotation or loss of focus so the next finger starts a new orbit.
const touches=new Set()
let multi=false
function interruptTouches(){
 down=previousTap=null
 walk.stop()
 for(const id of [...touches])canvas.dispatchEvent(new PointerEvent('pointercancel',{pointerId:id,pointerType:'touch'}))
 touches.clear();multi=false
}
addEventListener('blur',interruptTouches)
canvas.addEventListener('pointerdown',e=>{
 if(e.pointerType!=='touch'||!controls.enabled)return
 touches.add(e.pointerId)
 if(touches.size>1){multi=true;down=previousTap=null}
 else multi=false
},true)
function endContact(e){
 touches.delete(e.pointerId)
 if(e.type==='pointercancel')down=previousTap=null
}
canvas.addEventListener('pointercancel',endContact)
canvas.addEventListener('pointerup',endContact)
canvas.addEventListener('lostpointercapture',e=>{
 if(touches.has(e.pointerId))interruptTouches()
})
function clearHover(){clearTimeout(hoverTimer);if(hovered)hover(null)}
canvas.addEventListener('pointerleave',clearHover)
canvas.addEventListener('pointermove',e=>{
 if(!controls.enabled||flight||e.buttons||e.pointerType!=='mouse'||e.currentTarget!==canvas)return
 clearTimeout(hoverTimer)
 const {clientX:x,clientY:y}=e
 hoverTimer=setTimeout(()=>{
  if(controls.enabled&&!flight&&!down)hover(pick(x,y),x,y)
 },55)
})
controls.addEventListener('start',clearHover)
controls.addEventListener('start',interrupt)
controls.addEventListener('change',()=>{
 if(!flight&&controls.enabled&&!controls.autoRotate)schedule()
})
controls.addEventListener('end',schedule)
canvas.addEventListener('pointerdown',e=>{
 if(!controls.enabled)return
 interrupt()
 down=e.isPrimary?[e.clientX,e.clientY]:null
})
canvas.addEventListener('pointerup',e=>{
 const start=down;down=null
 if(!controls.enabled||e.button||e.pointerType==='touch'&&multi||!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>5)return
 clearHover()
 const id=pick(e.clientX,e.clientY)
 select(id??null)
 if(id&&previousTap?.id===id&&e.timeStamp-previousTap.time<420)focus(id)
 previousTap={id,time:e.timeStamp}
})
async function init(){
 settings();setPose(heroPose(0))
 const [manifest,buildings,landmarks,areas,places]=await Promise.all(['campus_manifest','buildings','landmarks','zones','places'].map(n=>data('data/'+n+'.json')))
 collisionFiles=manifest.files.filter(f=>f.kind==='collision'&&f.zone!=='campus')
 files=manifest.files.filter(f=>f.kind!=='collision')
 zones=areas
 for(const b of [...buildings,...landmarks])if(b.status==='placed'){
  records.set(b.id,b);bounds.set(b.id,new T.Box3(new V().fromArray(b.bbox[0]),new V().fromArray(b.bbox[1])))
 }
 const {zone}=desired()
 const baseModels=files.filter(f=>f.lod===2&&['buildings','landmarks'].includes(f.kind))
  .sort((a,b)=>Number(b.zone===zone.id)-Number(a.zone===zone.id))
 let terrain=files.find(f=>f.kind==='terrain'&&f.lod===2)
 for(const f of [terrain,...baseModels]){initial.add(f.path);total+=f.bytes}
 const ground=load(terrain)
 const baseReady=fillMissing(baseModels)
 let surface
 try{surface=await ground}
 catch{
  terrain=files.find(f=>f.kind==='terrain'&&f.lod===1)
  surface=await load(terrain)
 }
 replace('terrain',surface);buildFloor(surface)
 state.terrain=terrain.lod
 // Give nearby buildings a head start, without waiting indefinitely on a slow zone.
 await Promise.race([baseReady,new Promise(resolve=>setTimeout(resolve,4000))])
 initial.clear()
 light.shadows(controls.target,quality())
 light.render(0,controls.getDistance(),quality())
 ui.progress(1,'ready')
 state.ready=true
 state.readyMs=performance.now()
 pause(false)
 ui.ready(zones,places)
 if(failedAssets.size)deferRecovery()
 void update()
}
function screenshot(){
 light.render(clock,controls.getDistance(),quality())
 canvas.toBlob(blob=>{
  if(!blob)return ui.toast('截图失败')
  const a=document.createElement('a')
  a.href=URL.createObjectURL(blob);a.download='云上师大-'+Date.now()+'.png'
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000)
  ui.toast('已保存校园截图')
 })
}
let restoreTimer
canvas.addEventListener('webglcontextlost',e=>{
 e.preventDefault()
 state.contextLost=true;interruptTouches();renderer.setAnimationLoop(null)
 light.releaseTargets()
 if(walk.active)walk.pause(true)
 ui.context(true)
 clearTimeout(restoreTimer)
 restoreTimer=setTimeout(()=>{if(state.contextLost)ui.error(new Error('图形设备未能恢复，请重新加载'))},12000)
})
canvas.addEventListener('webglcontextrestored',()=>{
 clearTimeout(restoreTimer)
 try{
  light.restore()
  state.contextLost=false
  resize();adaptive.reset()
  if(state.ready){
   cullPlants(performance.now(),true)
   light.shadows(controls.target,quality())
   pause(state.paused)
  }
  ui.context(false)
 }catch(e){ui.error(e)}
})
const api={state,quality,walk,tour,climate:light.climate,prepare,camera,scene,target:controls.target,frameDetail,mark,filter,clearHover,pose:()=>[camera.position.toArray(),controls.target.toArray()],home,enter,fly,focus,select,zoom,north,pause,screenshot,settings,init}
if(['localhost','127.0.0.1','[::1]'].includes(location.hostname)&&new URLSearchParams(location.search).has('qa'))window.qa={...api,camera,scene,controls,renderer,records,update,display,setPose,limit,quality,get moving(){return !!flight}}
return api
}


