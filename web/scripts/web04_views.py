"""Build WEB04 camera and walking presets against WEB03's live collision grid."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,base64,subprocess,sys
out=Path('public/views/places')
out.mkdir(exist_ok=True,parents=True)
scenes=json.loads(subprocess.check_output(['node','--input-type=module','-e',"import {scenes} from './src/places.js';console.log(JSON.stringify(scenes))"]))
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 a=b.new_page(viewport={'width':1280,'height':800},reduced_motion='reduce')
 a.goto((sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5174/campus/')+'?qa',wait_until='networkidle')
 a.wait_for_function('window.qa?.state.ready')
 a.click('#enter');a.wait_for_function("!qa.moving")
 a.keyboard.press('f');a.wait_for_function("qa.walk.phase==='walk'")
 a.keyboard.press('f');a.wait_for_function("qa.walk.phase==='idle'")
 a.set_viewport_size({'width':720,'height':450})
 plans=a.evaluate("""scenes=>{
 const g=qa.walk.ground,plans={},v=qa.walk.pos.clone(),d=v.clone(),tmp=v.clone()
 for(const s of scenes){
  const {pos,yaw,pitch}=g.spawn(s.id,v,0,false)
  plans[s.id]={pose:s.pose,walkSpawn:{position:pos.toArray(),yaw,pitch},image:'views/'+s.id+'.jpg'}
 }
 for(const [id,rec] of qa.records){
  if(plans[id])continue
  const [a,b]=rec.bbox,at=a.map((n,i)=>(n+b[i])/2),w=b[0]-a[0],h=b[1]-a[1],l=b[2]-a[2]
  let best=-Infinity,walkSpawn=null
  for(let side=0;side<4;side++)for(let t of [.5,.33,.67,.17,.83])for(let r of [12,18,8,25,5,32,3]){
   const x=side<2?a[0]+t*w:side===2?b[0]+r:a[0]-r
   const z=side>=2?a[2]+t*l:side===0?b[2]+r:a[2]-r
   if(!g.clear(x,z))continue
   let y=g.height(x,z),road=g.road
   if(Math.abs(y-rec.position[1])>12)continue
   v.set(x,y+1.65,z)
   d.fromArray(at).sub(v).normalize()
   if(g.look(v,d)!==id)continue
   let free=true
   for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){
    tmp.set(x,y,z);g.move(tmp,dx,dz)
    if(Math.hypot(tmp.x-x,tmp.z-z)<.85)free=false
   }
   if(!free)continue
   const score=(road?25:0)-Math.abs(18-r)*.6-15*Math.abs(t-.5)+(side===0?3:0)
   if(score>best){
    best=score
    walkSpawn={position:[x,y,z],yaw:Math.atan2(-d.x,-d.z),pitch:Math.asin(d.y)}
   }
  }
  const angle=(walkSpawn?.yaw??0)+.32
  const dist=Math.max(34,1.26*Math.hypot(w,h,l))
  const eye=[at[0]+Math.sin(angle)*dist*.74,at[1]+dist*.68,at[2]+Math.cos(angle)*dist*.74]
  plans[id]={pose:[eye,at],walkSpawn,image:'views/places/'+id+'.webp'}
 }
 return plans}""",scenes)
 Path('reports/web04/presets.json').write_text(json.dumps(plans,ensure_ascii=False,indent=1),encoding='utf8')
 print('plans',len(plans),'no walk',[i for i,p in plans.items() if not p['walkSpawn']])
 for id,row in plans.items():
  if not row['image'].endswith('.webp'):continue
  dst=Path('public')/row['image']
  if dst.exists():continue
  a.wait_for_function("!qa.state.busy")
  url=a.evaluate("""async ([id,pose])=>{
   qa.setPose(pose);qa.controls.update();qa.limit();await qa.update()
   await new Promise(requestAnimationFrame)
   qa.renderer.render(qa.scene,qa.camera)
   return qa.renderer.domElement.toDataURL('image/webp',.83)
  }""",[id,row['pose']])
  dst.write_bytes(base64.b64decode(url.split(',')[1]))
  print(id,dst.stat().st_size)
 b.close()
