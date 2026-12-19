"""Cross-check heap and DOM counters without accumulating Playwright locator handles."""
from pathlib import Path
Path('reports/web08').mkdir(parents=True,exist_ok=True)
from playwright.sync_api import sync_playwright
import time,json
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11','--enable-precise-memory-info'],headless=True)
 p=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
 r={'samples':[],'errors':[]}
 p.on('pageerror',lambda e:r['errors'].append(str(e)))
 p.on('console',lambda m:r['errors'].append(m.text[:300]) if m.type in ('error','warning') else None)
 c=p.context.new_cdp_session(p)
 p.goto('http://127.0.0.1:5187/campus/?qa',wait_until='networkidle')
 p.wait_for_function('window.qa?.state.ready');p.click('#enter');p.click('#welcome button[value=go]');p.wait_for_function('!qa.moving&&!qa.state.busy')
 p.evaluate("""()=>{
  const sleep=ms=>new Promise(r=>setTimeout(r,ms))
  const wait=async test=>{for(let i=0;i<200;i++){if(test())return;await sleep(50)}throw Error(test.toString())}
  const settle=async()=>{await sleep(175);await wait(()=>!qa.moving&&!qa.state.busy)}
  const click=selector=>document.querySelector(selector).click()
  window.iteration=async()=>{
   click('.tools [data-action=settings]')
   for(const q of ['low','medium','high']){click('[data-quality='+q+']');await settle()}
   click('#settings [data-action=close]')
   click('#tourBtn');click('[data-tour="3"]')
   await wait(()=>qa.tour.status.active);await sleep(440);click('#tourExit');await settle()
   const search=document.querySelector('#query')
   search.value='敬文图书馆';search.dispatchEvent(new Event('input'));await sleep(200)
   search.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter'}));await settle()
   click('#navigateHere');await wait(()=>qa.nav.route);click('#startNav')
   await wait(()=>qa.walk.phase==='walk'&&!qa.state.busy)
   qa.climate.state.weather='rain';qa.climate.setHour(21);await sleep(900)
   qa.walk.pause(true);click('#stopNav');click('#panMode')
   await wait(()=>qa.walk.phase==='idle');await settle()
   qa.climate.state.weather='clear';qa.climate.setHour(12)
   click('.tools [data-action=reset]');await settle();await sleep(1200)
  }
 }""")
 t=time.monotonic()
 for i in range(31):
  p.evaluate('iteration()')
  p.wait_for_timeout(max(0, (t+20*(i+1)-time.monotonic()-3.5)*1000))
  fps=p.evaluate('''()=>new Promise(done=>{
    const a=[]
    function tick(t){a.push(t);if(t-a[0]<3000)return requestAnimationFrame(tick)
     const d=a.slice(1).map((n,i)=>n-a[i]).sort((a,b)=>a-b)
     done({fps:d.length*1000/(t-a[0]),p95:d[Math.floor(d.length*.95)],beforeGC:performance.memory.usedJSHeapSize/1048576,route:!!qa.nav.route,phase:qa.walk.phase,quality:qa.quality()})}
    requestAnimationFrame(tick)
  })''')
  c.send('HeapProfiler.collectGarbage');p.wait_for_timeout(180);c.send('HeapProfiler.collectGarbage')
  s=c.send('Memory.getDOMCounters');s.update(fps)
  s.update(p.evaluate('({...qa.renderer.info.memory,programs:qa.renderer.info.programs.length,heap:performance.memory.usedJSHeapSize/1048576,frames:qa.state.frames})'))
  s['elapsed']=round(time.monotonic()-t,1)
  r['samples'].append(s)
  Path('reports/web08/endurance.json').write_text(json.dumps(r,indent=2),'utf8')
  print(i,round(s['heap'],3),s['nodes'],s['jsEventListeners'],flush=True)
 b.close()
 assert not r['errors'] and len(r['samples'])>=30 and s['elapsed']>=600 and all(not a['route'] and a['phase']=='idle' for a in r['samples'])
