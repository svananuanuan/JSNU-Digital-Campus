"""Production QA. Pass an optional base URL without trailing slash."""
from playwright.sync_api import sync_playwright
import json,sys
from pathlib import Path
url=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5174')+'/?qa'
dest=Path('reports')
errors=[];warnings=[]
def log(m):
 if m.type in ('error','warning'):
  dst=errors if m.type=='error' else warnings
  dst.append(m.text)
  if len(dst)<5:print(m.type,m.text[:300])
def report():
 (dest/'browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
def wait():
 page.wait_for_function('web01.ready && !web01.pending || web01.errors.length',timeout=60000)
 assert not page.evaluate('web01.errors')
 page.wait_for_timeout(650)
def capture(k,eye=None,target=None,click=None,ms=1600):
 if eye:
  page.evaluate('''async ([p,t])=>{qa.controls.target.set(...t);qa.camera.position.set(...p);qa.controls.update();await qa.update()}''',[eye,target])
  wait()
 if click:
  page.mouse.click(720,450)
  assert page.evaluate('web01.selected')==click
 elif eye:page.evaluate("document.querySelector('#info').hidden=true")
 perf=page.evaluate("""ms=>new Promise(done=>{
 const frames=[]
 function tick(t){
  frames.push(t)
  if(t-frames[0]<ms)return requestAnimationFrame(tick)
  const intervals=frames.slice(1).map((t,i)=>t-frames[i]).sort((a,b)=>a-b)
  const {triangles,calls,levels,instances}=web01
  const visible=new Set(), textures=new Set()
  let count=0
  qa.scene.traverseVisible(o=>{
   if(o.userData.buildingId)visible.add(o.userData.buildingId)
   if(o.userData.plant)count+=o.count
   if(o.material)for(const k of ['map','normalMap','roughnessMap','aoMap'])if(o.material[k])textures.add(o.material[k].uuid)
  })
  done({averageFPS:intervals.length*1000/(t-frames[0]),frames:intervals.length,elapsedMs:t-frames[0],p95ms:intervals[Math.floor(intervals.length*.95)],calls,triangles,levels,instances,actualInstances:count,buildings:visible.size,textureBindings:textures.size})
 }
 requestAnimationFrame(tick)
})""",ms)
 result['views'][k]=dict(eye=eye,target=target,click=click,**perf)
 report()
 print(k,perf)
 assert perf['actualInstances']==10655 and perf['buildings']==91
 page.screenshot(path=str(dest/(k+'.png')))
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--ignore-gpu-blocklist','--use-angle=d3d11'])
 page=browser.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
 page.on('console',log)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('response',lambda r:errors.append([r.status,r.url]) if r.status>=400 else None)
 page.goto(url,wait_until='networkidle',timeout=90000)
 wait()
 result=dict(url=url,chrome=browser.version,headless=True,viewport=[1440,900],errors=errors,warnings=warnings,views={})
 result['gpu']=page.evaluate('''()=>{const gl=qa.renderer.getContext();return gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL)}''')
 result['loadedMs']=page.evaluate('web01.loadedMs')
 result['initialRequests']=page.evaluate('''()=>performance.getEntriesByType('resource').map(e=>({path:new URL(e.name).pathname,body:e.decodedBodySize,transferred:e.transferSize}))''')
 capture('overview',ms=4000)
 # Real canvas input. Orbit, pan, dolly in and out.
 def pose():return page.evaluate('[qa.camera.position.toArray(),qa.controls.target.toArray(),qa.controls.getDistance()]')
 def drag(button):
  page.mouse.move(818,465);page.mouse.down(button=button)
  page.mouse.move(928,500,steps=14);page.mouse.up(button=button);page.wait_for_timeout(700)
 before=pose();drag('left');rotated=pose();drag('right');panned=pose();page.mouse.wheel(0,-260);page.wait_for_timeout(600);zoomed=pose()
 result['controls']=dict(rotate=before[0]!=rotated[0],pan=rotated[1]!=panned[1],zoom=zoomed[2]<panned[2])
 assert all(result['controls'].values())
 result['orbit']=page.evaluate("""()=>new Promise(done=>{
  const controls=qa.controls,times=[]
  controls.autoRotateSpeed=1.5;controls.autoRotate=true
  function tick(t){
   times.push(t)
   if(t-times[0]<3500)return requestAnimationFrame(tick)
   controls.autoRotate=false
   done({averageFPS:(times.length-1)*1000/(t-times[0]),frames:times.length-1,elapsedMs:t-times[0],calls:web01.calls})
  }
  requestAnimationFrame(tick)
 })""")
 page.wait_for_timeout(900)
 capture('medium',[128,165,169],[-75,14,0])
 capture('clock',[54,42,67],[-75,22,0],'T02',3000)
 capture('river',[-282,53,152],[-339,-1,56])
 capture('gate',[110,12,13],[62,0,-2],'F18')
 capture('library',[72,46,-52],[-7,14,-136],'L01')
 capture('full',[362,1150,1250],[-835,8,138])
 # Parse every GLB in the actual runtime, including collision files kept off scene.
 result['parsed']=page.evaluate("""async ()=>{
  const files=(await (await fetch('data/campus_manifest.json')).json()).files
  let count=0
  for(const f of files){
   const g=await qa.load(f)
   let n=0
   g.traverse(o=>{if(o.isMesh)n++})
   if(n!==f.meshes)throw Error(f.path+" mesh count")
   count++
  }
  return count
 }""")
 result['textures']=page.evaluate("Array.from(new Set(performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.endsWith('.ktx2'))))")
 report()
 print('parsed',result['parsed'],'errors',errors,'warnings',warnings)
 assert not errors and not page.evaluate('web01.errors')
 page.close()
 test=browser.new_page()
 test.route('**/models/terrain/campus_L2.glb',lambda r:r.fulfill(status=404,body='intentional QA failure'))
 test.goto(url,wait_until='networkidle')
 test.wait_for_selector('#error:visible')
 result['isolated404']=test.locator('#error').inner_text()[:270]
 report()
 browser.close()


