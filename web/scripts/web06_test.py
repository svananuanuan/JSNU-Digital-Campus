"""Run on a Vite production preview. Chrome, Python Playwright, no external services."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,collections
out=Path('reports/web06')
out.mkdir(parents=True,exist_ok=True)
site=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5186/campus/').rstrip('/')+'/?qa'
result=dict(checks={},errors=[],warnings=[],times={},weather={},tours=[],fps={},site=site)
def save():
 (out/'browser.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),'utf8')
def check(key,ok):
 result['checks'][key]=bool(ok);save()
 print(key,bool(ok),flush=True)
def shot(name):
 p.wait_for_timeout(360)
 p.screenshot(path=out/(name+'.png'))
def setup(mobile=False):
 global p,E,click,wait,delay
 p=b.new_page(viewport=dict(width=390,height=844) if mobile else dict(width=1440,height=900),has_touch=mobile,is_mobile=mobile)
 p.set_default_timeout(12000)
 p.on('pageerror',lambda err:result['errors'].append(str(err)[:500]))
 p.on('console',lambda msg:result[msg.type+'s'].append(msg.text[:550]) if msg.type in ('error','warning') else None)
 p.on('response',lambda r:result['errors'].append([r.url,r.status]) if r.status>=400 else None)
 p.on('request',lambda r:assets.update([r.url]) if r.url.endswith('.glb') else None)
 p.goto(site,wait_until='networkidle')
 E=p.evaluate;wait=p.wait_for_function;click=p.click;delay=p.wait_for_timeout
 wait('window.qa?.state.ready',timeout=50000)
 click('#enter');wait('!qa.moving&&!qa.state.busy')
 E("""()=>{window.env=qa.climate;window.tour=qa.tour;window.st=tour.status;window.initialScene=qa.scene;window.initialGL=qa.renderer.getContext()}""")
def fps(name):
 result['fps'][name]=E("""()=>new Promise(done=>{
 const t=[];function frame(s){
  t.push(s)
  if(s-t[0]<3000){requestAnimationFrame(frame);return}
  const intervals=t.slice(1).map((v,i)=>v-t[i]).sort((a,b)=>a-b)
  done({fps:intervals.length*1000/(s-t[0]),p95:intervals[Math.floor(intervals.length*.95)],frames:intervals.length,calls:qa.renderer.info.render.calls,geometries:qa.renderer.info.memory.geometries})
 }requestAnimationFrame(frame)
})""");save()
def time(hour):
 click('#environmentBtn')
 click(f'#dayparts [data-value="{hour}"]')
 click('#closeEnvironment')
 wait(f'Math.abs(env.state.hour-{hour})<.01')
def weather(w):
 click('#environmentBtn');click(f'#weather [data-value="{w}"]');click('#closeEnvironment')
 delay(1850)
def view(id):
 click('[data-action=spots]');click(f'[data-place="{id}"]');wait('!qa.moving&&!qa.state.busy');delay(2200)
def snapshot():
 return E("""()=>({h:env.state.hour,solar:env.sky.solar.value.toArray(),intensity:env.sun.intensity,sky:env.sky.zenith.value.toArray(),fog:qa.scene.fog.density,exposure:qa.renderer.toneMappingExposure,cover:env.sky.cover.value,wind:env.wind.value,...env.stats()})""")
def start(i):
 click('#tourBtn');click(f'[data-tour="{i}"]');wait('st.active')
def camera():
 return E('qa.pose()')
def same(a):
 return E('a=>qa.pose().every((v,i)=>v.every((x,j)=>Math.abs(x-a[i][j])<.015))',a)
def run():
 result['chrome']=b.version
 result['gpu']=E("()=>{const gl=qa.renderer.getContext();return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}")
 check('default daylight',E("env.state.hour===12&&!env.state.cycle&&env.state.weather==='clear'&&env.state.effects"))
 click('#environmentBtn');shot('environment-panel');click('#closeEnvironment')
 # Same viewing angle for the daylight and weather comparisons.
 view('T02')
 for name,h in [('day',12),('morning',6.6),('sunset',18.4),('night',21)]:
  time(h);shot(name);result['times'][name]=snapshot()
  check(name,abs(result['times'][name]['h']-h)<.02)
  if name in ['day','night']:fps(name)
 check('lamp mesh and night intensity',E('env.stats().lampHeads>0&&env.stats().light>.97&&env.sun.intensity<.6'))
 click('#environmentBtn')
 p.locator('#hour').focus();p.keyboard.press('Home');p.keyboard.press('ArrowRight')
 check('slider',E('Math.abs(env.state.time-1/60)<.001'))
 p.select_option('#dayRate','4');click('#cycle')
 delay(600)
 series=E("""async()=>{const a=[]
 for(let i=0;i<80;i++){await new Promise(requestAnimationFrame);a.push([env.state.hour,env.sun.intensity,qa.renderer.toneMappingExposure,env.sky.phase.value])}
 return a}""")
 click('#cycle');h=E('env.state.hour');delay(350)
 result['cycle']={'first':series[0],'last':series[-1],'maxStep':max(abs(a[0]-b[0]) for a,b in zip(series,series[1:]))}
 check('cycle speed and pause',E('!env.state.cycle&&env.state.rate===4') and abs(E('env.state.hour')-h)<.001 and series[0][0]<series[-1][0] and result['cycle']['maxStep']<.3)
 click('#dayparts [data-value="12"]');click('#closeEnvironment');wait('Math.abs(env.state.hour-12)<.01')
 for w in ['clear','cloud','rain','fog']:
  weather(w);result['weather'][w]=snapshot()
  if w!='clear':shot(w)
  check('weather '+w,E('env.state.weather')==w and result['weather'][w]['rain']==(w=='rain'))
  if w=='rain':
   fps('rain')
   click('#environmentBtn');click('#effects');delay(2600)
   old=snapshot();delay(300)
   check('effects stop',not old['rain'] and old['wind']<.002 and snapshot()['phase']==old['phase'])
   click('#effects');click('#closeEnvironment');delay(900)
   check('rain reuse',E("env.stats().rain&&qa.scene.children.filter(m=>m.name==='小雨').length===1"))
 check('weather fog and cloud',result['weather']['fog']['fog']>result['weather']['clear']['fog']*2 and result['weather']['cloud']['cover']>.6)
 weather('clear');view('F17');shot('water')
 check('water reflection and wind',E("""()=>{
 const list=[];qa.scene.traverse(m=>{if(m.material?.name==='water')list.push(m)})
 return list.length>0&&env.wind.value>.95&&env.sky.phase.value>0&&qa.state.instances===10655}"""))
 click('.tools [data-action=reset]');wait('!qa.moving&&!qa.state.busy')
 base=camera()
 start(1);delay(540);click('#tourPlay');pose=camera();delay(390)
 check('pause',same(pose) and E('st.paused&&!qa.controls.enabled'))
 p.keyboard.press('m');p.keyboard.press('f')
 check('tour exclusive',E("!bigMap.open&&qa.walk.phase==='idle'&&st.active"))
 click('#tourPlay');delay(320)
 check('resume',not same(pose))
 click('#tourNext');check('next',E('st.index===1'))
 click('#tourPrev');check('previous',E('st.index===0'))
 p.select_option('#tourRate','2');check('rate',E('st.rate===2'))
 p.keyboard.press('Escape');delay(280)
 check('interrupt restore',same(base) and E('!st.active&&qa.controls.enabled'))
 for i in range(4):
  before=camera()
  start(i);p.select_option('#tourRate','4')
  E("""()=>{
   const q=qa.camera.quaternion.clone(),p=qa.camera.position.clone()
   const r=window.testTour={stations:[],frames:0,clearance:Infinity,maxStep:0,maxAngle:0,reversals:0,progress:0}
   function sample(){
    const eye=qa.camera.position
    r.clearance=Math.min(r.clearance,tour.clearance(eye))
    r.maxStep=Math.max(r.maxStep,p.distanceTo(eye))
    r.maxAngle=Math.max(r.maxAngle,q.angleTo(qa.camera.quaternion)*180/Math.PI)
    r.frames++;p.copy(eye);q.copy(qa.camera.quaternion)
    if(st.progress<r.progress)r.reversals++
    r.progress=st.progress
    if(!r.stations.includes(st.stop.name))r.stations.push(st.stop.name)
    if(!st.finished&&st.active)requestAnimationFrame(sample)
   }sample()
  }""")
  if i==0:fps('tour')
  if i in (1,3):
   wait('st.index===2&&st.progress>.485',timeout=30000)
   shot('night-tour' if i==3 else 'tour')
   if i==3:check('night override',E('env.state.hour>20.8&&!env.state.cycle'))
  wait('st.finished',timeout=60000);delay(110)
  info=E('testTour');result['tours'].append(info)
  check('full tour '+str(i),len(info['stations'])==[6,5,5,5][i] and info['progress']==1 and info['clearance']>=4.95 and not info['reversals'])
  click('#tourExit');delay(400)
  check('restore '+str(i),same(before) and E('qa.controls.enabled&&!st.active&&env.state.time===12'))
  if i==3:wait('Math.abs(env.state.hour-12)<.02')
 check('scene reused',E('initialScene===qa.scene&&initialGL===qa.renderer.getContext()&&qa.state.instances===10655'))
 result['glbs']=len(assets);check('no repeated GLBs',max(assets.values())==1)
 click('#walkMode');wait("qa.walk.phase==='walk'")
 E('qa.walk.pause(true)');click('#environmentBtn');click('#dayparts [data-value="21"]')
 check('walk guard',not p.is_visible('#tourBtn') and E('qa.walk.paused&&!st.active'))
 click('#closeEnvironment');click('#resume')
 wait('!qa.walk.paused');check('walk resume',E('!st.active'))
 p.close()
 setup(True)
 p.tap('#environmentBtn');shot('mobile-environment');p.tap('#closeEnvironment')
 p.tap('#tourBtn');p.tap('[data-tour="2"]');wait('st.active')
 delay(800);p.tap('#tourPlay');shot('mobile-tour')
 check('mobile tour',E('st.paused&&tourBar.getBoundingClientRect().right<=innerWidth&&document.documentElement.scrollWidth===innerWidth'))
 p.tap('#tourExit');check('mobile exit',E('!st.active&&qa.controls.enabled'))
 check('console and requests',not result['errors'] and not result['warnings'])
assets=collections.Counter()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 try:setup();run()
 finally:save();b.close()
assert all(result['checks'].values())

