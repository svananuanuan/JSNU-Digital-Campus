"""Separate per-pass instrumentation. Timing comparison uses uninstrumented web07_perf.py."""
from playwright.sync_api import sync_playwright
from pathlib import Path
Path('reports/web08').mkdir(parents=True,exist_ok=True)
import json
r={}
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11'])
 for touch in (False,True):
  entry=r['touch' if touch else 'desktop']={}
  p=b.new_page(viewport={'width':390,'height':844} if touch else {'width':1440,'height':900},device_scale_factor=3 if touch else 1,is_mobile=touch,has_touch=touch)
  c=p.context.new_cdp_session(p);c.send('Network.enable');c.send('Network.setCacheDisabled',{'cacheDisabled':True})
  p.goto('http://127.0.0.1:5187/campus/?qa',wait_until='networkidle')
  p.wait_for_function('window.qa?.state.ready')
  entry['timing']=p.evaluate("""()=>{
   const n=performance.getEntriesByType('navigation')[0]
   return {load:n.loadEventEnd,html:n.responseEnd,dom:n.domContentLoadedEventEnd,ready:qa.state.readyMs,resources:performance.getEntriesByType('resource').filter(x=>x.startTime<n.loadEventEnd).map(x=>[x.name.split('/').pop(),Math.round(x.startTime),Math.round(x.responseEnd),x.transferSize])}
  }""")
  p.click('#enter');p.click('#welcome footer [value=skip]')
  for name in ['campus','clock']:
   if name=='clock':
    p.click('[data-action=spots]');p.click('[data-place=T02]')
   p.wait_for_function('!qa.moving&&!qa.state.busy');p.wait_for_timeout(600)
   entry[name]=p.evaluate("""async()=>{
    const {renderer,camera,scene}=qa
    const raw=renderer.renderBufferDirect,counts={},lod={},objects={}
    let total=0,instances=0
    function count(key,obj){obj[key]=(obj[key]||0)+1}
    renderer.renderBufferDirect=function(cam,sc,geo,mat,obj,group){
     if(cam===camera){
      total++
      const plant=obj.userData.plant
      count(plant?'plant':mat.name||mat.type,counts)
      if(plant){
       const parts=obj.name.split('_')
       count(obj.name,objects);instances+=obj.count
       if(obj.userData.rows){
        const [x,y,z]=obj.userData.rows[0].slice(12,15)
        const dist=Math.hypot(camera.position.x-x,camera.position.y-y,camera.position.z-z)
        count(qa.quality()===2&&dist<112?'near':dist<(qa.quality()===2?330:190)?'mid':'far',lod)
       }
      }
     }
     return raw.apply(this,arguments)
    }
    await new Promise(requestAnimationFrame)
    renderer.renderBufferDirect=raw
    return {total,reported:renderer.info.render.calls,triangles:renderer.info.render.triangles,quality:qa.quality(),instances,lod,counts,objects}
   }""")
   a=entry[name];print(touch,name,a['total'],a['reported'],a['instances'],a['lod'],flush=True)
  p.close()
 b.close()
Path('reports/web08/profile.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
