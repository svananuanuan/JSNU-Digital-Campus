"""Exhaust automatic manifest retries and exercise the visible retry button."""
from playwright.sync_api import sync_playwright
import json
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--enable-gpu','--use-angle=d3d11'])
 p=b.new_page(is_mobile=True,has_touch=True,viewport={'width':360,'height':800},device_scale_factor=2,reduced_motion='reduce')
 p.set_default_timeout(20000)
 p.route('**/data/campus_manifest.json',lambda route:route.fulfill(status=503,body='retry'),times=3)
 p.goto('http://127.0.0.1:5187/campus/?qa')
 p.wait_for_selector('#error')
 r={'message':p.inner_text('#error'),'errors':[]}
 p.on('pageerror',lambda e:r['errors'].append(str(e)))
 p.on('response',lambda a:r['errors'].append([a.status,a.url]) if a.status>=400 else None)
 p.on('console',lambda m:r['errors'].append(m.text) if m.type=='error' else None)
 p.tap('[data-action=retry]')
 p.wait_for_function("window.qa?.state.ready&&document.getElementById('error').hidden")
 r['progress']=p.text_content('#percent')
 p.tap('#enter');p.wait_for_function('!qa.moving&&!qa.state.busy')
 def counts():
  names=p.evaluate("performance.getEntriesByType('resource').map(a=>a.name)")
  return {suffix:[len(ls),len(set(ls))] for suffix in ['.glb','.ktx2','.json'] for ls in [[x for x in names if x.endswith(suffix)]]}
 r['pre']=counts()
 p.fill('#query','敬文图书馆');p.wait_for_timeout(250);p.press('#query','Enter');p.tap('#navigateHere')
 p.wait_for_function('!!qa.nav.route')
 r['planned']=counts()
 print(r)
 Path('reports/web07/retry.json').write_text(json.dumps(r,indent=2,ensure_ascii=False),'utf8')
 assert '503' in r['message'] and r['progress']=='100%' and not r['errors']
 assert all(n==u for n,u in r['planned'].values())
 b.close()
