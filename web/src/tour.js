import {Vector3,CatmullRomCurve3,Spherical,MathUtils} from 'three'
import {scenes,panorama,areas} from './places.js'

export const routes=[
 {name:'校园全景巡游',stops:['all','L01','dorm','L03','F06','west']},
 {name:'标志性建筑巡游',stops:['F18','T02','L01','T09','L03']},
 {name:'校园风光巡游',stops:['T22','T23','L04','F17','F06']},
 {name:'校园夜景巡游',stops:['F18','L01','T02','F17','L03'],hour:21}
]
const views={
 all:{name:'泉山校区',pose:panorama,note:'从东向西俯瞰校园，玉泉河从教学区和生活区之间穿过。'},
 west:{name:'牛山片区',pose:areas.F08,note:'从西南侧上空回望校园，沿坡地展开的是教学与住宿组团。'}
}
const axis=new Vector3(0,1,0)
const ease=t=>t*t*(3-2*t)
const {lerp,clamp}=MathUtils
const dwell=6
const toVector=p=>new Vector3().fromArray(p)
function orbit(shot,t){
 const at=shot.at.clone(),offset=shot.delta.clone()
 offset.applyAxisAngle(axis,(ease(t)-.5)*shot.arc).multiplyScalar(1.08-.15*ease(t))
 return [offset.add(at),at]
}
function spline(a,b,lift){
 const begin=a[0],end=b[0],peak=Math.max(begin.y,end.y,96)+lift
 const p=begin.clone().lerp(end,.16),q=begin.clone().lerp(end,.84)
 p.y=lerp(begin.y,peak,.78);q.y=lerp(end.y,peak,.78)
 const middle=begin.clone().lerp(end,.5);middle.y=peak
 const curve=new CatmullRomCurve3([begin,p,middle,q,end])
 const u=new Spherical().setFromVector3(begin.clone().sub(a[1]))
 const v=new Spherical().setFromVector3(end.clone().sub(b[1]))
 const angle=Math.atan2(Math.sin(v.theta-u.theta),Math.cos(v.theta-u.theta))
 return t=>{
  const f=ease(t),eye=curve.getPoint(f)
  // Interpolate the look direction on the sphere to avoid target flips.
  const pitch=lerp(u.phi,v.phi,f)-Math.sin(Math.PI*f)*.25
  const ray=new Vector3().setFromSphericalCoords(lerp(u.radius,v.radius,f),clamp(pitch,.12,3),u.theta+angle*f)
  return [eye,eye.clone().sub(ray)]
 }
}

export function tourController({camera,target,bounds,floor,climate,begin,restore,refresh,notify}){
 const status={active:false,paused:false,finished:false,index:0,route:0,rate:1,progress:0,stop:null}
 const stations=new Map([...scenes,...Object.entries(views).map(([id,v])=>({id,...v}))].map(v=>[v.id,v]))
 let stops=[],saved,move,timer=0,duration=0,lodTime=0
 function clearance(v){
  let gap=v.y-floor(v)
  for(const box of bounds.values()){
   if(v.x<box.min.x-5||v.x>box.max.x+5||v.z<box.min.z-5||v.z>box.max.z+5)continue
   gap=Math.min(gap,v.y-box.max.y)
  }
  return gap
 }
 function valid(sample,n){
  for(let i=0;i<=n;i++)if(clearance(sample(i/n)[0])<5)return false
  return true
 }
 function shot(id,places){
  const s=stations.get(id),at=toVector(s.pose[1])
  const delta=toVector(s.pose[0]).sub(at)
  if(id==='F18'){at.y+=2.8;delta.y+=1.8}
  if(innerWidth<720)delta.multiplyScalar(1.36)
  const stop={id,name:s.name,note:places.find(p=>p.id===id)?.description||s.note,at,delta,arc:id==='F18'?.35:.54}
  for(let i=0;i<10&&!valid(t=>orbit(stop,t),80);i++)delta.y+=10
  return stop
 }
 function pose(){return [camera.position.clone(),target.clone()]}
 function set([eye,at]){camera.position.copy(eye);target.copy(at);camera.lookAt(at)}
 function go(i){
  const from=pose(),stop=stops[i],to=orbit(stop,0)
  const length=from[0].distanceTo(to[0])
  // Check the whole orbit and flyover before giving it camera control.
  for(const rise of [Math.min(length*.06,75),90,220]){
   const sample=spline(from,to,rise)
   if(!valid(sample,Math.max(180,Math.ceil(length))))continue
   move=sample;duration=clamp(3.4+length/130,4,11)
   timer=0;status.index=i;status.stop=stop;status.finished=status.paused=false
   status.progress=i/stops.length
   return true
  }
  notify('当前视角附近空间不足，请拉远后重试')
  return false
 }
 function start(index,places){
  if(status.active||!routes[index])return
  const route=routes[index]
  stops=route.stops.map(id=>shot(id,places))
  saved={pose:pose(),time:climate.state.time,cycle:climate.state.cycle}
  if(!go(0))return
  status.route=index;status.active=true;status.rate=1
  if(route.hour)climate.setHour(route.hour)
  begin()
 }
 function exit(){
  if(!status.active)return
  status.active=false;status.paused=status.finished=false
  if(routes[status.route].hour){
   climate.setHour(saved.time);climate.state.cycle=saved.cycle
  }
  restore(saved.pose.map(v=>v.toArray()))
 }
 function toggle(){
  if(status.finished)go(0)
  else status.paused=!status.paused
 }
 function skip(step){
  const index=clamp(status.index+step,0,stops.length-1)
  if(index!==status.index)go(index)
 }
 function tick(dt){
  if(status.paused)return
  timer+=dt*status.rate
  const local=clamp((timer-duration)/dwell,0,1)
  set(timer<duration?move(timer/duration):orbit(status.stop,local))
  lodTime+=dt
  if(lodTime>.9){lodTime=0;refresh()}
  status.progress=(status.index+Math.min(1,timer/(duration+dwell)))/stops.length
  if(local===1){
   if(status.index===stops.length-1)status.finished=status.paused=true
   else if(!go(status.index+1))status.paused=true
  }
 }
 return {status,start,exit,toggle,skip,tick,clearance}
}
