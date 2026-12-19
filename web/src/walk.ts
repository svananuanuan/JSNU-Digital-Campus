import {PerspectiveCamera,Vector3,Quaternion,Euler,MathUtils} from 'three'
import {Ground,eyeHeight} from './ground'
const el=(id:string)=>document.getElementById(id)!
const touch=matchMedia('(pointer:coarse)')
const smooth=(x:number)=>MathUtils.smoothstep(x,0,1)
const reduced=matchMedia('(prefers-reduced-motion: reduce)')
type Options={
 camera:PerspectiveCamera, canvas:HTMLCanvasElement, target:Vector3,
 prefs:{sensitivity:number}, prepare:()=>Promise<Ground>, begin:()=>void, end:()=>void,
 inspect?:(id:string)=>void, refresh:()=>void, name:(id:string)=>string, toast:(s:string)=>void, reveal:()=>void
}
export function walker(o:Options){
 const {camera,canvas,target}=o
 const pos=new Vector3(),safe=new Vector3(),checkpoint=new Vector3(),lastLOD=new Vector3()
 const orbit=new Vector3(),center=new Vector3(),landing=new Vector3(),direction=new Vector3()
 const from=new Quaternion(),to=new Quaternion(),rotation=new Euler(0,0,0,'YXZ')
 const keys=new Set<string>()
 let phase:'idle'|'loading'|'down'|'walk'|'up'='idle',ground:Ground
 let first=true,paused=false,yaw=0,pitch=0,elapsed=0,duration=0,probe=0,viewY=0
 let near=.6,fov=43,vx=0,vz=0,stickX=0,stickY=0,fast=false,aim=''
 let aimId:string|undefined,afterExit:(()=>void)|undefined
 let stick=-1,look=-1,sprint=-1,ox=0,oy=0,px=0,py=0
 const knob=el('stick').firstElementChild as HTMLElement
 function setPhase(next:typeof phase){
  phase=next
  document.body.dataset.walk=next
  el('modes').querySelectorAll('button').forEach((b,i)=>{
   b.setAttribute('aria-pressed',String(i===Number(next!=='idle')))
   b.disabled=next!=='idle'&&next!=='walk'
  })
  el('panMode').title=next==='idle'?'当前为全景探索':'退出步行，返回全景探索'
  el('panLabel').textContent=next==='idle'?'全景探索':'退出步行'
  el('walkLabel').textContent=next==='loading'?'检查路面…':'自由行走'
 }
 function resetStick(){
  stick=-1;stickX=stickY=0;knob.style.transform=''
 }
 function stop(){
  keys.clear();vx=vz=0;look=sprint=-1;fast=false;resetStick()
  el('sprint').classList.remove('pressed')
 }
 function unlock(){
  if(document.pointerLockElement===canvas)document.exitPointerLock()
 }
 function lock(){
  if(touch.matches||!canvas.requestPointerLock||document.pointerLockElement)return
  try{canvas.requestPointerLock()?.catch(()=>{})}catch{}
 }
 function pause(value:boolean){
  if(phase==='idle'||phase==='up')return
  paused=value;stop()
  if(value){unlock();o.reveal();el('aim').hidden=true}
  else lock()
  document.body.classList.toggle('walk-paused',value)
  el('resume').hidden=!value
 }
 function save(){
  orbit.copy(camera.position);center.copy(target);from.copy(camera.quaternion)
  fov=camera.fov;near=camera.near
 }
 function beginFlight(back:boolean){
  elapsed=0;duration=reduced.matches ? .05 : MathUtils.clamp(orbit.distanceTo(landing)/450+1.45,1.65,3.1)
  setPhase(back?'up':'down')
 }
 async function start(id?:string,preset?:{position:number[],yaw:number,pitch:number}){
  if(phase!=='idle')return
  save();o.begin();stop();paused=false;setPhase('loading');lock()
  try{
   ground=await o.prepare()
   const spawn=preset?{pos:new Vector3().fromArray(preset.position),yaw:preset.yaw,pitch:preset.pitch}:
    ground.spawn(id,center,new Euler().setFromQuaternion(from,'YXZ').y,first)
   if(preset){
    const {x,y,z}=spawn.pos,h=ground.height(x,z)
    if(!Number.isFinite(h)||Math.abs(y-h)>.02||!ground.clear(x,z)){
     throw Error('落脚点未通过地面检查，已取消进入')
    }
   }
   pos.copy(spawn.pos);safe.copy(pos);checkpoint.copy(pos)
   yaw=spawn.yaw;pitch=spawn.pitch;probe=0;el('toast').hidden=true
   viewY=pos.y+eyeHeight
   landing.copy(pos);landing.y=viewY
   to.setFromEuler(rotation.set(pitch,yaw,0))
   target.copy(pos)
   beginFlight(false)
  }catch(err){
   o.toast((err as Error).message);restore()
  }
 }
 function restore(){
  document.body.classList.remove('walk-paused')
  setPhase('idle');stop();unlock();paused=false;el('resume').hidden=true
  target.copy(center);camera.position.copy(orbit);camera.quaternion.copy(from)
  camera.fov=fov;camera.near=near;camera.updateProjectionMatrix()
  o.end()
  const next=afterExit;afterExit=undefined;next?.()
 }
 function exit(next?:()=>void){
  if(phase!=='walk')return
  afterExit=next
  stop();unlock();el('resume').hidden=true;el('aim').hidden=true
  el('guide').classList.remove('intro')
  landing.copy(camera.position);to.copy(camera.quaternion)
  beginFlight(true)
 }
 function recover(){
  if(phase!=='walk')return
  stop()
  pos.copy(safe);checkpoint.copy(safe);viewY=pos.y+eyeHeight
  pitch=0;probe=0
  o.toast('已回到最近安全位置')
 }
 function turn(dx:number,dy:number,scale:number){
  if(phase!=='walk'||paused)return
  yaw-=dx*scale*o.prefs.sensitivity
  pitch=MathUtils.clamp(pitch-dy*scale*o.prefs.sensitivity,-1.43,1.43)
 }
 function identify(){
  probe=.13
  const id=ground.look(camera.position,camera.getWorldDirection(direction))
  aimId=id
  const name=id?o.name(id):''
  if(aim!==name){aim=name;el('aimName').textContent=name}
  el('aim').hidden=!name||paused
 }
 function tick(dt:number){
  if(phase==='loading')return
  if(phase==='down'||phase==='up'){
   elapsed+=dt
   const t=Math.min(1,elapsed/duration),u=phase==='down'?t:1-t
   // Rise vertically before crossing the campus and descend only above the safe point.
   const lift=orbit.y<115 ? .23 : 0
   const height=orbit.y<115 ? MathUtils.lerp(orbit.y,115,smooth(u/lift)) : MathUtils.lerp(orbit.y,115,smooth(u/.64))
   camera.position.lerpVectors(orbit,landing,smooth((u-lift)/(.52-lift)))
   camera.position.y=landing.y+(height-landing.y)*(1-smooth((u-.5)/.5))**1.65
   camera.quaternion.slerpQuaternions(from,to,smooth((u-.24)/.72))
   camera.near=MathUtils.lerp(near,.085,smooth(u));camera.fov=MathUtils.lerp(fov,70,smooth(u));camera.updateProjectionMatrix()
   if(t===1){
    if(phase==='up'){restore();return}
    lastLOD.copy(pos);o.refresh();setPhase('walk')
    if(first)el('guide').classList.add('intro')
    first=false
   }
   return
  }
  if(!paused){
   const x=Number(keys.has('KeyD'))-Number(keys.has('KeyA'))+stickX
   const z=Number(keys.has('KeyS'))-Number(keys.has('KeyW'))+stickY
   const speed=(fast||keys.has('ShiftLeft')||keys.has('ShiftRight')?4.5:1.6)/Math.max(1,Math.hypot(x,z))
   const cos=Math.cos(yaw),sin=Math.sin(yaw),blend=1-Math.exp(-(touch.matches?(x||z?17:24):14)*dt)
   vx+=((cos*x+sin*z)*speed-vx)*blend
   vz+=((cos*z-sin*x)*speed-vz)*blend
   if(Math.abs(vx)+Math.abs(vz)>.0001)ground.move(pos,vx*dt,vz*dt)
   const h=ground.height(pos.x,pos.z,pos.y)
   if(!Number.isFinite(pos.y+h)||Math.abs(pos.y-h)>.35)recover()
   if(pos.distanceToSquared(checkpoint)>3.24){
    safe.copy(checkpoint);checkpoint.copy(pos)
   }
   viewY+=(pos.y+eyeHeight-viewY)*(1-Math.exp(-22*dt))
  }
  camera.position.set(pos.x,viewY,pos.z)
  camera.rotation.set(pitch,yaw,0,'YXZ')
  target.copy(pos)
  if(lastLOD.distanceToSquared(pos)>18**2){lastLOD.copy(pos);o.refresh()}
  probe-=dt
  if(probe<=0)identify()
 }
 function inspect(){
  identify()
  if(!aimId){o.toast('请对准附近的建筑');return}
  pause(true);o.inspect?.(aimId)
 }
 function key(e:KeyboardEvent){
  if(e.isComposing||(e.target as HTMLElement)?.closest?.('input,textarea,select,[contenteditable]')||document.body.dataset.info)return
  if(phase!=='walk'||e.ctrlKey||e.metaKey||e.altKey)return
  if(e.code==='Escape'&&!paused){pause(true);return}
  if(e.code==='KeyR'&&!e.repeat)recover()
  if(paused)return
  if(e.code==='KeyE'&&!e.repeat){inspect();return}
  keys.add(e.code)
 }
 document.addEventListener('keydown',key)
 document.addEventListener('keyup',e=>keys.delete(e.code))
 window.addEventListener('blur',()=>pause(true))
 document.addEventListener('visibilitychange',()=>{if(document.hidden)pause(true)})
 document.addEventListener('pointerlockchange',()=>{
  if(document.pointerLockElement===canvas){
   if(phase==='idle'||phase==='up'||paused)unlock()
  }else if(!paused)pause(true)
 })
 document.addEventListener('pointerlockerror',()=>{if(!paused&&phase!=='idle')o.toast('可按住画面拖动视角')})
 document.addEventListener('mousemove',e=>{
  if(document.pointerLockElement===canvas)turn(e.movementX,e.movementY,.0021)
 })
 canvas.addEventListener('pointerdown',e=>{
  if(phase!=='walk'||paused||look!==-1||document.pointerLockElement)return
  if(e.pointerType==='touch'&&e.clientX<innerWidth*.34)return
  if(e.pointerType==='mouse')lock()
  look=e.pointerId;px=e.clientX;py=e.clientY
  canvas.setPointerCapture(look)
 })
 canvas.addEventListener('pointermove',e=>{
  if(e.pointerId!==look||document.pointerLockElement)return
  turn(e.clientX-px,e.clientY-py,e.pointerType==='touch'?MathUtils.clamp(2.2/Math.min(innerWidth,innerHeight),.003,.0065):.0045);px=e.clientX;py=e.clientY
 })
 el('stick').addEventListener('pointerdown',e=>{
  if(stick!==-1||paused)return
  stick=e.pointerId;el('stick').setPointerCapture(stick)
  const rect=el('stick').getBoundingClientRect()
  ox=rect.left+rect.width/2;oy=rect.top+rect.height/2
  steer(e)
 })
 function steer(e:PointerEvent){
  if(e.pointerId!==stick)return
  const x=e.clientX-ox,y=e.clientY-oy,r=Math.hypot(x,y)
  const speed=MathUtils.clamp((r-6)/28,0,1)**1.22
  stickX=x*speed/(r||1);stickY=y*speed/(r||1)
  knob.style.transform='translate('+stickX*34+'px,'+stickY*34+'px)'
 }
 el('stick').addEventListener('pointermove',steer)
 el('sprint').addEventListener('pointerdown',e=>{
  if(paused||sprint!==-1)return
  sprint=e.pointerId;el('sprint').setPointerCapture(sprint)
  fast=true;el('sprint').classList.add('pressed')
 })
 function release(e:PointerEvent){
  if(e.type==='pointercancel'&&[stick,look,sprint].includes(e.pointerId)){stop();return}
  if(e.pointerId===look)look=-1
  if(e.pointerId===stick)resetStick()
  if(e.pointerId===sprint){fast=false;sprint=-1;el('sprint').classList.remove('pressed')}
 }
 for(const event of ['pointerup','pointercancel','lostpointercapture'])document.addEventListener(event,release as EventListener)
 el('resume').onclick=()=>pause(false)
 el('recover').onclick=recover
 el('aim').onclick=inspect
 setPhase('idle')
 return {start,exit,recover,tick,pos,pause,stop,get active(){return phase!=='idle'},get phase(){return phase},
  get ground(){return ground},get paused(){return paused},get yaw(){return yaw},north(){yaw=pitch=0}}
}
