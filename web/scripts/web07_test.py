"""Responsive UI, real Chrome touch events, gestures, mode guards and recovery."""
import json,sys,math
from pathlib import Path
from playwright.sync_api import sync_playwright
out=Path('reports/web07')
site='http://127.0.0.1:5187/campus/?qa'
r={'checks':{},'errors':[],'warnings':[],'screens':{},'collisions':{}}
def save():(out/'browser.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
def check(name,ok):
 r['checks'][name]=bool(ok)
 if not ok:print('FAIL',name,flush=True)
 save()
def setup(w,h,touch):
 global p,E,wait,sleep,tap,cdp
 p=b.new_page(viewport=dict(width=w,height=h),is_mobile=touch,has_touch=touch,device_scale_factor=2 if touch else 1,reduced_motion='reduce')
 p.set_default_timeout(9000)
 p.on('pageerror',lambda e:r['errors'].append(str(e)[:500]))
 p.on('console',lambda m:r[m.type+'s'].append(m.text[:450]) if m.type in ['warning','error'] else None)
 p.on('response',lambda a:r['errors'].append([a.url,a.status]) if a.status>=400 else None)
 cdp=p.context.new_cdp_session(p)
 E=p.evaluate;wait=p.wait_for_function;sleep=p.wait_for_timeout;tap=p.tap if touch else p.click
 p.goto(site,wait_until='networkidle');wait('window.qa?.state.ready',timeout=40000)
def shot(name):
 sleep(230);p.screenshot(path=out/(name+'.png'))
def settle():
 wait('!qa.state.busy&&!qa.moving');sleep(320)
def layout(key,selectors):
 sleep(160)
 result=E("""names=>{
 const visible=names.split(' ').map(s=>document.querySelector(s)).filter(e=>e?.checkVisibility({visibilityProperty:true})&&e.getBoundingClientRect().width>0)
 const collisions=[]
 for(const [i,a] of visible.entries()){
  const r=a.getBoundingClientRect()
  if(r.x<-.5||r.y<-.5||r.right>innerWidth+.5||r.bottom>innerHeight+.5)collisions.push([a.id||a.className,'bounds'])
  for(const b of visible.slice(i+1)){
   const s=b.getBoundingClientRect()
   const dx=Math.min(r.right,s.right)-Math.max(r.left,s.left),dy=Math.min(r.bottom,s.bottom)-Math.max(r.top,s.top)
   if(dx>2&&dy>2)collisions.push([a.id||a.className,b.id||b.className,Math.round(dx),Math.round(dy)])
  }
 }
 return {collisions,width:document.documentElement.scrollWidth,viewport:[innerWidth,innerHeight],buttons:[...document.querySelectorAll('button')].filter(e=>e.checkVisibility({visibilityProperty:true})&&e.offsetWidth&&(e.offsetWidth<44||e.offsetHeight<44)).map(e=>e.id||e.title||e.className)}
}""",selectors)
 if result['collisions']:r['collisions'][key]=result['collisions']
 r['screens'][key]=result
 check(key,not result['collisions'] and result['width']==result['viewport'][0])
home='#home>header #home>main #home>footer'
campus='.brand #lookup #scenic .tools .rail #modes #location #compass #mini #returnView'
walking='.brand #navHud #location .tools #scenic #recover #modes #stick #sprint #mini #compass #resume #lookup'
def resize(w,h):
 p.set_viewport_size({'width':w,'height':h});sleep(490);settle()
def gesture(phase,points):
 cdp.send('Input.dispatchTouchEvent',{'type':'touch'+phase,'touchPoints':[dict(id=i,x=x,y=y) for i,x,y in points]})
def drag(starts,ends,n=7,stop=True):
 gesture('Start',starts)
 for i in range(1,n+1):
  gesture('Move',[[a[0],a[1]+(b[1]-a[1])*i/n,a[2]+(b[2]-a[2])*i/n] for a,b in zip(starts,ends)])
 if stop:gesture('End',[])
 sleep(380)
def center(selector,i):
 a=p.locator(selector).bounding_box()
 return [i,a['x']+a['width']/2,a['y']+a['height']/2]
def search(name):
 p.fill('#query',name);sleep(210);p.press('#query','Enter');settle()
def enter():
 tap('#enter');settle()
def mobile():
 setup(390,844,True)
 shot('mobile-home')
 for w,h in [(360,800),(375,667),(390,844),(430,932),(844,390),(768,1024)]:
  name=f'{w}x{h}';print(name,flush=True)
  resize(w,h);layout('home '+name,home)
  enter();layout('campus '+name,campus)
  shot({'390x844':'mobile-campus','844x390':'mobile-landscape','768x1024':'tablet'}.get(name,'campus-'+name))
  tap('#expandMap');layout('map '+name,'#back3D #mapTools #mapPanel')
  if w==390:shot('mobile-map')
  tap('#plannerToggle');layout('planner '+name,'#back3D #mapTools #mapPanel')
  if w==375:shot('mobile-planner-small')
  tap('#foldMap')
  check('fold map '+name,E("document.getElementById('mapPanel').classList.contains('folded')"))
  tap('#back3D')
  if w in (390,844):
   insets={'top':47,'bottom':34} if w==390 else {'left':47,'right':47,'bottom':21}
   cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':insets})
   layout('safe area '+name,campus)
   check('inset applied '+name,E('document.querySelector(".brand").getBoundingClientRect().'+('top' if w==390 else 'left')+'>=47'))
   cdp.send('Emulation.setSafeAreaInsetsOverride',{'insets':{}})
  tap('#environmentBtn')
  check('weather fits '+name,E('environment.getBoundingClientRect().bottom<=innerHeight+1'))
  if w==390:shot('mobile-environment')
  tap('#closeEnvironment')
  tap('.tools [data-action=settings]');tap('#settings .sheetToggle')
  check('fold settings '+name,E('settings.classList.contains("collapsed")'))
  tap('#settings .sheetToggle');tap('#settings [data-action=close]')
  tap('[data-action=home]');settle()
 resize(390,844);enter()
 before=E('qa.pose()')
 drag([[1,193,337]],[[1,270,382]])
 check('single finger rotation',math.dist(before[0],E('qa.pose()[0]'))>10)
 before=E('[qa.controls.getDistance(),qa.pose()[1]]')
 drag([[1,125,315],[2,215,345]],[[1,63,355],[2,277,418]])
 check('pinch zoom',E('qa.controls.getDistance()')<before[0]*.82)
 check('two finger pan',math.dist(before[1],E('qa.pose()[1]'))>1)
 check('no page zoom or accidental selection',E('visualViewport.scale===1&&!qa.state.selected&&scrollY===0'))
 tap('#moreTools');tap('.tools [data-action=reset]');settle()
 tap('#directoryBtn');tap('#directory .sheetToggle');tap('#directory .sheetToggle');tap('#directory [data-dismiss]')
 tap('#tourBtn');tap('[data-tour="1"]');wait('qa.tour.status.active')
 sleep(490);tap('#tourPlay');shot('mobile-tour')
 layout('tour','#tourBar .brand #mini')
 tap('#tourExit');settle()
 tap('.tools [data-action=settings]')
 for level,value in [('low',0),('high',2),('medium',1),('auto',1)]:
  tap('[data-quality="'+level+'"]');settle()
  check('quality '+level,E('qa.quality()')==value)
  r.setdefault('levels',{})[level]=E('[qa.renderer.getPixelRatio(),qa.climate.sun.shadow.mapSize.x,qa.state.instances,qa.state.visibleInstances]')
 shot('quality-settings')
 tap('[data-quality="medium"]');p.reload(wait_until='networkidle');wait('window.qa?.state.ready',timeout=40000)
 check('quality remembered',E("qa.quality()===1&&document.querySelector('[data-quality=medium]').getAttribute('aria-pressed')==='true'"))
 enter()
 tap('#walkMode');wait("qa.walk.phase==='walk'");settle()
 shot('mobile-walk');layout('walk',walking)
 pos=E('qa.walk.pos.toArray()');yaw=E('qa.walk.yaw')
 x=center('#stick',1)
 drag([x],[[1,x[1]+2,x[2]+3]],stop=False);sleep(280)
 check('stick dead zone',math.dist(pos,E('qa.walk.pos.toArray()'))<.001)
 gesture('End',[])
 drag([x,[2,233,340]],[[1,x[1],x[2]-35],[2,272,370]],stop=False)
 sleep(620)
 check('simultaneous look and walk',math.dist(pos,E('qa.walk.pos.toArray()'))>1 and abs(E('qa.walk.yaw')-yaw)>.06)
 gesture('Cancel',[]);sleep(180);pos=E('qa.walk.pos.toArray()');sleep(350)
 check('touch cancellation',math.dist(pos,E('qa.walk.pos.toArray()'))<.001)
 drag([x],[[1,x[1],x[2]-35]],stop=False)
 resize(844,390);gesture('End',[]);pos=E('qa.walk.pos.toArray()');sleep(260)
 check('rotation stops motion',math.dist(pos,E('qa.walk.pos.toArray()'))<.001)
 layout('walk landscape',walking);shot('walk-landscape')
 tap('#panMode');wait("qa.walk.phase==='idle'");resize(390,844)
 p.fill('#query','图书');sleep(250);shot('mobile-search')
 p.press('#query','Enter');settle();shot('mobile-detail')
 check('search opens detail','敬文图书馆' in p.inner_text('#placeTitle'))
 tap('#navigateHere');wait('!!qa.nav.route');shot('mobile-planner')
 tap('#startNav');wait("qa.walk.phase==='walk'&&!qa.state.busy");sleep(450)
 shot('mobile-navigation');layout('navigation',walking)
 for w,h in [(360,800),(375,667),(430,932),(768,1024),(844,390)]:
  resize(w,h);layout(f'nav {w}x{h}',walking)
  if w==844:shot('nav-landscape')
 resize(390,844)
 # Actual background suspension is exercised separately without Playwright focus emulation.
 if not E('qa.walk.paused'):E('qa.walk.pause(true)')
 layout('paused nav',walking)
 for w,h in [(360,800),(375,667),(430,932),(768,1024),(844,390)]:
  resize(w,h);layout('paused '+str(w),walking)
 resize(390,844)
 tap('#environmentBtn');tap('#dayparts [data-value="21"]');tap('#weather [data-value="rain"]');tap('#closeEnvironment')
 tap('#resume');wait("qa.climate.state.hour>20.95&&qa.climate.stats().rain")
 shot('mobile-night-rain')
 check('night rain and route',E("!qa.walk.paused&&qa.nav.route.end.id==='L01'&&!navHud.hidden&&!!qa.scene.getObjectByName('步行导航')"))
 context()
 p.close()
def context():
 E("window.lostExt=qa.renderer.getContext().getExtension('WEBGL_lose_context');window.savedPose=qa.pose();lostExt.loseContext()")
 wait('qa.state.contextLost===true');n=E('qa.state.frames');sleep(500)
 check('context loss pause',n==E('qa.state.frames'))
 E('lostExt.restoreContext()');wait('!qa.state.contextLost&&qa.state.frames>'+str(n+5),timeout=20000)
 check('context restoration',E("!!qa.nav.route&&qa.renderer.info.render.triangles>0&&!qa.renderer.getContext().isContextLost()&&error.hidden"))
 shot('restored')
def desktop():
 setup(1440,900,False)
 for w,h in [(1440,900),(1920,1080)]:
  resize(w,h);layout('home '+str(w),home);enter();layout('desktop '+str(w),campus)
  shot('desktop' if w==1440 else 'desktop-large')
  tap('[data-action=home]');settle()
 p.close()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 try:
  mobile();desktop()
  check('no errors',not r['errors'])
 finally:
  save()
  if not p.is_closed():p.screenshot(path='.cache/failure07.png',timeout=4000)
  b.close()
print('checked',len(r['checks']),r['collisions'])
assert all(r['checks'].values())
