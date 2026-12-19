import * as T from 'three'

const {lerp,smoothstep}=T.MathUtils
const color=n=>new T.Color(n)
const vector=a=>new T.Color().setRGB(...a)
// Linear RGB sky, directional light, hemisphere, reflection, exposure and lamp level.
const day=[[.71,.835,.89],[.102,.38,.76],[1.18,1.16,1.11],0xffefcf,2.12,0xfffaff,.94,.54,1.03,0]
const night=[[.045,.078,.151],[.003,.008,.036],[.061,.077,.138],0xaacaff,.38,0x9ab6eb,.27,.061,1.1,1]
const keys=[
 [0,...night],[4.8,...night],
 [5.8,[.85,.411,.29],[.075,.117,.305],[.87,.48,.39],0xffaa80,.58,0xffd2ce,.52,.19,1.04,.57],
 [6.6,[1,.731,.52],[.193,.412,.72],[1.22,.923,.756],0xffc28a,1.57,0xffebe6,.8,.39,1.04,.08],
 [10,...day],[14,...day],
 [17,[1,.715,.439],[.135,.308,.638],[1.3,.859,.51],0xffb76d,1.95,0xffe0bf,.77,.37,1.03,.04],
 [18.4,[1,.322,.13],[.113,.103,.33],[1.3,.488,.32],0xff8643,1.51,0xffbfac,.61,.23,1.02,.42],
 [19.3,[.34,.139,.202],[.026,.038,.173],[.45,.174,.226],0xff9774,.44,0xc4b9f4,.43,.105,1.03,.87],
 [20.5,...night],[24,...night]
].map(([h,a,b,c,d,e,f,...values])=>[h,vector(a),vector(b),vector(c),color(d),e,color(f),...values])
const uniform=value=>({value})
const wrap=h=>(h%24+24)%24
export function atmosphere(scene,camera,renderer){
 const state={hour:12,time:12,cycle:false,rate:1,weather:'clear',effects:true}
 const sky={horizon:uniform(keys[3][1].clone()),zenith:uniform(keys[3][2].clone()),cloudColor:uniform(keys[3][3].clone()),
  solar:uniform(new T.Vector3(630,890,810).normalize()),cover:uniform(0),lamps:uniform(0),phase:uniform(0)}
 const detail=uniform(1)
 const mist=uniform(0),rain=uniform(0),wind=uniform(1)
 const hemi=new T.HemisphereLight(0xfffaff,0xf5e1bd,.94)
 const sun=new T.DirectionalLight(0xffefcf,2.12)
 scene.add(hemi,sun,sun.target)
 const drops=drizzle(camera,sky.phase,rain)
 drops.layers.set(1);camera.layers.enable(1)
 scene.add(drops)
 const cold=color(0xb6c6d5),grey=color(0xaabfd3),white=color(0xf1f6ff)
 const moon=new T.Vector3(-.37,.65,.59).normalize()
 // Bake a small light mask from the heads in the east plaza and on the bridges.
 const mask=new T.DataTexture(new Uint8Array(512*512),512,512,T.RedFormat)
 mask.minFilter=mask.magFilter=T.LinearFilter
 const pools=uniform(mask)
 const lampPoints=[],lampCells=new Set()
 let glow,changed=false
 // Locate actual lamp heads in the existing landscape layer.
 function lamps(obj){
  const p=obj.geometry.attributes.position
  for(let i=0;i<p.count;i++){
   const x=p.getX(i),y=p.getY(i),z=p.getZ(i)
   if(lampCells.has(Math.round(x/3)+':'+Math.round(z/3)))continue
   if(lampPoints.some(v=>(v.x-x)**2+(v.z-z)**2<5))continue
   lampCells.add(Math.round(x/3)+':'+Math.round(z/3))
   lampPoints.push(new T.Vector3(x,y,z));changed=true
  }
 }
 function lightPoints(){
  if(!changed)return
  changed=false
  const values=mask.image.data
  for(const p of lampPoints){
   const x=p.x+410,z=p.z+245
   for(let i=Math.max(0,Math.floor(x-12));i<Math.min(512,x+12);i++)
    for(let j=Math.max(0,Math.floor(z-12));j<Math.min(512,z+12);j++){
     const k=j*512+i
     values[k]=Math.max(values[k],Math.round(255*Math.exp(-((x-i)**2+(z-j)**2)/33)))
    }
  }
  mask.needsUpdate=true
  if(!glow){
   glow=new T.Points(new T.BufferGeometry(),new T.ShaderMaterial({
    uniforms:{lamps:sky.lamps,detail},transparent:true,depthWrite:false,blending:T.AdditiveBlending,
    vertexShader:`uniform float detail;void main(){
     vec4 p=modelViewMatrix*vec4(position,1.);
     gl_Position=projectionMatrix*p;gl_PointSize=clamp(2050.*detail/max(1.,-p.z),4.,75.);
    }`,
    fragmentShader:`uniform float lamps;void main(){
     float d=length(gl_PointCoord-.5)*2.;
     gl_FragColor=vec4(1.,.69,.31,lamps*(.44*exp(-4.2*d)+.88*exp(-14.*d)));
     #include <colorspace_fragment>
    }`
   }))
   glow.name='沿路灯晕';glow.renderOrder=3;scene.add(glow)
  }
  glow.geometry.dispose()
  glow.geometry=new T.BufferGeometry().setFromPoints(lampPoints)
 }
 const nightColor=color(0x8492bb),sunset=color(0xffb465)
 const calm=new T.Color(0xf5e1bd),baseFog=color(0xc4dce8)
 const lastSun=new T.Vector3(),skyTone=new T.Color()
 let shadowTime=-1,elapsed=0
 function setHour(hour){
  state.time=wrap(hour);state.cycle=false
 }
 function tick(dt,dist,quality){
  elapsed+=dt
  if(state.cycle)state.time=wrap(state.time+dt*state.rate/6)
  const change=wrap(state.time-state.hour+12)-12
  state.hour=wrap(state.hour+change*(1-Math.exp(-3.7*dt)))
  if(!state.cycle&&Math.abs(change)<.001)state.hour=state.time
  const h=state.hour
  const k=keys.findIndex(r=>r[0]>h),a=keys[k-1],b=keys[k],t=smoothstep(h,a[0],b[0])
  const blend=i=>lerp(a[i],b[i],t)
  const ease=(u,v)=>u.value=lerp(u.value,v,1-Math.exp(-3*dt))
  ease(sky.cover,({clear:0,cloud:.69,rain:.96,fog:.6})[state.weather])
  ease(mist,state.weather==='fog'?1:state.weather==='rain'?.32:0)
  ease(rain,state.weather==='rain'&&state.effects?1:0)
  detail.value=quality===2?1:quality===1?.78:.54
  ease(wind,state.effects?detail.value:0)
  const c=sky.cover.value,m=mist.value,l=sky.lamps.value=blend(10)
  if(wind.value>.001)sky.phase.value+=dt*Math.min(1,wind.value/detail.value)*(1+.65*c)
  skyTone.copy(grey).multiplyScalar(1-.875*l)
  sky.horizon.value.copy(a[1]).lerp(b[1],t).lerp(skyTone,c*.73)
  sky.zenith.value.copy(a[2]).lerp(b[2],t).lerp(skyTone,.67*c)
  sky.cloudColor.value.copy(a[3]).lerp(b[3],t).lerp(skyTone,.84*c)
  const theta=Math.atan2(630,810)+(h-12)*.265
  const altitude=Math.atan2(890,Math.hypot(630,810))*Math.cos((h-12)*.217)
  sky.solar.value.set(Math.sin(theta),Math.tan(altitude),Math.cos(theta)).normalize()
  sun.color.copy(a[4]).lerp(b[4],t).lerp(white,c*.78)
  sun.intensity=blend(5)*(1-.84*c)
  hemi.color.copy(a[6]).lerp(b[6],t).lerp(cold,c*.43)
  hemi.groundColor.copy(calm).lerp(sunset,1-smoothstep(sun.intensity,.65,2.12)).lerp(nightColor,l)
  hemi.intensity=blend(7)*(1+.39*c)
  scene.environmentIntensity=blend(8)*(1-.16*c)
  renderer.toneMappingExposure=blend(9)*(1+.053*c)
  scene.fog.color.copy(sky.horizon.value).lerp(baseFog,.48*smoothstep(sun.intensity,1.7,2.12))
  scene.fog.density=(1+1.85*m+.16*c)/Math.max(990,dist*(2.45+.62*m))
  sun.position.copy(sky.solar.value)
  sun.position.y=Math.max(.15,sun.position.y)
  sun.position.lerp(moon,smoothstep(l,.58,1)).normalize().multiplyScalar(1357).add(sun.target.position)
  sun.shadow.intensity=1-.69*c-.21*l
  if(sun.castShadow&&elapsed-shadowTime>(quality===2?.16:quality===1?.32:.55)&&lastSun.distanceToSquared(sun.position)>2){
   renderer.shadowMap.needsUpdate=true;shadowTime=elapsed;lastSun.copy(sun.position)
  }
  drops.visible=rain.value>.01
  if(drops.visible){
   drops.position.copy(camera.position)
   drops.geometry.setDrawRange(0,quality===2?6000:quality===1?2700:1000)
  }
  lightPoints()
  if(glow)glow.visible=l>.01
 }
 return {state,sky,rain,wind,sun,pools,setHour,tick,lamps,stats:()=>({lampHeads:lampPoints.length,rain:drops.visible,phase:sky.phase.value,light:sky.lamps.value})}
}

