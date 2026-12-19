// Automatic mode samples rendered frames only. Two poor windows to step down,
// five good windows to step up, with a longer hold after a failed upgrade.
export function qualityController(prefs,change){
 const touch=matchMedia('(pointer:coarse)')
 const cores=navigator.hardwareConcurrency||4,ram=navigator.deviceMemory||6
 const constrained=cores<=4||ram<=3
 const mobile=()=>touch.matches||innerWidth<720
 const initial=()=>constrained?0:mobile()||cores<6?1:2
 let level=initial(),windows=0,seconds=0,frames=0,hold=5,previous=prefs.quality
 const manual={low:0,medium:1,high:2}
 const get=()=>manual[prefs.quality]??level
 function reset(){
  windows=seconds=frames=0
  if(previous!==prefs.quality){level=initial();previous=prefs.quality}
  hold=5
 }
 function observe(dt){
  if(prefs.quality!=='auto'||dt<=0||dt>.5)return
  if(hold>0){hold-=dt;return}
  seconds+=dt;frames++
  if(seconds<2)return
  const fps=frames/seconds
  frames=seconds=0
  if(fps<(level===2?43:29))windows=Math.min(0,windows)-1
  else if(fps>(level===0?42:56))windows=Math.max(0,windows)+1
  else windows=0
  const max=constrained?1:2
  const next=windows<=-2?Math.max(0,level-1):windows>=5?Math.min(max,level+1):level
  if(next!==level){
   hold=next<level?22:8
   level=next;windows=0;change()
  }
 }
 function ratio(){
  const q=get(),coarse=touch.matches
  const max=(coarse?[.94,1.25,1.6]:[1,1.35,1.8])[q]
  const pixels=(coarse?[760000,1400000,2350000]:[1600000,3000000,4800000])[q]
  return Math.min(max,devicePixelRatio*prefs.ratio,Math.sqrt(pixels/(innerWidth*innerHeight)))
 }
 return {get,reset,observe,ratio}
}
