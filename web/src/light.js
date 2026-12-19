import {atmosphere} from './atmosphere.js'
import * as T from 'three'
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js'

const skyFragment=`
varying vec3 direction;
uniform float phase,cover,lamps;
uniform vec3 horizon,zenith,cloudColor,solar;
float hash(vec2 p){
 vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
 p3+=dot(p3,p3.yzx+33.33);
 return fract((p3.x+p3.y)*p3.z);
}
float noise(vec2 p){
 vec2 i=floor(p),f=fract(p);
 f=f*f*(3.-2.*f);
 return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float clouds(vec2 p){
 float n=0.,a=.53;
 for(int i=0;i<6;i++){n+=noise(p)*a;p=mat2(1.7,1.2,-1.2,1.7)*p+4.13;a*=.5;}
 return n;
}
void main(){
 vec3 d=normalize(direction);
 float h=max(d.y,0.);

 vec3 col=mix(horizon,zenith,1.-exp(-h*4.8));
 vec2 p=d.xz/(h+.095)*1.5+vec2(phase*.004,2.);
 float cloud=smoothstep(.46-.32*cover,.79-.25*cover,clouds(p))*smoothstep(.01,.17,h);
 vec2 stars=d.xz/(h+.23)*320.;
 float star=step(.993,hash(floor(stars)))*(1.-smoothstep(.02,.22,length(fract(stars)-.5)));
 col+=vec3(.58,.73,.95)*star*lamps*smoothstep(.08,.34,h);
 col=mix(col,cloudColor,.88*cloud);
 float facing=max(0.,dot(solar,d));
 float sunset=(1.-smoothstep(.06,.63,solar.y))*(1.-lamps);
 col+=vec3(1.,.58,.21)*sunset*(.65*pow(facing,13.)+1.7*pow(facing,540.))*(1.-cover);
 float disc=smoothstep(.99978,.99987,facing)*smoothstep(-.03,.03,d.y);
 col+=vec3(2.5,1.62,.84)*disc*sunset*(1.-cloud)*(1.-cover);
 gl_FragColor=vec4(col,1.);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`
