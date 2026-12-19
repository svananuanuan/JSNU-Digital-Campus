"""Exercise the production build, the WEB03 collision API and real navigation controls."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys
out=Path('reports/web05')
site=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5178/campus/').rstrip('/')+'/?qa'
r=dict(errors=[],warnings=[],checks={},fps={})
def save():
 (out/'browser.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
def check(label,ok):
 print(label,ok,flush=True)
 r['checks'][label]=bool(ok);save()
def shot(name):
 p.wait_for_timeout(450);p.screenshot(path=str(out/(name+'.png')))
def setup(mobile=False):
 global p,E,K,click,wait
 p=b.new_page(viewport={'width':390,'height':844} if mobile else {'width':1440,'height':900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
 p.set_default_timeout(12000)
 p.on('pageerror',lambda e:(print(str(e)),r['errors'].append(str(e))))
 p.on('console',lambda m:r[m.type+'s'].append(m.text[:500]) if m.type in ('warning','error') else None)
 p.on('response',lambda res:r['errors'].append([res.status,res.url]) if res.status>=400 else None)
 E=p.evaluate; K=p.keyboard;click=p.click;wait=p.wait_for_function
 p.goto(site,wait_until='networkidle');wait('window.qa?.nav',timeout=50000)
 click('#enter');wait('!qa.moving&&!qa.state.busy');p.wait_for_timeout(500)
def fps(label):
 r['fps'][label]=E("""async()=>{const t=[];await new Promise(done=>{function step(s){t.push(s);if(s-t[0]<3000)requestAnimationFrame(step);else done()}requestAnimationFrame(step)})
 const d=t.slice(1).map((s,i)=>s-t[i]).sort((a,b)=>a-b)
 return {fps:1000*d.length/(t.at(-1)-t[0]),p95:d[Math.floor(d.length*.95)],calls:qa.renderer.info.render.calls}}""");save()
def search(field,name):
 p.fill('#'+field,name);p.press('#'+field,'Enter')
def from_detail(name):
 search('query',name);wait('!qa.moving');click('#navigateHere');wait('!!qa.nav.route')
def start():
 click('#startNav');wait("qa.walk.phase==='walk'&&!qa.state.busy");p.wait_for_timeout(550)
def pause():
 E("qa.walk.pause(true)");p.wait_for_timeout(300)
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 r['chrome']=b.version
 setup()
 r['gpu']=E("()=>{const g=qa.renderer.getContext();return g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}")
 shot('minimap')
 fps('panorama')
 click('#expandMap');shot('map')
 scale=E('qa.nav.full.scale')
 p.mouse.move(880,520);p.mouse.wheel(0,-400);p.wait_for_timeout(250)
 check('wheel',E('qa.nav.full.scale')>scale)
 x=E('qa.nav.full.x');p.mouse.down();p.mouse.move(970,500,steps=4);p.mouse.up()
 check('drag',E('qa.nav.full.x')!=x)
 p.select_option('#mapCategory','体育设施')
 check('category','体育馆' in p.inner_text('#mapResults'))
 p.select_option('#mapCategory','')
 search('mapSearch','图书馆');check('search','敬文' in p.inner_text('#mapInfo'))
 click('#mapFit')
 target=E("""()=>{const v=qa.nav.full;return [720+(-75.3-v.x)*v.scale,450+(.8-v.z)*v.scale]}""")
 p.mouse.click(*target)
 check('building click','钟楼' in p.inner_text('#mapInfo'))
 click('#asFrom');search('toPlace','L01');wait("qa.nav.route?.end.id==='L01'")
 click('#pickFrom')
 xy=E("""()=>{const v=qa.nav.full;return [720+(0-v.x)*v.scale,450+(0-v.z)*v.scale]}""")
 p.mouse.click(*xy);p.wait_for_timeout(250)
 check('map start',p.input_value('#fromPlace')=='地图选点' and E('!!qa.nav.route'))
 click('#clearRoute');check('clear',E('!qa.nav.route'))
 click('#back3D');from_detail('体育馆');shot('planner')
 click('#swap');wait("qa.nav.route?.end.id==='F18'")
 click('#swap');wait("qa.nav.route?.end.id==='L03'")
 check('swap',E('qa.nav.route.length>400'))
 start();shot('walking')
 check('line',E("!!qa.scene.getObjectByName('步行导航')"))
 r['routes']=E("""async()=>{
 const g=qa.walk.ground,nav=qa.nav,ep=nav.endpoint
 const data=[]
 for(const [a,b] of [['F18','T02'],['F18','L01'],['dorm','C01'],['dorm','F06'],['L01','L03'],['T22','T23'],['T09','C02'],['F18','F06'],['T08','H01'],['T01','C01'],['F06','T40']]){
  const t=performance.now(),route=nav.network.route(ep(a),ep(b),g),ms=performance.now()-t
  if(!route){data.push({a,b,failed:true});continue}
  const points=route.points,bridges=new Set(),pos=points[0].clone()
  let ok=true,error=0,lo=Infinity,hi=-Infinity,samples=0
  for(let i=1;i<points.length;i++){
   const u=points[i-1],v=points[i]
   if(!g.trace(u,v))ok=false
   const n=Math.ceil(u.distanceTo(v)/.25)
   for(let j=1;j<=n;j++){
    const x=u.x+(v.x-u.x)*j/n,z=u.z+(v.z-u.z)*j/n
    g.move(pos,x-pos.x,z-pos.z)
    const h=g.height(x,z)
    error=Math.max(error,Math.hypot(pos.x-x,pos.z-z),Math.abs(pos.y-h))
    lo=Math.min(lo,h);hi=Math.max(hi,h);samples++
    if(g.bridge)bridges.add(z<0?'F23':'F24')
   }
  }
  route.track(pos)
  data.push({a,b,ms,distance:route.length,straight:ep(a).pos.distanceTo(ep(b).pos),ok,error,lo,hi,bridges:[...bridges],samples,arrived:route.arrived,turns:route.turns.length})
 }
 return data
}""");save()
 check('route replay',all(i.get('ok') and i['arrived'] and i['error']<.03 for i in r['routes']))
 r['coverage']=E("""async()=>{
 const nav=qa.nav,ep=nav.endpoint,g=qa.walk.ground
 const places=await (await fetch('data/places.json')).json(),valid=[],excluded=[]
 for(const p of places){
  if(!p.walkSpawn){excluded.push(p.id);continue}
  const dest=ep(p.id)
  if(g.clear(dest.pos.x,dest.pos.z)&&nav.network.route(ep('F18'),dest,g))valid.push(p.id)
 }
 return {valid,excluded}
}""")
 check('wall and water rejection', E("""()=>{
  const g=qa.walk.ground,nav=qa.nav
  function at(x,z){const p=qa.walk.pos.clone();return p.set(x,g.height(x,z),z)}
  const a=at(-376,-75.4),b=at(-376,-76.6)
  const left=at(-370,0),right=at(-287,0)
  return Number.isFinite(a.y+b.y+left.y+right.y)&&!g.trace(a,b)&&!g.trace(left,right)&&!g.clear(-326,0)&&
   !nav.network.route({id:'C06',name:'archived',pos:a},nav.endpoint('F18'),g)
 }"""))
 check('coverage',len(r['coverage']['valid'])==94 and len(r['coverage']['excluded'])==11)
 fps('walking')
 before=E('qa.walk.pos.toArray()');K.down('w');p.wait_for_timeout(1300);K.up('w');p.wait_for_timeout(500)
 check('manual walking',E('qa.nav.route.progress>1'))
 check('follow position',E('Math.hypot(qa.nav.miniView.x-qa.walk.pos.x,qa.nav.miniView.z-qa.walk.pos.z)<.05'))
 K.press('m');wait('bigMap.open');x=E('qa.walk.pos.x');K.down('w');p.wait_for_timeout(300);K.up('w')
 check('map pauses',E('qa.walk.paused&&qa.state.paused') and E('qa.walk.pos.x')==x)
 click('#startNav');wait('!qa.walk.paused');check('resume without reset',abs(E('qa.walk.pos.x')-x)<.05);pause();click('#hold');check('pause',E("hold.title==='继续导航'"))
 click('#hold');wait('!qa.walk.paused')
 E("()=>{const w=qa.walk;w.pos.copy(qa.nav.endpoint('T09').pos)}")
 wait('qa.nav.replans>0');check('reroute',E('qa.nav.route.points[0].distanceTo(qa.walk.pos)<.05'))
 p.wait_for_timeout(1800);check('cooldown',E('qa.nav.replans===1'))
 E('qa.walk.pos.copy(qa.nav.route.end.pos)');wait("qa.nav.route.arrived")
 check('arrival','已到达目的地' in p.inner_text('#instruction'))
 pause();click('#stopNav');check('cleanup',E("!qa.scene.getObjectByName('步行导航')"))
 click('#panMode');wait("qa.walk.phase==='idle'")
 from_detail('第一食堂')
 search('fromPlace','T01');wait("qa.nav.route?.points[0].x<-100")
 start()
 E("""()=>{const w=qa.walk;w.pos.set(-311,w.ground.height(-311,56),56);w.north()}""")
 p.wait_for_timeout(700);pause()
 click('#overviewRoute');click('#fromHere');wait('!!qa.nav.route');start()
 wait('!!document.pointerLockElement')
 E("document.dispatchEvent(new MouseEvent('mousemove',{movementX:-748,movementY:94}))")
 p.wait_for_timeout(300)
 K.down('Shift');K.down('w');wait('qa.walk.pos.x<-323');K.up('w');K.up('Shift')
 shot('bridge');fps('bridge')
 K.down('Shift');K.down('w');wait("qa.walk.pos.x<-361",timeout=24000);K.up('w');K.up('Shift')
 check('bridge keyboard',E('qa.nav.route.progress>45&&!qa.nav.route.off'))
 pause();click('#follow');p.wait_for_timeout(350)
 check('heading',E('Math.abs(qa.nav.miniView.rotation-qa.walk.yaw)<.01'))
 click('#fold');click('#unfold');check('restore mini',E('!mini.hidden'))
 click('#stopNav');p.close()
 setup(True);click('#walkMode');wait("qa.walk.phase==='walk'")
 shot('touch')
 check('joystick',E('mini.getBoundingClientRect().bottom<stick.getBoundingClientRect().top'))
 click('#expandMap');shot('mobile-map')
 cdp=p.context.new_cdp_session(p)
 old=E('qa.nav.full.scale')
 def pinch(kind,dx):
  cdp.send('Input.dispatchTouchEvent',dict(type=kind,touchPoints=[dict(x=160-dx,y=310,id=0),dict(x=190+dx,y=310,id=1)] if dx else []))
 pinch('touchStart',12);pinch('touchMove',30);pinch('touchMove',55);pinch('touchEnd',0)
 p.wait_for_timeout(400)
 check('pinch',E('qa.nav.full.scale')>old)
 check('console',not r['errors'] and not r['warnings'])
 save();b.close()
 assert all(r['checks'].values()),[k for k,v in r['checks'].items() if not v]
