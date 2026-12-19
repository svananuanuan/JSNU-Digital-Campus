"""Stage at west approaches in QA mode, then walk continuously with real Shift+D."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import json,sys
out=Path('reports/web03')
site=(sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5174/campus/').rstrip('/')+'/?qa'
results={}
with sync_playwright() as pw:
 browser=pw.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 page=browser.new_page(viewport={'width':1440,'height':900},reduced_motion='reduce')
 page.goto(site,wait_until='networkidle')
 page.wait_for_function('window.qa?.state.ready')
 page.click('#enter')
 page.wait_for_function('!qa.moving')
 page.click('#walkMode')
 page.wait_for_function("qa.walk.phase==='walk'")
 for name,x,z,end in [('F23',-331,-144.2,-267),('F24',-368,56,-306)]:
  page.evaluate("""([x,z])=>{
   const w=qa.walk
   w.north()
   w.pos.set(x,w.ground.height(x,z),z)
  }""",[x,z])
  page.wait_for_timeout(900)
  page.evaluate("""()=>{
   window.track=[]
   window.capture=true
   function sample(t){
    const {x,y,z}=qa.walk.pos
    track.push([t,x,y,z,qa.camera.position.y])
    if(window.capture)requestAnimationFrame(sample)
   }
   requestAnimationFrame(sample)
  }""")
  page.keyboard.down('Shift')
  page.keyboard.down('d')
  try:
   page.wait_for_function('qa.walk.pos.x>='+str(end),timeout=26000)
  finally:
   page.keyboard.up('d')
   page.keyboard.up('Shift')
   track=page.evaluate('()=>{window.capture=false;return track}')
   t0,start,*_=track[0]
   t1,stop,*_=track[-1]
   results[name]=dict(start=track[0][1:4],end=track[-1][1:4],seconds=(t1-t0)/1000,
    distance=stop-start,samples=len(track),fps=1000*(len(track)-1)/(t1-t0),
    minY=min(r[2] for r in track),maxY=max(r[2] for r in track),
    minEye=min(r[4]-r[2] for r in track),maxEye=max(r[4]-r[2] for r in track),
    maxCameraStep=max(abs(a[4]-b[4]) for a,b in zip(track,track[1:])))
   print(name,results[name])
   (out/'bridge-keyboard.json').write_text(json.dumps(results,indent=2),encoding='utf8')
  assert stop>=end and results[name]['minY']>0 and results[name]['maxCameraStep']<.10
 browser.close()