export function lighting(scene,camera,renderer,prefs){
 const climate=atmosphere(scene,camera,renderer)
 const {sun,sky:uniforms,wind,rain}=climate
 const {phase,horizon,lamps}=uniforms
 const sky=new T.Mesh(new T.SphereGeometry(4000,32,16),new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,fog:false,uniforms,
  vertexShader:'varying vec3 direction;void main(){direction=position;gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}',
  fragmentShader:skyFragment
 }))
 sky.renderOrder=-10
 scene.add(sky)
 scene.fog=new T.FogExp2(0xc4dce8,.00124)
 let lightingMap
 function bakeSky(){
  const envGen=new T.PMREMGenerator(renderer)
  const env=new T.Scene()
  const dome=sky.clone()
  dome.position.set(0,0,0);env.add(dome)
  lightingMap?.dispose()
  lightingMap=envGen.fromScene(env,.03,.1,4900)
  scene.environment=lightingMap.texture
  envGen.dispose()
 }
 bakeSky()
 scene.environmentIntensity=.54
 renderer.toneMapping=T.NeutralToneMapping
 renderer.toneMappingExposure=1.03

 sun.castShadow=true
 renderer.shadowMap.type=T.PCFSoftShadowMap
 renderer.shadowMap.autoUpdate=false
 sun.shadow.bias=-.000095
 sun.shadow.normalBias=.22
 let size=0
 function shadows(target,quality){
  renderer.shadowMap.enabled=sun.castShadow=prefs.shadows
  const res=(matchMedia('(pointer:coarse)').matches?[512,1024,2048]:[768,1536,3072])[quality]
  if(res!==size){
   sun.shadow.map?.dispose();sun.shadow.map=null
   sun.shadow.mapSize.set(res,res);size=res
  }
  const width=T.MathUtils.clamp(camera.position.distanceTo(target)*.91,103,960)
  sun.position.sub(sun.target.position).add(target)
  sun.target.position.copy(target)
  Object.assign(sun.shadow.camera,{left:-width,right:width,top:width,bottom:-width,near:10,far:3000})
  sun.shadow.camera.updateProjectionMatrix()
  renderer.shadowMap.needsUpdate=true
 }
 // One low-resolution planar reflection is shared by the river chunks.
 const water=[],refCamera=new T.PerspectiveCamera(),reflect=new T.WebGLRenderTarget(512,320,{type:T.HalfFloatType})
 const projection={value:new T.Matrix4()},strength={value:0}
 const frustum=new T.Frustum(),vp=new T.Matrix4()
 const point=new T.Vector3(),plane=new T.Plane(),clip=new T.Vector4(),q=new T.Vector4()
 let level,last=-1
 function surface(obj,kind){
  const mat=obj.material
  // Blend the edges of the survey into the same horizon colour as the sky.
  if(mat.name==='terrain'){
   mat.onBeforeCompile=s=>{
    s.uniforms.horizon=horizon
    s.fragmentShader='uniform vec3 horizon;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
      vec2 outside=min(vMapUv,1.-vMapUv)*vec2(2230.9,1354.4);
      float border=smoothstep(0.,83.,min(outside.x,outside.y));
      outgoingLight=mix(horizon,outgoingLight,border);
      #include <opaque_fragment>`)
   }
  }
  if(mat.name==='vegetation'){
   mat.roughness=.96
   mat.color.setRGB(.88,.99,1.36)
   mat.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{phase,wind})
    s.vertexShader='uniform float phase,wind;\n'+s.vertexShader.replace('#include <begin_vertex>',`
     #include <begin_vertex>
     #ifdef USE_INSTANCING
      float angle=phase*1.16+dot(instanceMatrix[3].xz,vec2(.16,.09));
      transformed.xz+=vec2(sin(angle)+.35*sin(2.1*angle),cos(.83*angle))*.075*wind*smoothstep(.55,6.,position.y);
     #endif`)
    s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\ndiffuseColor.rgb=mix(diffuseColor.rgb,vec3(.047,.116,.062),.18);')
   }
  }
  if(mat.name==='glass'){mat.roughness=.29;mat.metalness=.24;mat.opacity=.88}
  if((kind==='roads'||kind==='landscape')&&['road','grass','stone'].includes(mat.name)){
   mat.onBeforeCompile=s=>{
    Object.assign(s.uniforms,{pools:climate.pools,lamps})
    s.vertexShader='varying vec2 lampUV;\n'+s.vertexShader.replace('#include <project_vertex>',`
     #include <project_vertex>
     lampUV=(position.xz+vec2(410.,245.))/512.;`)
    s.fragmentShader='uniform float lamps;uniform sampler2D pools;varying vec2 lampUV;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
     outgoingLight+=diffuseColor.rgb*vec3(1.36,.78,.32)*lamps*texture2D(pools,lampUV).r;
     #include <opaque_fragment>`)
   }
  }
  if(mat.name==='night'&&kind==='landscape')climate.lamps(obj)
  if(mat.name==='night'||mat.name==='glass'||kind==='landmarks'&&['solid','brick','stone'].includes(mat.name)){
   const mode=mat.name==='glass'?'window':mat.name==='night'?'lamp':'accent'
   mat.customProgramCacheKey=()=>mode
   mat.onBeforeCompile=s=>{
    s.uniforms.lamps=lamps
    s.vertexShader='varying vec3 worldP;\n'+s.vertexShader.replace('#include <project_vertex>',`
     #include <project_vertex>
     worldP=(modelMatrix*vec4(transformed,1.)).xyz;`)
    const effect={
     window:`
      vec2 grid=vec2((worldP.x+worldP.z)*.41,worldP.y*.303);
      vec2 uv=fract(grid);
      float lit=fract(sin(dot(floor(grid),vec2(12.9898,78.233)))*43758.5453);
      float mask=step(.53,lit)*step(.09,uv.x)*step(.29,uv.y)*step(uv.y,.94);
      outgoingLight+=lamps*mask*mix(vec3(.8,.44,.145),vec3(.73,.77,.62),step(.92,lit));`,
     lamp:'outgoingLight+=lamps*vec3(2.9,1.66,.56);',
     accent:`
      float pool=pow(.5+.5*cos((worldP.x+worldP.z)*.68),3.);
      float height=exp(-abs(worldP.y-5.)*.064);
      float tower=1.-smoothstep(6.,16.,length(worldP.xz-vec2(-74.,0.)));
      outgoingLight+=vec3(.88,.44,.145)*lamps*(.43*pool*height+.34*tower)*diffuseColor.rgb;`
    }
    s.fragmentShader='uniform float lamps;varying vec3 worldP;\n'+s.fragmentShader.replace('#include <opaque_fragment>',effect[mode]+'\n#include <opaque_fragment>')
   }
  }
  if(mat.name!=='water')return
  water.push(obj)
  obj.renderOrder=1
  obj.geometry.computeBoundingBox()
  level=obj.geometry.boundingBox.max.y
  mat.roughness=.58;mat.metalness=.055;mat.opacity=.95
  mat.onBeforeCompile=s=>{
   Object.assign(s.uniforms,{phase,rain,projection,reflection:{value:reflect.texture},strength})
   s.vertexShader='varying vec3 surfacePos;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nsurfacePos=(modelMatrix*vec4(transformed,1.)).xyz;')
   s.fragmentShader='varying vec3 surfacePos; uniform float phase,strength,rain; uniform sampler2D reflection; uniform mat4 projection;\n'+s.fragmentShader
   s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
    vec4 clip=projection*vec4(surfacePos,1.);
    vec2 uv=clip.xy/clip.w*.5+.5;
    vec2 ripples=texture2D(normalMap,vNormalMapUv*.4+vec2(.017,-.027)*phase).rg-.5;
    uv+=(.11+.15*rain)*ripples+.0018*vec2(sin(phase*1.7+surfacePos.z*2.3),cos(phase*.85+surfacePos.x*1.6));
    float fresnel=pow(1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.),2.);
    vec3 reflected=texture2D(reflection,clamp(uv,.002,.998)).rgb;
    float glint=pow(max(0.,dot(normalize(vec3(ripples.x*1.7,1.,ripples.y*1.7)),normalize(vViewPosition))),24.);
    outgoingLight=mix(outgoingLight*vec3(.89,1.17,1.36),reflected,strength*(.15+.47*fresnel));
    outgoingLight+=vec3(.026,.047,.056)*glint;
    #include <opaque_fragment>`)
  }
 }
 const target=new T.WebGLRenderTarget(1,1,{type:T.HalfFloatType})
 const output=new OutputPass();output.renderToScreen=true
 const sizePx=new T.Vector2()
 let lastFrame=0
 function render(t,dist,quality){
  climate.tick(Math.min(.1,t-lastFrame),dist,quality)
  lastFrame=t
  sky.position.copy(camera.position)

  camera.updateMatrixWorld()
  frustum.setFromProjectionMatrix(vp.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
  strength.value=0
  if(quality>0&&dist<520&&water.some(o=>frustum.intersectsObject(o))&&camera.position.y>level){
   if(t-last>(quality===1?.19:.08)||last<0){
    const width=quality===1?288:512
    reflect.setSize(width,width*5/8)
    camera.getWorldDirection(point).add(camera.position)
    refCamera.copy(camera)
    refCamera.position.y=2*level-camera.position.y
    point.y=2*level-point.y
    refCamera.up.set(0,-1,0)
    refCamera.lookAt(point)
    refCamera.updateMatrixWorld()
    // Clip the reflected view against the plane of the river.
    plane.setComponents(0,1,0,-level).applyMatrix4(refCamera.matrixWorldInverse)
    clip.set(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant)
    const m=refCamera.projectionMatrix.elements
    q.set((Math.sign(clip.x)+m[8])/m[0],(Math.sign(clip.y)+m[9])/m[5],-1,(1+m[10])/m[14])
    clip.multiplyScalar(2/clip.dot(q))
    m[2]=clip.x;m[6]=clip.y;m[10]=clip.z+1;m[14]=clip.w
    projection.value.multiplyMatrices(refCamera.projectionMatrix,refCamera.matrixWorldInverse)
    water.forEach(o=>o.visible=false)
    const layer=refCamera.layers.mask
    refCamera.layers.disable(1)
    renderer.setRenderTarget(reflect)
    renderer.render(scene,refCamera)
    renderer.setRenderTarget(null)
    water.forEach(o=>o.visible=true)
    refCamera.layers.mask=layer
    last=t
   }
   strength.value=Math.min(1,(520-dist)/100)
  }
  if(prefs.aa){
   if(target.width!==1)target.setSize(1,1)
   renderer.render(scene,camera)
  }
  else{
   renderer.getDrawingBufferSize(sizePx)
   target.setSize(sizePx.x,sizePx.y)
   renderer.setRenderTarget(target);renderer.render(scene,camera);renderer.setRenderTarget(null)
   output.render(renderer,null,target)
  }
 }
 // Detach old WebGL resource listeners while the lost context is still inert.
 function releaseTargets(){
  reflect.dispose();target.dispose()
  lightingMap?.dispose();lightingMap=null
  sun.shadow.map?.dispose();sun.shadow.map=null
 }
 function restore(){
  last=-1;size=0
  renderer.shadowMap.type=T.PCFSoftShadowMap
  renderer.shadowMap.autoUpdate=false
  bakeSky()
 }
 return {surface,render,shadows,releaseTargets,restore,climate}
}


