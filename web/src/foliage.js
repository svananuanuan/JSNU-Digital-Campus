import {Frustum,Matrix4,Sphere,Vector3,Quaternion} from 'three'

// Retain every source transform for collision, shadow and LOD changes. Compact
// only the draw buffer. Padding lets the camera move between culling passes.
export function foliage(camera,batches,state){
 const matrix=new Matrix4(),view=new Frustum(),sphere=new Sphere()
 const eye=new Vector3(),rotation=new Quaternion()
 let valid=false,aspect=0,fov=0,last=0
 function cull(now,force=false){
  if(valid&&!force){
   if(now-last<55)return
   if(aspect===camera.aspect&&Math.abs(fov-camera.fov)<.5&&
    eye.distanceToSquared(camera.position)<9&&Math.abs(rotation.dot(camera.quaternion))>.99985)return
  }
  valid=true;last=now;aspect=camera.aspect;fov=camera.fov
  camera.updateMatrixWorld()
  eye.copy(camera.position);rotation.copy(camera.quaternion)
  view.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
  let visible=0
  for(const inst of batches.values()){
   const rows=inst.userData.rows
   if(!rows)continue
   const attr=inst.instanceMatrix
   let n=0
   for(const row of rows){
    const x=row[12],y=row[13],z=row[14]
    const dist=Math.sqrt((eye.x-x)**2+(eye.y-y)**2+(eye.z-z)**2)
    // Allow extra room for nearby shadows and river reflections.
    sphere.center.set(x,y+4,z);sphere.radius=26+dist*.105
    if(dist>52&&!view.intersectsSphere(sphere))continue
    // The source row ends in a prototype flag after the 16 matrix values.
    for(let j=0;j<16;j++)attr.array[n*16+j]=row[j]
    n++
   }
   inst.visible=n>0;inst.count=n
   if(n){attr.clearUpdateRanges();attr.addUpdateRange(0,n*16);attr.needsUpdate=true}
   visible+=n
  }
  state.visibleInstances=visible
 }
 return cull
}
