"""Cross-engine smoke tests. A fallback message never counts as rendered 3D."""
import sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
site='http://127.0.0.1:5187/campus/'
out=Path('reports/web08')
out.mkdir(parents=True,exist_ok=True)
Path('.cache').mkdir(exist_ok=True)
file=out/'browsers.json'
r=json.loads(file.read_text('utf8')) if file.exists() else {}
with sync_playwright() as pw:
 for name in sys.argv[1:] or ['chrome','msedge','firefox','webkit']:
  item=r[name]={'errors':[],'warnings':[],'checks':[],'passed':False}
  b=None
  try:
   typ=getattr(pw,name if name in ('firefox','webkit') else 'chromium')
   options={'channel':name,'args':['--enable-gpu','--use-angle=d3d11']} if typ==pw.chromium else {}
   b=typ.launch(headless=True,**options);item['version']=b.version
   p=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
   p.set_default_timeout(22000)
   p.on('pageerror',lambda e:item['errors'].append(str(e)[:260]))
   p.on('console',lambda msg:item[msg.type+'s'].append(msg.text[:250]) if msg.type in ('error','warning') and len(item[msg.type+'s'])<10 else None)
   p.on('response',lambda a:item['errors'].append([a.status,a.url]) if a.status>=400 else None)
   p.goto(site,wait_until='domcontentloaded')
   p.wait_for_function("document.body.dataset.page==='home'||!document.querySelector('#error').hidden",timeout=50000)
   assert p.locator('#error').is_hidden(),p.inner_text('#error')
   assert p.evaluate("!!document.querySelector('#campus').getContext('webgl2')&&!window.qa")
   item['checks'].append('WebGL2 home')
   p.click('#enter');p.wait_for_selector('#welcome[open]');p.click('#welcome footer [value=skip]')
   p.wait_for_timeout(800);item['checks'].append('enter/skip')
   p.screenshot(path=out/(name+'.png'))
   p.fill('#query','图书馆');p.press('#query','Enter');p.wait_for_selector('#navigateHere')
   assert '敬文' in p.inner_text('#placeTitle')
   item['checks'].append('search/detail')
   p.click('#navigateHere');p.wait_for_function("!document.querySelector('#startNav').disabled")
   p.click('#startNav');p.wait_for_selector('#navHud:visible')
   p.wait_for_function('document.body.dataset.walk==="walk"')
   item['checks'].append('map/route/walk')
   p.keyboard.press('Escape');p.wait_for_timeout(500);p.click('#stopNav');p.click('#panMode')
   p.wait_for_function('document.body.dataset.walk==="idle"')
   p.click('#environmentBtn');p.click('#weather [data-value=cloud]');p.click('#closeEnvironment')
   p.click('#tourBtn');p.click('[data-tour="1"]');p.wait_for_selector('#tourBar:visible')
   p.click('#tourExit');p.wait_for_selector('#tourBar',state='hidden')
   item['checks'].append('weather/tour')
   item['passed']=not item['errors']
  except Exception as exc:
   item['failure']=str(exc)[:450]
   try:p.screenshot(path=out/(name+'-issue.png'),timeout=3000)
   except Exception:pass
  finally:
   if b:b.close()
   file.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
   print(name,item['passed'],len(item['checks']),str(item.get('failure',''))[:100],str(item['errors'])[:90],flush=True)
