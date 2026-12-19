from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,time,json,math
out=Path(sys.argv[2] if len(sys.argv)>2 else 'reports/web04')
out.mkdir(parents=True,exist_ok=True)
site=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5174/campus/').rstrip('/')+'/?qa'
r={'checks':{},'errors':[],'warnings':[],'search':{},'site':site}
def save():
 (out/'browser.json').write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
def check(name,ok):
 r['checks'][name]=bool(ok);print(name,bool(ok),flush=True);save()
def shot(name):
 a.wait_for_timeout(275);a.screenshot(path=str(out/(name+'.png')))
def wait():
 a.wait_for_function('!qa.moving&&!qa.state.busy')
 a.wait_for_timeout(270)
def enter():
 a.goto(site,wait_until='networkidle')
 a.wait_for_function('window.qa?.state.ready',timeout=50000)
 a.click('#enter');wait()
def launch(mobile=False):
 global a,E,K
 a=b.new_page(viewport={'width':390,'height':844} if mobile else {'width':1440,'height':900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
 a.set_default_timeout(8500)
 a.on('pageerror',lambda e:(print('ERR',str(e)[:250]),r['errors'].append(str(e)[:350])))
 a.on('console',lambda m:r[m.type+'s'].append(m.text[:280]) if m.type in ('warning','error') else None)
 a.on('response',lambda res:r['errors'].append([res.status,res.url]) if res.status>=400 else None)
 E=a.evaluate; K=a.keyboard
 enter()
p=sync_playwright().start()
b=p.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
launch()
def search(s):
 a.fill('#query',s)
 a.wait_for_timeout(50)
 return a.locator('#suggestions [data-id]').evaluate_all('items=>items.map(b=>b.dataset.id)')
def detail(s):
 search(s);K.press('Enter');wait()
def close():
 a.click('#closeInfo')
def pose():return E('[qa.camera.position.toArray(),qa.controls.target.toArray()]')
def same(p,q):return max(math.dist(a,b) for a,b in zip(p,q))<.001
def fps(key):
 r[key]=E("""()=>new Promise(resolve=>{
  const t=[]
  function frame(n){
   t.push(n)
   if(n-t[0]<3000)return requestAnimationFrame(frame)
   const gaps=t.slice(1).map((v,i)=>v-t[i]).sort((a,b)=>a-b)
   resolve({frames:t.length-1,ms:n-t[0],FPS:(t.length-1)*1000/(n-t[0]),p95ms:gaps[Math.floor(gaps.length*.95)],calls:qa.renderer.info.render.calls,instances:qa.state.instances})
  }
  requestAnimationFrame(frame)
 })""")
 save()
def run():
 r['chrome']=b.version
 r['gpu']=E("()=>{let gl=qa.renderer.getContext();return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}")
 E("window.firstScene=qa.scene;window.firstGL=qa.renderer.getContext()")
 shot('campus')
 original=pose()
 queries={'敬文图书馆':'L01','图书馆':'L01','敬文':'L01','tsg':'L01','tushuguan':'L01','jingwentushuguan':'L01','jWtsG':'L01','敬文图书管':'L01','西教':'F06','钟楼':'T02','zl':'T02','T02':'T02','东门':'F18','美术学院':'T22','音乐学院':'T23','yyxy':'T23','教学9号楼':'T09','教9':'T09','教22号楼':'T22','H34B':'H34B','H1':'H01','学宿34A':'H34A','宿舍33':'H33','一食堂':'C01','校医院':'T36','体育馆':'L03'}
 for s,id in queries.items():r['search'][s]=search(s)[:3]
 check('Chinese alias number Pinyin initials fuzzy',all(r['search'][s] and r['search'][s][0]==id for s,id in queries.items()))
 choices=search('食堂')
 K.press('ArrowDown');K.press('ArrowDown')
 shot('suggest')
 K.press('Enter');wait()
 check('keyboard selection',E('qa.state.selected')==choices[1])
 a.click('#returnView');wait()
 check('camera returned',same(original,pose()))
 search('wasdfreh');K.press('End');K.type('wasdfreh')
 check('typing shortcuts',E("qa.walk.phase==='idle'&&!document.getElementById('explore').hidden") and same(original,pose()))
 K.press('Escape')
 detail('敬文')
 shot('detail')
 check('search opens highlighted detail',E("qa.state.selected==='L01' && !document.getElementById('info').hidden && document.querySelector('#info img').naturalWidth>0"))
 a.click('#favorite')
 check('favorite',a.get_attribute('#favorite','aria-pressed')=='true')
 library=pose()
 a.click('#near button');wait()
 check('nearby',E("qa.state.selected!=='L01'&&qa.state.selected!==null"))
 a.click('#returnView');wait()
 check('return from nearby',same(library,pose()))
 a.click('#returnView');wait()
 for i in ['T18','H33','L02','L05','L08','L09','L10','L11','L12','L13','C06']:
  before=pose();detail(i)
  if i=='C06':shot('archived')
  check(i+' no jump',same(before,pose()) and a.is_disabled('#panHere') and a.is_disabled('#walkHere') and a.is_disabled('#navigateHere') and E('qa.state.selected===null'))
  close()
 a.click('#directoryBtn');a.select_option('#category','体育设施')
 check('sport category',a.locator('#placeRows [data-id]').count()==2)
 a.select_option('#zone','F04')
 check('zone filter',a.locator('#placeRows [data-id]').count()==2 and E("""()=>{let ids=new Set();qa.scene.traverse(o=>{if(o.userData.buildingId&&o.material?.emissive?.b>.5)ids.add(o.userData.buildingId)});return ids.has('L03')&&ids.has('L04')}"""))
 shot('directory')
 a.click('#placeRows [data-id=L04]');wait()
 a.click('#returnView');wait()
 check('undo highlights',E("""()=>{let lit=false;qa.scene.traverse(o=>{if(o.userData.buildingId==='L04'&&o.material?.emissive?.b>.5)lit=true});return !lit}"""))
 a.click('[data-action=spots]');a.click('[data-place=T02]');wait()
 a.mouse.move(720,450);a.wait_for_timeout(240)
 check('hover name and shell',E("document.getElementById('hoverName').innerText==='钟楼' && !document.getElementById('hoverName').hidden && qa.scene.children.some(g=>g.isGroup&&g.children.some(m=>m.material?.isMeshBasicMaterial&&m.material.side===1))"))
 shot('hover')
 a.mouse.click(720,450);a.wait_for_timeout(140)
 check('click',a.is_visible('#info') and a.inner_text('#placeTitle')=='钟楼')
 a.wait_for_timeout(460);before=pose()
 a.mouse.dblclick(720,450,delay=40);wait()
 check('double-click',not same(before,pose()) and E('qa.state.selected')=='T02')
 a.mouse.click(290,10);a.wait_for_timeout(175)
 check('distant building pick',a.is_visible('#info') and E("qa.state.selected==='H06'"))
 a.mouse.click(318,855);a.wait_for_timeout(150)
 check('blank deselection',not a.is_visible('#info') and E('qa.state.selected===null'))
 detail('钟楼')
 a.click('#walkHere')
 a.wait_for_function("qa.walk.phase==='walk'&&!qa.state.busy",timeout=18000)
 a.wait_for_timeout(420)
 K.press('e');a.wait_for_timeout(210)
 check('E pauses and opens',a.is_visible('#info') and a.inner_text('#placeTitle')=='钟楼' and E("qa.walk.paused&&!document.pointerLockElement"))
 shot('walk-info')
 close()
 a.click('#query')
 before=pose()
 K.type('wasdfreh')
 check('walking text guard',E("qa.walk.phase==='walk'&&qa.walk.paused") and same(before,pose()))
 K.press('Escape')
 a.click('#resume')
 a.wait_for_timeout(280)
 before=pose();K.down('w');a.wait_for_timeout(530);K.up('w')
 check('resume walking',not same(before,pose()))
 K.press('f');a.wait_for_function("qa.walk.phase==='idle'");wait()
 detail('H38');a.click('#walkHere')
 a.wait_for_function("qa.walk.phase==='walk'&&!qa.state.busy")
 a.wait_for_timeout(450)
 shot('new-spawn')
 r['spawnCheck']=E("""async()=>{
  let places=await (await fetch('data/places.json')).json(),g=qa.walk.ground,w=qa.walk,errors=[],count=0
  for(const p of places){
   if(!p.walkSpawn)continue
   count++
   let [x,y,z]=p.walkSpawn.position
   if(!g.clear(x,z)||Math.abs(g.height(x,z)-y)>.02)errors.push(p.id)
   for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1]]){
    let q=w.pos.clone().set(x,y,z);g.move(q,dx,dz)
    if(Math.hypot(q.x-x,q.z-z)<.8)errors.push(p.id)
   }
  }
  const expected=places.find(p=>p.id==='H38').walkSpawn.position
  return {count,errors,actual:w.pos.toArray(),expected}
 }""")
 sc=r['spawnCheck']
 check('94 safe spawns and new walk entry',sc['count']==94 and not sc['errors'] and math.dist(sc['actual'],sc['expected'])<.001)
 fps('walk')
 K.press('f');a.wait_for_function("qa.walk.phase==='idle'");wait()
 check('same scene and context',E('qa.scene===firstScene&&qa.renderer.getContext()===firstGL&&qa.state.instances===10655'))
 paths=E("performance.getEntriesByType('resource').filter(r=>r.name.endsWith('.glb')).map(r=>r.name)")
 check('GLB once',len(paths)==len(set(paths)))
 r['images']=E("""async()=>{
  const places=await (await fetch('data/places.json')).json()
  let count=0,broken=[]
  for(const p of places)if(p.images.length){
   const img=new Image();img.src=p.images[0].url
   try{await img.decode();count++}catch{broken.push(p.id)}
  }
  return {count,broken}
 }""")
 check('model images',r['images']=={'count':94,'broken':[]})
 a.reload(wait_until='networkidle');a.wait_for_function('window.qa?.state.ready');a.click('#enter');wait()
 a.click('#savedBtn')
 check('favorites after reload',a.is_visible('#placeRows [data-id=L01]'))
 a.click('#placeRows [data-id=L01]');wait();a.click('#favorite')
 check('remove favorite',a.get_attribute('#favorite','aria-pressed')=='false')
 close();a.click('#directoryBtn');a.click('[data-tab=recent]')
 check('recent visits after reload',a.is_visible('#placeRows [data-id=H38]'))
 shot('history')
 a.click('#clearVisits')
 check('clear visits',not a.locator('#placeRows [data-id]').count())
 a.click('#query')
 check('queries after reload',a.is_visible('#clearHistory') and 'H38' in a.inner_text('.chips'))
 a.click('#clearHistory')
 check('clear queries',not a.is_visible('#clearHistory'))
 K.press('Escape')
 fps('orbit')
 a.close()
 launch(True)
 detail('图书馆')
 shot('mobile')
 box=a.locator('#grip').bounding_box();h=a.locator('#info').bounding_box()['height']
 s=a.context.new_cdp_session(a)
 def touch(phase,y):
  s.send('Input.dispatchTouchEvent',{'type':'touch'+phase,'touchPoints':[] if phase=='End' else [{'id':1,'x':192,'y':y}]})
 top=box['y']+10
 touch('Start',top)
 for i in range(1,7):touch('Move',top-42*i)
 touch('End',0)
 a.wait_for_timeout(220)
 check('mobile drag',a.locator('#info').bounding_box()['height']>h+170 and E('document.documentElement.scrollWidth===390'))
 shot('mobile-drawer')
 a.tap('#closeInfo')
 a.locator('#info').wait_for(state='hidden',timeout=2000)
 check('mobile close',not a.is_visible('#info'))
 check('no console network errors',not r['errors'])
try:run()
finally:
 save();b.close();p.stop()
if not all(r['checks'].values()):sys.exit(1)

