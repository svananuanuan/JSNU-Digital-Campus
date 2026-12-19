"""Visit each existing zone at three camera ranges. Use the normal scene cache."""
from pathlib import Path
Path('reports/web08').mkdir(parents=True,exist_ok=True)
from playwright.sync_api import sync_playwright
import re,collections,json
from urllib.parse import urlparse
r={'errors':[],'zones':{}}
zones=dict((z,json.loads(t)) for z,t in re.findall(r'(F\d\d):\[\[.*?\],(\[.*?\])\]',Path('src/places.js').read_text('utf8')))
assert len(zones)==8
files=json.loads(Path('public/data/campus_manifest.json').read_text('utf8'))['files']
models=set(f['path'] for f in files)
spare='models/collision/campus.glb'
requests=collections.Counter()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11'])
 p=b.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
 def onresponse(res):
  path=urlparse(res.url).path.removeprefix('/campus/')
  if res.status>=400:r['errors'].append(path)
  if path.endswith('.glb'):requests[path]+=1
 p.on('response',onresponse)
 p.on('console',lambda m:r['errors'].append(m.text[:240]) if m.type in ('warning','error') else None)
 p.on('pageerror',lambda ex:r['errors'].append(str(ex)))
 p.goto('http://127.0.0.1:5187/campus/?qa',wait_until='networkidle')
 p.wait_for_function('window.qa?.state.ready')
 p.click('#enter');p.click('#welcome button[value=go]');p.wait_for_function('!qa.moving&&!qa.state.busy')
 p.click('.tools [data-action=settings]');p.click('[data-quality=high]');p.click('#settings [data-action=close]')
 p.wait_for_function('!qa.state.busy')
 r['zones']=p.evaluate("""async zones=>{
 const out={}
 for(const [z,target] of Object.entries(zones)){
  out[z]=[]
  for(const dist of [650,335,75]){
   const [x,y,t]=target
   qa.setPose([[x+dist*.48,y+dist*.6,t+dist*.64],target])
   await qa.update()
   await new Promise(requestAnimationFrame)
   out[z].push(qa.state.levels[z])
  }
 }
 await qa.prepare()
 return out
}""",zones)
 r['scene']=len(requests)
 r['unused']=sorted(models-set(requests))
 r['fallbackHeader']=p.evaluate("""async()=>{const resp=await fetch('models/collision/campus.glb')
 const view=new DataView(await resp.arrayBuffer());return [resp.status,view.getUint32(0,true),view.getUint32(4,true),view.getUint32(8,true)===view.byteLength]}""")
 r['total']=len(requests);r['repeated']=[x for x,v in requests.items() if v!=1]
 r['missing']=sorted(models-set(requests))
 Path('reports/web08/model-coverage.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
 print(r)
 b.close()
 assert all(v==[2,1,0] for v in r['zones'].values()) and r['unused']==[spare]
 assert r['fallbackHeader']==[200,0x46546c67,2,True] and not r['errors'] and not r['missing'] and not r['repeated']