// One recycled volume of short, depth-tested streaks in world space.
function drizzle(camera,phase,rain){
 const vertices=[],ends=[]
 for(let i=0;i<3000;i++){
  const x=Math.random(),y=Math.random(),z=Math.random()
  vertices.push(x,y,z,x,y,z);ends.push(0,1)
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
 geo.setAttribute('tail',new T.Float32BufferAttribute(ends,1))
 const material=new T.ShaderMaterial({
  transparent:true,depthWrite:false,uniforms:{phase,rain,eye:{value:camera.position}},
  vertexShader:`uniform float phase;uniform vec3 eye;attribute float tail;varying float opacity;
   void main(){
    vec3 v=vec3(1.05,-10.-position.x*4.,.44);
    vec3 p=mod(position*36.+phase*v-eye+18.,36.)-18.;
    float edge=max(max(abs(p.x),abs(p.y)),abs(p.z));
    vec4 mv=modelViewMatrix*vec4(p+v*tail*.021,1.);
    opacity=(1.-smoothstep(14.,17.,edge))*smoothstep(1.8,5.,-mv.z)*(1.-tail*.88);
    gl_Position=projectionMatrix*mv;
   }`,
  fragmentShader:`varying float opacity;uniform float rain;void main(){
   gl_FragColor=vec4(.84,.91,1.,opacity*.44*rain);
   #include <colorspace_fragment>
  }`
 })
 const drops=new T.LineSegments(geo,material)
 drops.name='小雨';drops.frustumCulled=false;drops.renderOrder=7;drops.visible=false
 return drops
}
