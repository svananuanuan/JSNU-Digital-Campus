import {BufferGeometry,Float32BufferAttribute,Mesh,ShaderMaterial,DoubleSide,Vector3,Scene} from 'three'
import type {Ground} from './ground'
import type {Route} from './routing'

// One strip with distance UVs. The shader animates chevrons without rebuilding geometry.
export function ribbon(scene:Scene,g:Ground,route:Route){
 const xyz:number[]=[],uv:number[]=[],ix:number[]=[]
 const {points,marks}=route
 let row=0
 for(let i=1;i<points.length;i++){
  const a=points[i-1],b=points[i],n=Math.max(1,Math.ceil(a.distanceTo(b)/.24))
  const side=new Vector3(b.z-a.z,0,a.x-b.x).normalize()
  for(let j=0;j<=n;j++){
   const t=j/n,p=a.clone().lerp(b,t),s=marks[i-1]+(marks[i]-marks[i-1])*t
   const y=g.height(p.x,p.z)
   for(let k=-1;k<=1;k++){
    const v=p.clone().addScaledVector(side,k*.39),h=g.height(v.x,v.z,y)
    xyz.push(v.x,(Math.abs(y-h)<.3?h:y)+.043,v.z)
    uv.push(k,s)
   }
   if(row)for(let m=0;m<2;m++){
    const k=row*3+m;ix.push(k-3,k-2,k,k,k-2,k+1)
   }
   row++
  }
 }
 const geo=new BufferGeometry()
 geo.setAttribute('position',new Float32BufferAttribute(xyz,3))
 geo.setAttribute('uv',new Float32BufferAttribute(uv,2));geo.setIndex(ix)
 const mat=new ShaderMaterial({
  transparent:true,side:DoubleSide,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-3,polygonOffsetUnits:-4,
  uniforms:{time:{value:0},progress:{value:0}},
  vertexShader:`varying vec2 st;
  void main(){st=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec2 st;
   uniform float time,progress;
   void main(){
    float x=abs(st.x);
    float a=abs(mod(st.y-time+x*.31,3.5)-1.75);
    float arrow=(1.-smoothstep(.09,.13,a))*(1.-smoothstep(.61,.69,x));
    vec3 base=vec3(.034,.188,.922);
    gl_FragColor=vec4(mix(base,vec3(1.),max(arrow,smoothstep(.88,.96,x))),st.y<progress-.8?.27:.88);
    #include <colorspace_fragment>
   }`
 })
 const mesh=new Mesh(geo,mat)
 mesh.renderOrder=4;mesh.name='步行导航'
 scene.add(mesh)
 return {mesh,update(t:number){mat.uniforms.time.value=t;mat.uniforms.progress.value=route.progress},
  dispose(){scene.remove(mesh);geo.dispose();mat.dispose()}}
}
