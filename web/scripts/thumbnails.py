from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as w:
 b=w.chromium.launch(channel='chrome',headless=True,args=['--enable-gpu','--use-angle=d3d11'])
 p=b.new_page(viewport={'width':1440,'height':900})
 p.on('console',lambda m:print(m.type,m.text[:1300]) if m.type in ['error','warning'] else None)
 p.on('pageerror',lambda e:print(str(e)[:500]))
 p.goto('http://127.0.0.1:5173/review.html?qa',wait_until='networkidle')
 p.wait_for_function('window.qa?.state.ready',timeout=30000)
 p.screenshot(path='.cache/web02/hero.png')
 p.set_viewport_size({'width':560,'height':350})
 for s in p.evaluate('spots'):
  if len(sys.argv)>1 and s['id'] not in sys.argv:continue
  p.evaluate("""async ({pose})=>{qa.state.mode='explore';qa.setPose(pose);qa.controls.update();await qa.update()}""",s)
  p.wait_for_timeout(360)
  p.wait_for_function('!qa.state.busy')
  print(s['id'],p.evaluate('qa.state.instances'))
  p.screenshot(path='public/views/'+s['id']+'.jpg',type='jpeg',quality=89)
 b.close()
