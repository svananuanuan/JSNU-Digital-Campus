"""Play an uninterrupted virtual day in a real production browser."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys
url=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5186/campus/').rstrip('/')+'/?qa'
errors=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 p=b.new_page(viewport={'width':1440,'height':900})
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.on('console',lambda m:errors.append(m.text[:300]) if m.type in ('warning','error') else None)
 p.goto(url,wait_until='networkidle')
 p.wait_for_function('window.qa?.state.ready',timeout=45000)
 p.click('#enter');p.wait_for_function('!qa.moving&&!qa.state.busy')
 p.click('[data-action=spots]');p.click('[data-place="F17"]')
 p.wait_for_function('!qa.moving&&!qa.state.busy')
 p.click('#environmentBtn');p.select_option('#dayRate','4');p.click('#cycle');p.click('#closeEnvironment')
 r=p.evaluate("""async()=>{
  const c=qa.climate,now=performance.now(),sun=c.sun.position.clone().sub(c.sun.target.position).normalize()
  const angle=sun.clone(),before=c.stats().phase,initial=qa.renderer.info.memory.geometries
  let h=c.state.hour,lum=c.sun.intensity
  const r={frames:0,wraps:0,total:0,maxHourStep:0,maxLightStep:0,maxSunAngle:0,hours:[],stalled:false}
  const bins=new Set()
  let warm=null
  while(r.total<48.05){
   if(warm===null&&r.total>24)warm=qa.renderer.info.memory.geometries
   await new Promise(requestAnimationFrame)
   const f=c.state.hour
   if(performance.now()-now>110000){r.stalled=true;break}
   if(f<h)r.wraps++
   const d=(f-h+24)%24
   r.total+=d
   r.maxHourStep=Math.max(r.maxHourStep,d)
   r.maxLightStep=Math.max(r.maxLightStep,Math.abs(lum-c.sun.intensity))
   angle.copy(c.sun.position).sub(c.sun.target.position).normalize()
   r.maxSunAngle=Math.max(r.maxSunAngle,angle.angleTo(sun)*180/Math.PI)
   sun.copy(angle);h=f;lum=c.sun.intensity
   if(!bins.has(Math.floor(h))){
    bins.add(Math.floor(h))
    r.hours.push({hour:h,light:lum,lamps:c.stats().light,exposure:qa.renderer.toneMappingExposure})
   }
   r.frames++
  }
  r.seconds=(performance.now()-now)/1000;r.phaseChange=c.stats().phase-before
  r.geometryDelta=qa.renderer.info.memory.geometries-initial;r.secondDayGeometryDelta=qa.renderer.info.memory.geometries-warm
  return r
 }""")
 p.click('#environmentBtn');p.click('#cycle');p.click('#closeEnvironment')
 r['errors']=errors
 r['passed']=len(r['hours'])==24 and r['wraps']==2 and not r['stalled'] and r['maxHourStep']<.1 and r['maxSunAngle']<5 and not errors
 Path('reports/web06/cycle.json').write_text(json.dumps(r,indent=2),'utf8')
 print({k:v for k,v in r.items() if k!='hours'})
 b.close()
 assert r['passed']
