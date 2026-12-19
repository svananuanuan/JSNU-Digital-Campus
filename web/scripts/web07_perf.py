"""Compare unchanged production builds using fresh Chrome contexts, no HTTP cache."""
import sys,json,statistics
from pathlib import Path
from playwright.sync_api import sync_playwright
stage=sys.argv[1]
assert stage in ('before','after')
out=Path('reports/web07')/(stage+'.json')
if stage=='before' and out.exists():raise RuntimeError('Protect the WEB06 baseline')
url='http://127.0.0.1:5187/campus/?qa'
r={'desktop':[],'touch':[],'errors':[]}
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11','--enable-precise-memory-info'],headless=True)
 r['version']=b.version
 for i in range(3):
  for mobile,w,h,dpr in [(False,1440,900,1),(True,390,844,3)]:
   kind='touch' if mobile else 'desktop'
   p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=dpr,is_mobile=mobile,has_touch=mobile)
   p.on('pageerror',lambda e:r['errors'].append(str(e)))
   p.on('console',lambda m:r['errors'].append(m.text[:260]) if m.type=='error' else None)
   c=p.context.new_cdp_session(p)
   c.send('Network.enable');c.send('Network.setCacheDisabled',dict(cacheDisabled=True))
   p.add_init_script("""new MutationObserver(()=>{
    if(document.body?.dataset.page==='home'&&!window.homeReady)window.homeReady=performance.now()
   }).observe(document,{attributes:true,subtree:true,attributeFilter:['data-page']})""")
   p.goto(url,wait_until='networkidle');p.wait_for_function('window.homeReady',timeout=50000)
   e=p.evaluate
   row=e("""()=>{const list=performance.getEntriesByType('resource').filter(x=>x.startTime<homeReady)
    const gl=qa.renderer.getContext()
    return {load:performance.getEntriesByType('navigation')[0].loadEventEnd,interactive:homeReady,ready:qa.state.readyMs,requests:list.length,
    glb:list.filter(x=>x.name.endsWith('.glb')).length,bytes:list.reduce((a,x)=>a+x.transferSize,0),
    gpu:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}}""")
   def sample():
    c.send('HeapProfiler.collectGarbage')
    return e("""()=>new Promise(done=>{
     const a=[]
     function frame(t){a.push(t);if(t-a[0]<3000){requestAnimationFrame(frame);return}
      const d=a.slice(1).map((v,i)=>v-a[i]).sort((a,b)=>a-b),info=qa.renderer.info
      done({fps:d.length*1000/(t-a[0]),p95:d[Math.floor(d.length*.95)],calls:info.render.calls,triangles:info.render.triangles,
       heap:performance.memory.usedJSHeapSize/1048576,quality:qa.quality(),ratio:qa.renderer.getPixelRatio(),...info.memory})
     }requestAnimationFrame(frame)
    })""")
   p.click('#enter');p.wait_for_function('!qa.moving&&!qa.state.busy');p.wait_for_timeout(400)
   if i==0 and stage=='before':p.screenshot(path='.cache/base07-'+kind+'.png')
   row['campus']=sample()
   p.click('[data-action=spots]');p.click('[data-place="T02"]')
   p.wait_for_function('!qa.moving&&!qa.state.busy');p.wait_for_timeout(400)
   row['clock']=sample()
   r[kind].append(row)
   print(kind,i,round(row['interactive']),row['campus'],flush=True)
   p.close()
   out.write_text(json.dumps(r,indent=2),'utf8')
 b.close()
assert not r['errors']
