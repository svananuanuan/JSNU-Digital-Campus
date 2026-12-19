"""Repeated transitions in one production tab. Compare only like-for-like settled samples."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import time,json
out=Path('reports/web07/stress.json')
r={'samples':[],'errors':[]}
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11','--enable-precise-memory-info'],headless=True)
 p=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
 p.set_default_timeout(15000)
 p.on('pageerror',lambda e:r['errors'].append(str(e)))
 p.on('console',lambda m:r['errors'].append(m.text[:300]) if m.type in ('error','warning') else None)
 c=p.context.new_cdp_session(p)
 e=p.evaluate;wait=p.wait_for_function;click=p.click;sleep=p.wait_for_timeout
 def settle():wait('!qa.moving&&!qa.state.busy');sleep(380)
 p.goto('http://127.0.0.1:5187/campus/?qa',wait_until='networkidle')
 wait('window.qa?.state.ready');click('#enter');settle()
 start=time.monotonic()
 try:
  for i in range(8):
   click('.tools [data-action=settings]')
   for level in ['low','medium','high']:
    click('[data-quality="'+level+'"]');settle()
   click('#settings [data-action=close]')
   click('#tourBtn');click('[data-tour="3"]');wait('qa.tour.status.active');sleep(1600)
   click('#tourExit');settle()
   p.fill('#query','敬文图书馆');sleep(280);p.press('#query','Enter');settle()
   click('#navigateHere');wait('!!qa.nav.route')
   click('#startNav');wait("qa.walk.phase==='walk'&&!qa.state.busy")
   e("qa.climate.state.weather='rain';qa.climate.setHour(21)");sleep(1950)
   e('qa.walk.pause(true)');sleep(320);click('#stopNav')
   click('#panMode');wait("qa.walk.phase==='idle'");settle()
   e("qa.climate.state.weather='clear';qa.climate.setHour(12)")
   click('.tools [data-action=reset]');settle();sleep(2350)
   c.send('HeapProfiler.collectGarbage');sleep(240);c.send('HeapProfiler.collectGarbage')
   sample=e(r"""()=>{const info=qa.renderer.info,assets=performance.getEntriesByType('resource').filter(x=>/\.(glb|ktx2|json)$/.test(x.name))
    return {heap:performance.memory.usedJSHeapSize/1048576,...info.memory,programs:info.programs.length,frames:qa.state.frames,
    assets:assets.length,repeats:assets.length-new Set(assets.map(a=>a.name)).size,route:!!qa.nav.route}}""")
   sample.update(c.send('Memory.getDOMCounters'));sample['elapsed']=round(time.monotonic()-start,1)
   print(i,round(sample['heap'],2),sample['geometries'],sample['textures'],sample['programs'],sample['jsEventListeners'],flush=True)
   r['samples'].append(sample)
   out.write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
 finally:
  p.screenshot(path='.cache/stress07.png');b.close()
assert not r['errors'] and not any(x['route'] for x in r['samples'])

