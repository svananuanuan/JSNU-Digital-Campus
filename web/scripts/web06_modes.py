"""Check fixed camera motion and navigation interaction in Chrome."""
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops,ImageStat
from io import BytesIO
from pathlib import Path
import json,sys
out=Path('reports/web06')
url=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5186/campus/').rstrip('/')+'/?qa'
r={'errors':[],'checks':{}}
def check(k,ok):
 r['checks'][k]=bool(ok)
 print(k,ok,flush=True)
def setup(mobile=False):
 global p,E,wait,delay
 p=b.new_page(viewport={'width':390,'height':844} if mobile else {'width':1440,'height':900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce')
 p.on('pageerror',lambda e:r['errors'].append(str(e)))
 p.on('console',lambda m:r['errors'].append(m.text[:350]) if m.type in ('error','warning') else None)
 E=p.evaluate;wait=p.wait_for_function;delay=p.wait_for_timeout
 p.goto(url,wait_until='networkidle')
 wait('window.qa?.state.ready',timeout=45000)
 p.click('#enter');wait('!qa.moving&&!qa.state.busy')
def motion(name,regions):
 pose=E('qa.pose()')
 a=Image.open(BytesIO(p.screenshot()))
 delay(1600)
 d=ImageChops.difference(a,Image.open(BytesIO(p.screenshot())))
 r[name]={k:sum(ImageStat.Stat(d.crop(rect)).mean)/3 for k,rect in regions.items()}
 check('fixed camera '+name,pose==E('qa.pose()'))
 return r[name]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 setup()
 for spot,regions in [('F17',dict(water=(510,550,660,603),trees=(628,315,681,364))),('T02',dict(sky=(100,111,352,166)))]:
  p.click('[data-action=spots]');p.click('[data-place="'+spot+'"]')
  wait('!qa.moving&&!qa.state.busy');delay(2550)
  active=motion(spot,regions)
  p.click('#environmentBtn');p.click('#effects');p.click('#closeEnvironment');delay(3100)
  stopped=motion(spot+'Off',regions)
  for k in regions:check(k+' changes with effects',active[k]>stopped[k])
  p.click('#environmentBtn');p.click('#effects');p.click('#closeEnvironment')
 p.close()
 setup(True)
 p.fill('#query','体育馆');p.press('#query','Enter');wait('!qa.moving')
 p.tap('#navigateHere');wait('!!qa.nav.route')
 p.tap('#startNav');wait("qa.walk.phase==='walk'&&!qa.state.busy")
 E("qa.walk.pause(true)");delay(300)
 check('mobile recovery and environment separate',E("scenic.getBoundingClientRect().right<recover.getBoundingClientRect().left"))
 check('tour unavailable on route',not p.is_visible('#tourBtn'))
 p.tap('#environmentBtn');p.tap('#dayparts [data-value="21"]');p.tap('#weather [data-value="rain"]')
 p.tap('#closeEnvironment');p.tap('#resume')
 wait("qa.climate.state.hour>20.95&&qa.climate.stats().rain")
 delay(800);p.screenshot(path=out/'mobile-night-rain.png')
 check('night rain navigation',E("!qa.walk.paused&&qa.nav.route.end.id==='L03'&&!navHud.hidden&&!!qa.scene.getObjectByName('步行导航')"))
 check('no errors',not r['errors'])
 b.close()
(out/'modes.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
assert all(r['checks'].values())
