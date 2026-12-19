"""Capture unmodified Chrome frames and exercise onboarding and all located entries."""
from pathlib import Path
import json,sys
from playwright.sync_api import sync_playwright
out=Path('reports/web08')
out.mkdir(parents=True,exist_ok=True)
Path('.cache').mkdir(exist_ok=True)
site='http://127.0.0.1:5187/campus/'
def record(k,ok):
 r['checks'][k]=bool(ok)
 assert ok,k
def page(w,h,mobile=False):
 global p,e,wait,sleep,click
 p=b.new_page(viewport=dict(width=w,height=h),has_touch=mobile,is_mobile=mobile,device_scale_factor=2 if mobile else 1,reduced_motion='reduce' if task=='places' else 'no-preference')
 p.set_default_timeout(20000)
 p.on('pageerror',lambda ex:r['errors'].append(str(ex)[:240]))
 p.on('console',lambda m:r[m.type+'s'].append(m.text[:240]) if m.type in ('warning','error') else None)
 p.on('response',lambda a:r['errors'].append([a.status,a.url]) if a.status>=400 else None)
 click=p.tap if mobile else p.click
 e=p.evaluate;wait=p.wait_for_function;sleep=p.wait_for_timeout
 if task=='desktop':
  c=p.context.new_cdp_session(p)
  c.send('Network.enable')
  c.send('Network.emulateNetworkConditions',dict(offline=False,latency=35,downloadThroughput=4000000,uploadThroughput=1000000))
 p.goto(site+'?qa',wait_until='domcontentloaded')
 if task=='desktop':
  wait("document.querySelector('progress').value>=25")
  shot('02-loading',0)
  r['progress']=e("document.querySelector('progress').value")
  record('intermediate loading',0<r['progress']<100)
  c.send('Network.emulateNetworkConditions',dict(offline=False,latency=0,downloadThroughput=-1,uploadThroughput=-1))
 wait('window.qa?.state.ready',timeout=50000);sleep(960)
def shot(name,delay=450):
 sleep(delay)
 if not e('!!document.pointerLockElement'):p.mouse.move(1,1)
 p.screenshot(path=out/(name+'.png'),timeout=12000)
 print(name,flush=True)
def settle():
 wait('!qa.moving&&!qa.state.busy');sleep(500)
def enter():
 click('#enter');p.wait_for_selector('#welcome[open]')
 if task=='desktop':
  shot('intro')
  p.keyboard.press('f');p.keyboard.press('m')
  record('guide exclusive',e('qa.walk.phase==="idle"&&!bigMap.open'))
  p.keyboard.press('Escape')
 else:click('#welcome footer [value=skip]')
 wait('!welcome.open');settle()
def go():
 p.fill('#query','敬文图书馆');p.press('#query','Enter');settle()
 click('#navigateHere');wait('!!qa.nav.route')
 if task=='desktop':shot('route')
 click('#startNav');wait('qa.walk.phase==="walk"&&!qa.state.busy');sleep(750)
def reset():
 click('.tools [data-action=reset]');settle()
def desktop():
 page(1920,1080)
 record('brand',e("document.title.includes('云上师大')&&!!document.querySelector('meta[name=description]')"))
 shot('01-home')
 enter();shot('03-campus')
 click('[data-action=spots]');click('[data-place=T02]');settle();shot('04-clocktower')
 reset();click('#walkMode');wait('qa.walk.phase==="walk"&&!qa.state.busy');sleep(700);shot('05-walking')
 e('qa.walk.pause(true)');click('#panMode');wait("qa.walk.phase==='idle'");settle()
 p.fill('#query','图书');shot('06-search')
 p.press('#query','Enter');settle();shot('07-building-detail')
 p.keyboard.press('Escape');reset();p.keyboard.press('m');p.wait_for_selector('#bigMap[open]');shot('08-campus-map')
 p.keyboard.press('Escape');wait('!bigMap.open');go();shot('09-navigation')
 e('qa.walk.pause(true)');click('#stopNav');click('#panMode');wait("qa.walk.phase==='idle'");settle();reset()
 for i,h,w,kind in [('F17',18.4,'clear','10-sunset'),('T02',21,'clear','11-night'),('F17',12,'rain','12-rain')]:
  click('[data-action=spots]');click('[data-place='+i+']');settle()
  click('#environmentBtn');click(f'#dayparts [data-value="{h}"]');click('#weather [data-value='+w+']');click('#closeEnvironment')
  wait('Math.abs(qa.climate.state.hour-'+str(h)+')<.02');shot(kind,1900)
 click('#environmentBtn');click('#weather [data-value=clear]');click('#closeEnvironment')
 click('#tourBtn');click('[data-tour="1"]');wait('qa.tour.status.active');sleep(600);click('#tourNext');sleep(5300);shot('13-tour')
 click('#tourExit');settle();reset()
 click('.tools [data-action=settings]');shot('14-settings')
 click('#revisit');p.wait_for_selector('#welcome[open]');click('#welcome [value=go]');wait('!welcome.open')
 record('focus returned to instructions',e("document.activeElement.id==='revisit'"))
 p.keyboard.press('Escape');wait('settings.hidden')
 record('focus returns to settings',e("document.activeElement.dataset.action==='settings'"))
 click('[data-action=home]');settle();click('#enter');settle()
 record('skip repeat',e('!welcome.open'))
 p.reload(wait_until='networkidle');wait('window.qa?.state.ready');click('#enter');settle()
 record('skip after reload',e('!welcome.open'))
 if e('document.fullscreenEnabled'):
  click('.tools [data-action=fullscreen]');wait('!!document.fullscreenElement')
  click('.tools [data-action=fullscreen]');wait('!document.fullscreenElement')
  record('fullscreen toggle',True)
