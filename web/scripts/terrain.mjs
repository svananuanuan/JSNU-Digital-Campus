import fs from 'node:fs'
import {MeshoptSimplifier as S} from 'meshoptimizer'
await S.ready
const get=(k,T)=>new T(Uint8Array.from(fs.readFileSync('.cache/'+k+'.bin')).buffer)
const v=get('v',Float32Array), t=get('t',Uint32Array)
const stats=[]
for(const [i,err] of [0.016,0.045,0.12,0.28].entries()){
 const [out,actual]=S.simplify(t,v,3,18000,err,['ErrorAbsolute','LockBorder'])
 fs.writeFileSync('.cache/ground'+i+'.bin',out)
 stats.push({level:i,triangles:out.length/3,error:actual})
}
fs.writeFileSync('reports/terrain.json',JSON.stringify(stats,null,2))
console.log(stats)
