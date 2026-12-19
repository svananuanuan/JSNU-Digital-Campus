"""WEB03 production browser checks. Run from project root with Python Playwright + Chrome."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json, sys, math, time, collections

out=Path(sys.argv[2] if len(sys.argv)>2 else 'reports/web03')
out.mkdir(parents=True,exist_ok=True)
site=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5174/campus/').rstrip('/')+'/?qa'
result={'site':site,'checks':{},'routes':{},'spawns':{},'fps':{},'errors':[],'warnings':[]}
def save():
 (out/'browser.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
def check(name,test):
 result['checks'][name]=bool(test)
 print(name,bool(test),flush=True)
 save()
def shot(name):
 page.screenshot(path=str(out/(name+'.png')))
def wait(phase):
 page.wait_for_function("qa.walk.phase==='"+phase+"'&&!qa.state.busy")
 page.wait_for_timeout(190)
def launch(mobile):
 global page,E,K
 page=browser.new_page(viewport={'width':390,'height':844} if mobile else {'width':1440,'height':900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce' if mobile else 'no-preference')
 E=page.evaluate
 K=page.keyboard
 page.on('pageerror',lambda e:result['errors'].append(str(e)[:400]))
 page.on('console',lambda m:result[m.type+'s'].append(m.text[:350]) if m.type in ('warning','error') else None)
 page.on('response',lambda r:result['errors'].append([r.status,r.url]) if r.status>=400 else None)
 page.goto(site,wait_until='networkidle')
 page.wait_for_function('window.qa?.state.ready')
 page.click('#enter')
 page.wait_for_function('!qa.moving&&!qa.state.busy')
 page.wait_for_timeout(560)
def measure(name,duration=3100):
 result['fps'][name]=E("""ms=>new Promise(done=>{
 let ts=[],frames=qa.state.frames
 function sample(t){
  ts.push(t)
  if(t-ts[0]<ms)return requestAnimationFrame(sample)
  const elapsed=t-ts[0],diff=ts.slice(1).map((n,i)=>n-ts[i]).sort((a,b)=>a-b)
  done({frames:qa.state.frames-frames,ms:elapsed,FPS:(ts.length-1)*1000/elapsed,p95ms:diff[Math.floor(diff.length*.95)],
    drawCalls:qa.renderer.info.render.calls,triangles:qa.renderer.info.render.triangles,levels:qa.state.levels,instances:qa.state.instances})
 }
 requestAnimationFrame(sample)
})""",duration)
 print(name,result['fps'][name]['FPS'],flush=True);save()
def pos():return E("qa.walk.pos.toArray()")
def pose():return E('[qa.camera.position.toArray(),qa.controls.target.toArray(),qa.camera.fov,qa.camera.near,qa.camera.quaternion.toArray()]')
def route(name,params):
 data=E("""([x,z,dx,dz,n])=>{
let g=qa.walk.ground,p=qa.walk.pos.clone().set(x,g.height(x,z),z),start=p.toArray(),max=0,min=p.y,high=p.y,bridges=0
for(let i=0;i<n;i++){
 let y=p.y;g.move(p,dx,dz);max=Math.max(max,Math.abs(p.y-y));min=Math.min(min,p.y);high=Math.max(high,p.y);if(g.bridge)bridges++
}
return [start,p.toArray(),min,high,max,bridges].flat().map(t=>+t.toFixed(3))
}""",params)
 result['routes'][name]={'input':params,'from':data[:3],'to':data[3:6],'minY':data[6],'maxY':data[7],'maxStep':data[8],'deckSamples':data[9]}
 print(name,data,flush=True)
 return data
def geometry():
 for key,start,z,length in [('F23',-331,-144.2,64),('F24',-368,56,62)]:
  for direction in [1,-1]:
   x=start if direction==1 else start+length
   data=route(key+' '+str(direction),[x,z,direction*.05,0,length*20])
   check(key+' crossing '+str(direction),abs(data[3]-x-direction*length)<.01 and data[6]>0 and data[8]<.10 and data[9]>600)
 rails=route('railing',[-337,56,0,.05,220])
 check('bridge railing',59<rails[5]<62)
 river=route('river',[-300,0,-.05,0,1000])
 check('bank',-315<river[3]<-300 and E('Number.isNaN(qa.walk.ground.height(-326,0))'))
 edge=route('edge',[70,42,.05,0,1900])
 check('campus boundary',90<edge[3]<101 and E('!qa.walk.ground.inside(120,42)'))
 wall=route('H02',[-376,-61,0,-.05,600])
 slide=route('H02 slide',[-376,-61,.015,-.05,600])
 check('wall and sliding',-77<wall[5]<-74 and -77<slide[5]<-74 and slide[3]>wall[3]+7)
 trunk=route('tree',[-96.669388,52.028851,-4,0,1])
 check('tree and large displacement',-98.37<trunk[3]<-97.9)
 slope=route('F06 down',[-907.4,244,.0372,.0329,1000])
 up=route('F06 up',[-870.2,276.9,-.0372,-.0329,1000])
 check('western slope',slope[1]-slope[4]>2 and math.dist(up[3:6],slope[:3])<.01 and math.dist(up[:3],slope[3:6])<.01 and max(up[8],slope[8])<.02)
def desktop():
 launch(False)
 result.update(chrome=browser.version,gpu=E("""()=>{let gl=qa.renderer.getContext();return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}"""))
 E("window.original=qa.scene;window.gl=qa.renderer.getContext()")
 shot('panorama')
 before=pose()
 page.click('#walkMode')
 page.wait_for_function("qa.walk.phase==='down'")
 page.wait_for_timeout(250)
 mid=pose()
 wait('walk')
 check('camera descent',1.65<mid[0][1]<before[0][1] and pose()[2]==70)
 check('lock',E('document.pointerLockElement===document.querySelector("#campus")'))
 result['default']=pos()
 check('east gate',pos()[0]==32 and abs(pose()[0][1]-pos()[1]-1.65)<.01)
 result['index']=E('({boxes:qa.walk.ground.boxes.size,trees:qa.walk.ground.treeCount,cells:qa.walk.ground.bins.size})')
 shot('guide')
 def travel(code,fast=False):
  start=pos()
  if fast:K.down('Shift')
  K.down(code);page.wait_for_timeout(1050);K.up(code)
  if fast:K.up('Shift')
  page.wait_for_timeout(340)
  return math.dist(start,pos())
 normal=travel('w');fast=travel('w',True)
 result['metres']={'walk':normal,'fast':fast}
 check('W and Shift',1.25<normal<2.25 and 3.9<fast<5.7)
 check('ASD',all(1.2<travel(c)<2.3 for c in 'asd'))
 shot('walking')
 K.down('w');measure('desktop moving 1440x900');K.up('w')
 page.wait_for_timeout(390)
 old=pos();K.press('r');page.wait_for_timeout(150)
 check('R',math.dist(old,pos())>.2)
 old=E('qa.walk.yaw')
 page.mouse.move(440,400);page.mouse.move(520,420,steps=6)
 page.wait_for_timeout(150)
 check('pointer look',abs(old-E('qa.walk.yaw'))>.01)
 K.press('Escape');page.wait_for_timeout(290)
 old=pos();K.down('w');page.wait_for_timeout(350);K.up('w')
 check('escape stops',E('qa.walk.paused&&!document.pointerLockElement') and pos()==old)
 shot('paused')
 page.click('[data-action=settings]')
 page.locator('[name=sensitivity]').evaluate("e=>{e.value=1.4;e.dispatchEvent(new Event('input',{bubbles:true}))}")
 page.click('#settings [data-action=close]')
 check('sensitivity saved',E("JSON.parse(localStorage['cloud-jsnu.preferences.v2']).sensitivity===1.4"))
 with page.expect_download() as download:
  page.click('[data-action=shot]')
 check('screenshot',download.value.path().stat().st_size>2000)
 page.click('#resume');page.wait_for_timeout(250)
 check('resume',E('!qa.walk.paused') and travel('d')>1)
 K.press('h');check('hide',not page.locator('#explore').is_visible());K.press('h')
 E('qa.walk.pos.y=-300');page.wait_for_timeout(150)
 check('invalid position recovery',pos()[1]>-10)
 K.down('w')
 E("window.dispatchEvent(new Event('blur'))")
 page.wait_for_timeout(125)
 old=pos();page.wait_for_timeout(280);K.up('w')
 check('blur stops held key',pos()==old and E('qa.walk.paused'))
 geometry()
 K.press('f');wait('idle')
 after=pose()
 result['orbit']=[before,after]
 check('restore orbit',all(math.dist(before[i],after[i])<.00001 for i in [0,1,4]) and before[2:4]==after[2:4])
 page.emulate_media(reduced_motion='reduce')
 K.press('f');wait('walk')
 check('nearby re-entry',math.dist(pos(),before[1])<55)
 K.press('f');wait('idle')
 page.click('[data-action=spots]');shot('places')
 ids=page.locator('[data-spawn]').evaluate_all('items=>items.map(e=>e.dataset.spawn)')
 check('13 entries',len(set(ids))==13)
 for i,id in enumerate(ids):
  if i:page.click('[data-action=spots]')
  page.click('[data-spawn="'+id+'"]')
  wait('walk')
  details=E("""()=>{
   let w=qa.walk,g=w.ground,p=w.pos
   return {pos:p.toArray(),ground:g.height(p.x,p.z),eye:qa.camera.position.y-p.y,clear:g.clear(p.x,p.z),aim:document.querySelector('#aimName').textContent,
   free:[0,1,2,3].map(i=>{let q=p.clone();g.move(q,Math.sin(i*Math.PI/2),Math.cos(i*Math.PI/2));return p.distanceTo(q)})}
  }""")
  result['spawns'][id]=details
  check('spawn '+id,details['clear'] and abs(details['eye']-1.65)<.001 and abs(details['pos'][1]-details['ground'])<.01 and min(details['free'])>.65)
  page.screenshot(path=str(out/(id+'.jpg')),quality=84)
  if id=='T02':
   K.press('e')
   check('identify',E('document.querySelector("#placeTitle").textContent')=='钟楼' and E('qa.walk.paused'))
   page.click('#closeInfo')
  if id=='F17':measure('desktop bridge 1440x900')
  if id=='F06':measure('desktop west 1440x900')
  K.press('f');wait('idle')
 check('reuse',E('qa.scene===original && gl===qa.renderer.getContext() && qa.state.instances===10655'))
 paths=E("performance.getEntriesByType('resource').filter(r=>r.name.endsWith('.glb')).map(r=>r.name)")
 result['glbRequests']=len(paths)
 check('no duplicate glb',len(set(paths))==len(paths))
 page.close()
def mobile():
 launch(True)
 page.tap('#walkMode');wait('walk')
 shot('touch-portrait')
 session=page.context.new_cdp_session(page)
 def touch(action,points):
  session.send('Input.dispatchTouchEvent',{'type':'touch'+action,'touchPoints':[{'id':i,'x':x,'y':y} for i,x,y in points]})
 def point(id,i):
  rect=page.locator(id).bounding_box()
  return [i,rect['x']+rect['width']/2,rect['y']+rect['height']/2]
 stick=point('#stick',1);fast=point('#sprint',2);look=[3,240,347]
 start=pos();yaw=E('qa.walk.yaw')
 touch('Start',[stick,fast,look])
 stick[2]-=35;look[1]+=45
 touch('Move',[stick,fast,look]);page.wait_for_timeout(870)
 check('multitouch sprint and look',math.dist(start,pos())>2.6 and abs(E('qa.walk.yaw')-yaw)>.07)
 measure('Chrome touch emulation 390x844',2300)
 touch('End',[])
 page.wait_for_timeout(560)
 old=pos();page.wait_for_timeout(310)
 check('touch release',math.dist(old,pos())<.01)
 page.set_viewport_size({'width':844,'height':390})
 page.wait_for_timeout(420)
 shot('touch-landscape')
 page.tap('#recover')
 check('touch recovery',math.dist(old,pos())>.1)
 page.tap('#panMode')
 wait('idle')
 check('touch exit',E('qa.controls.enabled'))
 page.close()
with sync_playwright() as pw:
 browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 try:
  desktop()
  mobile()
  check('no console or HTTP errors',not result['errors'])
 finally:
  save()
  browser.close()
 if not all(result['checks'].values()):sys.exit(1)