def walking():
 page(1920,1080);enter();click('#walkMode')
 wait('qa.walk.phase==="walk"&&!qa.state.busy');shot('05-walking',2600)
 e('qa.walk.pause(true)');click('#panMode');wait("qa.walk.phase==='idle'");settle()
 go();shot('09-navigation',1600)
def mobile():
 page(390,844,True);shot('15-mobile-home');enter();shot('16-mobile-campus')
 for w,h,name in [(844,390,'18-mobile-landscape'),(768,1024,'19-tablet')]:
  p.set_viewport_size(dict(width=w,height=h));sleep(900);shot(name)
 p.set_viewport_size(dict(width=390,height=844));sleep(600);go();shot('17-mobile-navigation')
def places():
 page(1440,900);enter()
 places=[v for v in json.loads(Path('public/data/places.json').read_text('utf8')) if v['walkSpawn']]
 r['ids']=e("""async places=>{
 const ids=[],q=document.getElementById('query')
 const frame=()=>new Promise(ok=>requestAnimationFrame(ok))
 for(const {id,name} of places){
  q.focus();q.value=name;q.dispatchEvent(new Event('input',{bubbles:true}))
  const row=document.querySelector('#suggestions [data-id="'+id+'"]')
  if(!row)throw Error('search '+id)
  row.click()
  await frame()
  if(!placeTitle.innerText.includes(name)||navigateHere.dataset.placeId!==id||navigateHere.disabled)throw Error('detail '+id)
  favorite.click()
  if(favorite.getAttribute('aria-pressed')!=='true')throw Error('favorite '+id)
  ids.push(id)
  closeInfo.click()
  while(qa.state.busy||qa.moving)await frame()
 }
 return ids
}""",places)
 record('94 exact searches, result clicks, details and favorites',len(set(r['ids']))==94)
 p.reload(wait_until='networkidle');wait('window.qa?.state.ready')
 click('#enter');settle();click('#browse');click('[data-tab=stars]')
 record('94 favorites persist',set(e("[...document.querySelectorAll('#placeRows [data-id]')].map(x=>x.dataset.id)"))==set(r['ids']))
 click('#directory [data-dismiss]')
 for mode,n in [('spots',13),('zones',8)]:
  click('[data-action='+mode+']')
  ids=e("Array.from(document.querySelectorAll('#drawer [data-place]'),x=>x.dataset.place)")
  r[mode]=ids
  record(mode,len(ids)==n)
  for i,id in enumerate(ids):
   if i:click('[data-action='+mode+']')
   click('[data-place="'+id+'"]');wait('!qa.moving&&!qa.state.busy')
   record('pose '+mode+' '+id,e('qa.pose().flat().every(Number.isFinite)'))
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11'])
 for task in sys.argv[1:] or ['desktop','mobile','places']:
  r={'checks':{},'errors':[],'warnings':[]}
  try:
   globals()[task]()
   record('clean console and network',not r['errors'] and not r['warnings'])
  except Exception as ex:
   r['failure']=str(ex)[:500]
   print(task,r['failure'],flush=True)
   p.screenshot(path='.cache/issue08-'+task+'.png')
  finally:
   (out/(task+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
   p.close()
 b.close()
